#!/usr/bin/env python3
"""Download public OMIE Spanish day-ahead marginal prices and normalize to hourly UTC.

Official source: https://www.omie.es/es/file-access-list?realdir=marginalpdbc
Annual ZIPs (older available years) and daily filenames are downloaded from official links.
Public archives may omit early years: report coverage, never synthesize missing prices.

CLI: python omie_collect_v9_4.py --start-year 2018 --end-year 2025
     python omie_collect_v9_4.py --start-year 2020 --end-year 2025 --skip-existing
"""
from __future__ import annotations
import argparse, csv, io, json, re, time, zipfile
from datetime import datetime, date, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from collections import defaultdict
import requests
import pandas as pd

BASE='https://www.omie.es/es/file-download'
MAD=ZoneInfo('Europe/Madrid')
UTC=ZoneInfo('UTC')

def uri(filename):
    # Confirmed OMIE official file-access-list link pattern (not third-party mirrors).
    return BASE+'?filename='+filename+'&parents=marginalpdbc'

def download(session,filename,target,retries=3):
    if target.exists() and target.stat().st_size>100:return True
    for k in range(retries):
        try:
            r=session.get(uri(filename),timeout=30,headers={'User-Agent':'Jiloca research collector (public OMIE files)'})
            if r.status_code==200 and len(r.content)>100 and not r.content.lstrip().startswith((b'<html',b'<!DOCTYPE',b'{"message"')):
                target.write_bytes(r.content);return True
        except requests.RequestException:pass
        time.sleep(2+k*3)
    return False

def parse_file(name,blob):
    # MARGINALPDBC columns: year/month/day/hour Spanish marginal price/Portuguese marginal price.
    raw=blob.decode('latin-1',errors='replace')
    rec=[]
    for line in raw.splitlines():
        cols=[x.strip() for x in line.strip().split(';')]
        if cols and cols[0].upper()=='MARGINALPDBC':cols=cols[1:]
        if len(cols)<5:continue
        try:
            year=int(cols[0]);month=int(cols[1]);day=int(cols[2]);hour=int(cols[3])
            if not (2000<=year<=2035 and 1<=month<=12 and 1<=day<=31 and 1<=hour<=25):continue
            price=float(cols[4].replace('.','').replace(',','.')) if ',' in cols[4] else float(cols[4])
            if not (-1000<=price<=2000):raise ValueError('implausible price')
            rec.append((date(year,month,day),hour,price,name))
        except (ValueError,TypeError):continue
    return rec

def extract_blob(name,blob):
    out=[]
    if blob[:4]==b'PK\x03\x04':
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            for fi in z.infolist():
                if fi.is_dir() or fi.file_size>50_000_000:continue
                out.extend(parse_file(fi.filename,z.read(fi)))
    else:out.extend(parse_file(name,blob))
    return out

def to_utc(rows):
    byday=defaultdict(list)
    for d,period,p,filename in rows:byday[d].append((period,p,filename))
    result=[];bad=[];dup=[]
    for d,entries in sorted(byday.items()):
        # Release-day duplication from multiple archives can be collapsed only when price agrees.
        grouped=defaultdict(list)
        for period,p,filename in entries:grouped[period].append((p,filename))
        if any(max(x[0] for x in rec)-min(x[0] for x in rec)>1e-6 for rec in grouped.values()):
            dup.append(str(d));continue
        unique=sorted((period,vals[-1][0],vals[-1][1]) for period,vals in grouped.items())
        local_start=pd.Timestamp(d.isoformat(),tz='Europe/Madrid')
        local_end=pd.Timestamp((d+timedelta(days=1)).isoformat(),tz='Europe/Madrid')
        instants=pd.date_range(local_start,local_end,freq='h',inclusive='left')
        if [x[0] for x in unique]!=list(range(1,len(instants)+1)):
            bad.append({'date':str(d),'count':len(unique),'expected':len(instants),'periods':[x[0] for x in unique]});continue
        for stamp,(_,pr,fn) in zip(instants,unique):result.append((stamp.tz_convert('UTC'),pr,fn))
    return result,bad,dup

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--start-year',type=int,default=2018);ap.add_argument('--end-year',type=int,default=2025)
    ap.add_argument('--output',type=Path,default=Path('OMIE_PRICE_ARCHIVE'));args=ap.parse_args()
    root=args.output;raw=root/'raw';raw.mkdir(parents=True,exist_ok=True)
    ses=requests.Session();fail=[];allrows=[];files=0
    for y in range(args.start_year,args.end_year+1):
        # Official site exposes yearly ZIP through 2022 and possibly additional archived years.
        name=f'marginalpdbc_{y}.zip';target=raw/name
        if download(ses,name,target):
            rows=extract_blob(name,target.read_bytes());allrows.extend(rows);files+=1
            print(y,'annual zip:',len(rows),'rows',flush=True)
            if rows:continue
        # Newer years: daily OMIE day-ahead release files (usually version .1).
        day=date(y,1,1);stop=date(y+1,1,1)
        while day<stop:
            if day>date.today():break
            key=day.strftime('%Y%m%d');got=False
            for ver in (1,2,3):
                filename=f'marginalpdbc_{key}.{ver}'
                target=raw/filename
                if download(ses,filename,target):
                    rows=extract_blob(filename,target.read_bytes())
                    if rows:
                        allrows.extend(rows);files+=1;got=True;break
            if not got:fail.append(day.isoformat())
            day+=timedelta(days=1)
        print(y,'daily completed, missing dates:',len([x for x in fail if x.startswith(str(y))]),flush=True)
    values,bad,conflicts=to_utc(allrows)
    df=pd.DataFrame(values,columns=['timestamp_utc','price_eur_per_MWh','OMIE_filename'])
    if len(df):
        df['timestamp_utc']=pd.to_datetime(df.timestamp_utc,utc=True)
        df=df.sort_values('timestamp_utc').drop_duplicates('timestamp_utc',keep='last')
    target=root/'OMIE_hourly_public_available_UTC.csv';df.to_csv(target,index=False)
    available=sorted({x.year for x in df.timestamp_utc.dt.tz_convert('Europe/Madrid')}) if len(df) else []
    full=[]
    for y in range(args.start_year,args.end_year+1):
        n=sum((df.timestamp_utc.dt.tz_convert('Europe/Madrid').dt.year==y)) if len(df) else 0
        expected=len(pd.date_range(f'{y}-01-01',f'{y+1}-01-01',freq='h',tz='Europe/Madrid',inclusive='left'))
        if n==expected:full.append(y)
    report={'source':'OMIE official public Spanish day-ahead marginalpdbc','range_requested':[args.start_year,args.end_year],
      'files_downloaded':files,'hourly_rows':len(df),'complete_years':full,'missing_daily_files_count':len(fail),
      'missing_daily_files_first50':fail[:50],'unreadable_dates':bad[:30],'conflicting_versions':conflicts[:30],
      'WARNING':'Public OMIE historical coverage may be incomplete. Never interpolate price years or identify this file as full 2010–2025 when it is not.'}
    (root/'PRICE_COVERAGE_REPORT.json').write_text(json.dumps(report,indent=2))
    print('Saved',target,'complete years',full,'missing days',len(fail))
    if not full:raise SystemExit('FAIL: no complete market-price years. See report.')

if __name__=='__main__':main()
