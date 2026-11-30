"""Synthetic parser tests only; never produce observed market results."""
import pandas as pd,numpy as np
from collect_omie_archive_v9_9 import normalize
rows=[]
for day in ['2024-03-31','2024-10-27','2025-10-26','2025-12-31','2026-01-01']:
 d=pd.Timestamp(day);start=d.tz_localize('Europe/Madrid').tz_convert('UTC');end=(d+pd.Timedelta(days=1)).tz_localize('Europe/Madrid').tz_convert('UTC');step=15 if d>=pd.Timestamp('2025-10-01') else 60;n=int((end-start)/pd.Timedelta(minutes=step));rows.extend({'date':day,'hour':j+1,'price_es':float(j)} for j in range(n))
a=pd.DataFrame(rows);h,audit=normalize(a);assert list(audit.period_count)==[23,25,100,96,96];assert len(h)==121;assert (h.price_eur_per_MWh>=0).all();assert h.loc[h.timestamp_utc.eq(pd.Timestamp('2025-10-25 22:00Z')),'price_eur_per_MWh'].iloc[0]==1.5
try:normalize(a.iloc[1:]);raise AssertionError('missing period not rejected')
except ValueError:pass
print('PASS: synthetic 23/25-hour DST days, 100-period quarter-hour DST day, quarter-hour mean, year boundary and missing period rejection')
