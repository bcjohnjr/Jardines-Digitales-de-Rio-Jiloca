#!/usr/bin/env python3
"""Validate independent wind reanalysis against EXISTING ERA5 and optional AEMET daily stations.
No overwriting of original dispatch inputs; do not infer turbine output from a point wind bias alone.
"""
from __future__ import annotations
import argparse, csv, gzip, json, math, sys, zipfile
from collections import defaultdict
from pathlib import Path
from wind_collect import BASE, load_sites, haversine, numeric, write_csv


def as_num(x):return numeric(x)

def rmse(a):return (sum(v*v for v in a)/len(a))**0.5 if a else None

def summarize(pairs):
    if not pairs:return dict(n=0,bias_mps=None,mae_mps=None,rmse_mps=None,pearson_r=None)
    delta=[a-b for a,b in pairs]
    mean=lambda seq:sum(seq)/len(seq)
    a=[p[0] for p in pairs];b=[p[1] for p in pairs]
    am,bm=mean(a),mean(b)
    cov=sum((x-am)*(y-bm) for x,y in pairs)
    den=(sum((x-am)**2 for x in a)*sum((y-bm)**2 for y in b))**0.5
    return dict(n=len(pairs),bias_mps=round(mean(delta),4),mae_mps=round(mean([abs(x) for x in delta]),4),
                rmse_mps=round(rmse(delta),4),pearson_r=round(cov/den,4) if den>0 else None)


def locate_baseline(root,base=None):
    paths=[]
    if base:paths.append(Path(base).expanduser())
    paths.extend([root/'weather_hourly_ALL_sites.csv.gz',root.parent/'weather_hourly_ALL_sites.csv.gz',
                  root.parent/'Jiloca_GitHub_Integrated_Model_Source_Weather_2026-11-28.zip'])
    for p in paths:
        if p.is_file():return p
    return None


def original_rows(path):
    if path.suffix=='.zip':
        with zipfile.ZipFile(path) as z:
            with z.open('weather_hourly_ALL_sites.csv.gz') as f:
                with gzip.open(f,'rt',encoding='utf-8-sig',newline='') as g:
                    yield from csv.DictReader(g)
    else:
        with gzip.open(path,'rt',encoding='utf-8-sig',newline='') as f:
            yield from csv.DictReader(f)


def era5_daily(path,allowed):
    out=defaultdict(lambda:[0,0,0,0])
    for r in original_rows(path):
        site=r.get('site_id'); stamp=r.get('time_utc','')
        if site not in allowed or not stamp:continue
        w10=as_num(r.get('wind_speed_10m'));w100=as_num(r.get('wind_speed_100m'))
        if w10 is None or w100 is None:continue
        key=(site,stamp[:10]); b=out[key]
        b[0]+=w10;b[1]+=w100;b[3]+=1
        if w10>0.15 and w100>0.15:
            # Power-law interpolation at 50 m from the EXISTING 10m & 100m inputs.
            b[2]+=w10*(w100/w10)**(math.log(5)/math.log(10))
        else:b[2]+=float('nan')
    rows={}
    for key,v in out.items():
        if not v[3]:continue
        rows[key]={'era5_ws10m':v[0]/v[3],'era5_ws100m':v[1]/v[3],
                   'era5_ws50m_interpolated':v[2]/v[3], 'hours':v[3]}
    return rows


def nasa_daily(path):
    if not path.exists():return {}
    with open(path,encoding='utf-8',newline='') as f:
        return {(r['site_id'],r['date_utc']):r for r in csv.DictReader(f)}


def aemet_daily(path):
    if not path.exists():return {}
    with open(path,encoding='utf-8',newline='') as f:
        return {(r['station_code'],r['date']):r for r in csv.DictReader(f)}


def compare(root,base=None):
    root=Path(root);out=root/'output';out.mkdir(parents=True,exist_ok=True)
    s_path=root.parent/'sites.csv' if (root.parent/'sites.csv').exists() else root/'sites.csv'
    sites=load_sites(s_path,comparator=True)
    weather=locate_baseline(root,base)
    report={'baseline_used':str(weather) if weather else None,
            'source':'NASA POWER MERRA-2 50m, cross-checked against ERA5-Seamless (both reanalyses); optional AEMET 10m daily station observations',
            'notes':['NASA POWER is not ground truth and is geographically coarse',
                     'ERA5 50m value interpolated from ERA5 10m and 100m by power law at each hour',
                     'AEMET station and model-grid comparisons are not exact co-locations',
                     'This validation does not establish 100m turbine hub power production or site permitting',
                     'Original 64.8462 MW IT/555MW wind dispatch inputs are NEVER overwritten']}
    if not weather:
        report['status']='NO_BASELINE_ARCHIVE_FOUND'
        (out/'wind_validation_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print('Original ERA5 archive missing: put wind_validation beside weather_hourly_ALL_sites.csv.gz, or specify --baseline PATH')
        return report
    print('Reading original ERA5 baseline:',weather,flush=True)
    ed=era5_daily(weather,{s['id'] for s in sites})
    nd=nasa_daily(out/'nasa_power_daily_wind.csv')
    ae=aemet_daily(out/'aemet_observed_daily_wind.csv')
    nr=[]; comparisons=[]
    for site in sites:
        pairs10=[];pairs50=[];paired_days=0
        for key,r in ed.items():
            if key[0]!=site['id'] or key not in nd:continue
            v10=as_num(nd[key].get('ws10m_daily_mean_mps'))
            v50=as_num(nd[key].get('ws50m_daily_mean_mps'))
            if v10 is not None:pairs10.append((r['era5_ws10m'],v10))
            if v50 is not None and math.isfinite(r['era5_ws50m_interpolated']):pairs50.append((r['era5_ws50m_interpolated'],v50))
        for height,pairs in [('10m',pairs10),('50m_interpolated',pairs50)]:
            stats=summarize(pairs)
            comparisons.append({'site_id':site['id'],'comparison':'ERA5_minus_NASA_POWER_'+height,**stats})
    inv=out/'aemet_nearby_station_inventory.csv'
    if inv.exists() and ae:
        with inv.open(encoding='utf-8',newline='') as f:
            stations=list(csv.DictReader(f))
        for site in sites:
            if site['role']!='jiloca_site' or not stations:continue
            near=min(stations,key=lambda st:haversine(site['lat'],site['lon'],float(st['lat']),float(st['lon'])))
            pairs=[]
            for (s,date),r in ed.items():
                if s!=site['id']:continue
                q=ae.get((near['code'],date))
                if q is None:continue
                v=as_num(q.get('velmedia_mps'))
                if v is not None:pairs.append((r['era5_ws10m'],v))
            stats=summarize(pairs)
            comparisons.append({'site_id':site['id'],'comparison':'ERA5_10m_minus_AEMET_observed_'+near['code'],
                                'station_distance_km':round(haversine(site['lat'],site['lon'],float(near['lat']),float(near['lon'])),1),**stats})
    col=['site_id','comparison','station_distance_km','n','bias_mps','mae_mps','rmse_mps','pearson_r']
    write_csv(out/'wind_bias_validation.csv',col,comparisons)
    report['status']='COMPARISONS_COMPLETE';report['records_era5_site_days']=len(ed)
    report['records_nasa_site_days']=len(nd);report['records_aemet_station_days']=len(ae)
    report['comparisons']=comparisons
    (out/'wind_validation_report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print('Saved:',out/'wind_bias_validation.csv')
    print('AEMET recorded observations:',len(ae),'NASA daily site points:',len(nd))
    return report


def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workdir',default=str(BASE))
    p.add_argument('--baseline',help='weather_hourly_ALL_sites.csv.gz or Jiloca GitHub ZIP')
    a=p.parse_args();compare(a.workdir,a.baseline)
    return 0

if __name__=='__main__':sys.exit(cli())
