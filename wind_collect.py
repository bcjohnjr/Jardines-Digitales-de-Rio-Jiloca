#!/usr/bin/env python3
"""Historical wind validation collector for ten Jiloca sites; not a turbine-yield model.

NASA POWER/MERRA-2 10/50m: unkeyed public hourly reanalysis.
AEMET daily station wind: actual observations; optional user-provided API key.
Retries, resumable raw responses, provenance, coverage and honest missing-data status.
"""
from __future__ import annotations
import argparse, csv, datetime as dt, gzip, hashlib, json, math, os, re, sys, time
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlparse
import requests

BASE = Path(__file__).resolve().parent
NASA_URL = 'https://power.larc.nasa.gov/api/temporal/hourly/point'
AEMET_URL = 'https://opendata.aemet.es/opendata/api'
SENTINEL = {-999, -999.0, -99, -99.0}


def iso_now(): return dt.datetime.now(dt.timezone.utc).isoformat()

def sha(b:bytes)->str: return hashlib.sha256(b).hexdigest()

def atomic_write(path:Path, data:bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    t=path.with_suffix(path.suffix+'.tmp')
    t.write_bytes(data); t.replace(path)


def api_request(session, url, *, params=None, headers=None, attempts=5, quiet=False):
    for i in range(attempts):
        try:
            r=session.get(url, params=params, headers=headers,timeout=(20,150))
            if r.status_code in (429, 500,502,503,504):
                if i < attempts - 1:
                    ra = r.headers.get('Retry-After','')
                    wait = min(90, max(5, (2**i)*6))
                    if ra.isdigit(): wait=max(wait,min(90,int(ra)))
                    if not quiet: print(f'  HTTP {r.status_code}: retry in {wait}s')
                    time.sleep(wait); continue
            r.raise_for_status()
            return r
        except (requests.RequestException,ValueError) as e:
            if i>=attempts-1: raise
            wait=min(70, 5*2**i)
            if not quiet: print(f'  Request error ({str(e)[:110]}): retry in {wait}s')
            time.sleep(wait)
    raise RuntimeError('No valid response')


def numeric(v):
    if v is None or v=='' or v=='Ip': return None
    try:
        x=float(str(v).replace(',','.'))
    except (ValueError,TypeError):return None
    if not math.isfinite(x) or x in SENTINEL or x < 0: return None
    return x


def load_sites(path, comparator=False):
    sites=[]
    with open(path,encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            if row.get('role')!='jiloca_site' and not (comparator and row.get('role')=='gas_comparator_proxy'):continue
            sites.append(dict(id=row['site_id'],name=row['site_name'],lat=float(row['latitude']),lon=float(row['longitude']),role=row['role']))
    if not sites:raise ValueError('No Jiloca sites found in sites.csv')
    return sites


def nasa_valid(blob):
    obj=json.loads(blob)
    d=(obj.get('properties') or {}).get('parameter') or {}
    if not isinstance(d,dict) or not any(isinstance(d.get(x),dict) and d[x] for x in ('WS10M','WS50M')):
        raise ValueError(f'NASA response contains no hourly wind series; keys={list(d)[:10]}')
    return obj


def nasa_one(session, site,year, root, overwrite=False):
    raw=root/'raw'/'nasa_power'/site['id']/f'{year}.json'
    if raw.is_file() and not overwrite:
        try:
            obj=nasa_valid(raw.read_bytes())
            return ('cached',obj,raw)
        except Exception as e: print(f'  Invalid cache {raw}: {e}; redownloading')
    pars=dict(latitude=round(site['lat'],6),longitude=round(site['lon'],6),
              start=f'{year}0101',end=f'{year}1231',parameters='WS10M,WS50M',
              community='RE',format='JSON',**{'time-standard':'UTC'})
    r=api_request(session,NASA_URL,params=pars)
    obj=nasa_valid(r.content)
    atomic_write(raw,r.content)
    return ('downloaded',obj,raw)


def nasa_records(obj,site,year):
    d=obj['properties']['parameter']
    a=d.get('WS10M',{});b=d.get('WS50M',{})
    stamps=sorted(set(a)|set(b))
    out=[]
    for t in stamps:
        try: dtime=dt.datetime.strptime(t,'%Y%m%d%H')
        except ValueError: continue
        if dtime.year!=year:continue
        out.append(dict(site_id=site['id'],time_utc=dtime.strftime('%Y-%m-%dT%H:00Z'),
                        ws10m_mps=numeric(a.get(t)),ws50m_mps=numeric(b.get(t)),
                        source='NASA_POWER_MERRA2_REANALYSIS'))
    return out


def dms_to_decimal(value):
    """AEMET lat/lon: 403129N or 0011738W, respectively."""
    s=str(value).strip().upper()
    m=re.fullmatch(r'(\d+)([NSEW])',s)
    if not m:return None
    digits, hemi=m.groups()
    if len(digits)<6:return None
    deg=int(digits[:-4]); minute=int(digits[-4:-2]); second=int(digits[-2:])
    if minute>=60 or second>=60:return None
    v=deg+minute/60+second/3600
    return -v if hemi in ('W','S') else v


def haversine(lat1,lon1,lat2,lon2):
    r=6371.0;p1=math.radians(lat1);p2=math.radians(lat2)
    dp=p2-p1;dl=math.radians(lon2-lon1)
    x=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*r*math.atan2(math.sqrt(x), math.sqrt(max(0,1-x)))


def aemet_key(root):
    key=os.environ.get('AEMET_API_KEY','').strip()
    if not key:
        p=root/'AEMET_API_KEY.txt'
        if p.exists():
            lines=p.read_text(encoding='utf-8-sig').strip().splitlines()
            if lines:key=lines[0].strip()
    return key


def aemet_call(session, path, key):
    url=AEMET_URL+path
    # API documents the api_key header; no key written to downloads or logs.
    res=api_request(session,url,headers={'api_key':key,'accept':'application/json'})
    env=res.json()
    if not isinstance(env,dict):raise ValueError('AEMET API did not return JSON envelope')
    if str(env.get('estado','')) not in ('','200'):
        raise RuntimeError('AEMET status '+str(env.get('estado'))+': '+str(env.get('descripcion','')))
    data_url=env.get('datos')
    if not data_url:raise ValueError('AEMET returned no datos URL')
    u=urlparse(data_url)
    if u.scheme!='https' or not (u.hostname or '').endswith('.aemet.es'):
        raise ValueError('Unexpected AEMET data host: '+str(u.hostname))
    rr=api_request(session,data_url)
    return rr.content


def aemet_inventory(session,key,root):
    cache=root/'raw'/'aemet'/'station_inventory.json'
    if cache.exists():
        try:return json.loads(cache.read_bytes())
        except Exception:pass
    data=aemet_call(session,'/valores/climatologicos/inventarioestaciones/todasestaciones',key)
    v=json.loads(data)
    if not isinstance(v,list):raise ValueError('AEMET inventory is not an array')
    atomic_write(cache,data)
    return v


def nearby_stations(inventory,sites,n=5,radius_km=150):
    matches=[]
    for item in inventory:
        slat=dms_to_decimal(item.get('latitud',''))
        slon=dms_to_decimal(item.get('longitud',''))
        if slat is None or slon is None or not item.get('indicativo'):continue
        d=min(haversine(slat,slon,s['lat'],s['lon']) for s in sites)
        if d <=radius_km: matches.append(dict(code=item['indicativo'],name=item.get('nombre',''),
                province=item.get('provincia',''),lat=slat,lon=slon,nearest_site_km=round(d,2)))
    return sorted(matches,key=lambda x:x['nearest_site_km'])[:n]


def aemet_one(session,key,st,year,half,root,overwrite=False):
    if half not in ('H1','H2'): raise ValueError('half must be H1/H2')
    p=root/'raw'/'aemet'/'daily'/st['code']/f'{year}_{half}.json'
    if p.exists() and not overwrite:
        try:
            o=json.loads(p.read_bytes())
            if isinstance(o,list):return ('cached',o,p)
        except Exception:pass
    first,last = (f'{year}-01-01',f'{year}-06-30') if half=='H1' else (f'{year}-07-01',f'{year}-12-31')
    path=f'/valores/climatologicos/diarios/datos/fechaini/{first}T00:00:00UTC/fechafin/{last}T23:59:59UTC/estacion/{st["code"]}'
    data=aemet_call(session,path,key)
    o=json.loads(data)
    if not isinstance(o,list):raise ValueError('AEMET daily data not an array')
    atomic_write(p,data)
    return ('downloaded',o,p)


def write_csv(path,columns,rows,gzip_output=False):
    path.parent.mkdir(parents=True,exist_ok=True)
    op=(lambda: gzip.open(path,'wt',encoding='utf-8',newline='')) if gzip_output else (lambda:open(path,'w',encoding='utf-8',newline=''))
    with op() as f:
        writer=csv.DictWriter(f,fieldnames=columns,extrasaction='ignore');writer.writeheader()
        for r in rows:writer.writerow(r)


def compile_outputs(root, sites,years,selected):
    out=root/'output'; out.mkdir(parents=True,exist_ok=True)
    complete=[]
    ncounts=defaultdict(lambda:{'valid':0,'missing':0,'hours':0,'days':0})
    daily=defaultdict(lambda:[0.,0.,0,0])
    nasaout=out/'nasa_power_hourly_wind_2010_2025.csv.gz'
    with gzip.open(nasaout,'wt',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['site_id','time_utc','ws10m_mps','ws50m_mps','source'])
        for s in sites:
            for year in years:
                p=root/'raw'/'nasa_power'/s['id']/f'{year}.json'
                if not p.exists(): continue
                try: o=nasa_valid(p.read_bytes());recs=nasa_records(o,s,year)
                except Exception as e: print('  Skipping bad NASA response:',p,e);continue
                expected=8784 if __import__('calendar').isleap(year) else 8760
                ncounts[s['id']]['hours']+=len(recs)
                complete.append(dict(site_id=s['id'],year=year,hours=len(recs),expected=expected,complete=len(recs)==expected))
                for r in recs:
                    w.writerow([r['site_id'],r['time_utc'],r['ws10m_mps'] if r['ws10m_mps'] is not None else '',
                                r['ws50m_mps'] if r['ws50m_mps'] is not None else '',r['source']])
                    if r['ws10m_mps'] is not None and r['ws50m_mps'] is not None:
                        date=r['time_utc'][:10]; v=daily[(r['site_id'],date)]
                        v[0]+=r['ws10m_mps'];v[1]+=r['ws50m_mps'];v[2]+=1
                        ncounts[s['id']]['valid']+=1
                    else:ncounts[s['id']]['missing']+=1
    daily_rows=[{'site_id':s,'date_utc':d,'ws10m_daily_mean_mps':v[0]/v[2],
                 'ws50m_daily_mean_mps':v[1]/v[2],'valid_hours':v[2],
                 'source':'NASA_POWER_MERRA2_REANALYSIS'} for (s,d),v in sorted(daily.items()) if v[2]]
    write_csv(out/'nasa_power_daily_wind.csv',list(daily_rows[0]) if daily_rows else ['site_id','date_utc','ws10m_daily_mean_mps','ws50m_daily_mean_mps','valid_hours','source'],daily_rows)
    write_csv(out/'nasa_power_coverage.csv',['site_id','year','hours','expected','complete'],complete)
    arows=[]
    for st in selected:
        for year in years:
          for half in ('H1','H2'):
            p=root/'raw'/'aemet'/'daily'/st['code']/f'{year}_{half}.json'
            if not p.exists():continue
            try: obs=json.loads(p.read_bytes())
            except Exception: continue
            for o in obs:
                try: date=dt.date.fromisoformat(o['fecha'][:10])
                except Exception:continue
                sp=numeric(o.get('velmedia'))
                if sp is None:continue
                arows.append({'station_code':st['code'],'station_name':st['name'],'date':date.isoformat(),
                    'lat':st['lat'],'lon':st['lon'],'velmedia_mps':sp,'source':'AEMET_OBSERVED_DAILY'})
    acol=['station_code','station_name','date','lat','lon','velmedia_mps','source']
    write_csv(out/'aemet_observed_daily_wind.csv',acol,arows)
    return dict(nasa_hours=sum(x['hours'] for x in complete),nasa_valid_hours=sum(v['valid'] for v in ncounts.values()),
                aemet_daily_records=len(arows),nasa_sites=len([s for s in ncounts if ncounts[s]['hours']]),
                observations_not_equal_turbine_hub_measurements=True)


def run(args,session=None):
    root=Path(args.workdir).resolve();root.mkdir(parents=True,exist_ok=True)
    s_path=Path(args.sites).resolve() if args.sites else (root.parent/'sites.csv' if (root.parent/'sites.csv').exists() else root/'sites.csv')
    sites=load_sites(s_path,comparator=args.comparator)
    sess=session or requests.Session()
    sess.headers['User-Agent']='JilocaResearchWindValidation/1.0 (public research, polite serial download)'
    years=list(range(args.start_year,args.end_year+1))
    log=[]; key=aemet_key(root); stations=[]
    print(f'{len(sites)} points, {len(years)} years. NASA POWER MERRA-2; AEMET observations '+('enabled' if key else 'not configured'))
    for site in sites:
        for y in years:
            print(f'NASA [{site["id"]}] {y}',flush=True)
            try:
                status,obj,p=nasa_one(sess,site,y,root,overwrite=args.refresh)
                n=len(nasa_records(obj,site,y))
                log.append(dict(source='NASA_POWER_MERRA2',target=site['id'],year=y,status=status,records=n,file=str(p.relative_to(root)),sha256=sha(p.read_bytes()),error=''))
            except Exception as e:
                print(f'  FAILED: {e}');log.append(dict(source='NASA_POWER_MERRA2',target=site['id'],year=y,status='FAILED',records=0,file='',sha256='',error=str(e)[:400]))
            if args.sleep>0:time.sleep(args.sleep)
    if key:
        try:
            inv=aemet_inventory(sess,key,root)
            stations=nearby_stations(inv,sites,args.nearest,args.radius_km)
            write_csv(root/'output'/'aemet_nearby_station_inventory.csv',
                      ['code','name','province','lat','lon','nearest_site_km'],stations)
            print('Closest AEMET stations:',[(s['code'],s['name'],s['nearest_site_km']) for s in stations])
            for st in stations:
                for year in years:
                  for half in ('H1','H2'):
                    print(f'AEMET [{st["code"]}] {year} {half}',flush=True)
                    try:
                        status,observations,p=aemet_one(sess,key,st,year,half,root,overwrite=args.refresh)
                        log.append(dict(source='AEMET_OBSERVED',target=st['code'],year=f'{year}_{half}',status=status,
                                        records=len(observations),file=str(p.relative_to(root)),sha256=sha(p.read_bytes()),error=''))
                    except Exception as e:
                        print(f'  FAILED: {e}');log.append(dict(source='AEMET_OBSERVED',target=st['code'],year=f'{year}_{half}',
                                             status='FAILED',records=0,file='',sha256='',error=str(e)[:400]))
                    if args.sleep>0:time.sleep(args.sleep)
        except Exception as e:
            print('AEMET inventory failed:',e)
            log.append(dict(source='AEMET_OBSERVED',target='inventory',year='',status='FAILED',records=0,file='',sha256='',error=str(e)[:400]))
    summary=compile_outputs(root,sites,years,stations)
    write_csv(root/'output'/'download_manifest.csv',
              ['source','target','year','status','records','file','sha256','error'],log)
    report={'timestamp_utc':iso_now(),'years':[args.start_year,args.end_year],
            'sources':{'nasa':'NASA POWER MERRA-2-derived reanalysis WS10M/WS50M (not field measured)',
                       'aemet':'Validated daily station wind observations (if API key supplied)',
                       'original_jiloca':'Open-Meteo ECMWF ERA5-Seamless 100m baseline; untouched'},
            'nasa_met_grid_note':'Approximately 0.5x0.625 degree MERRA-2 resolution; some nearby sites share pixels',
            'sites':[s['id'] for s in sites], 'selected_aemet_stations':stations,
            'counts':summary,'failed_requests':sum(x['status']=='FAILED' for x in log)}
    atomic_write(root/'output'/'download_report.json',json.dumps(report,indent=2,ensure_ascii=False).encode())
    print('\nSaved:',root/'output');print('Counts:',summary,'failed_requests:',report['failed_requests'])
    return 0 if summary['nasa_valid_hours']>0 else 2


def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workdir',default=str(BASE))
    p.add_argument('--sites',help='Path to original 10-site model sites.csv')
    p.add_argument('--start-year',type=int,default=2010)
    p.add_argument('--end-year',type=int,default=2025)
    p.add_argument('--sleep',type=float,default=1.2,help='Polite delay between calls in seconds')
    p.add_argument('--nearest',type=int,default=5,help='AEMET daily observed stations nearest to corridor')
    p.add_argument('--radius-km',type=float,default=150.)
    p.add_argument('--comparator',action='store_true',help='Also obtain wind for Mora gas comparator climate proxy')
    p.add_argument('--refresh',action='store_true',help='Redownload even if valid cache exists')
    args=p.parse_args()
    if args.start_year>args.end_year or args.start_year<1980: p.error('Invalid year range')
    return run(args)

if __name__=='__main__':sys.exit(cli())
