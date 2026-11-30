"""Illustrative two-sided market threshold; no measured price elasticity."""
from pathlib import Path
import pandas as pd
R=Path(__file__).resolve().parent; O=R/'V9_6_RESULTS';O.mkdir(exist_ok=True)
f=pd.read_csv(R/'V9_4_ECONOMICS/PPA_GRID_GPU_FULL_PRICE_COMPARISON.csv'); c=float(f.loc[f.hypothetical_PPA_or_grid_price_eur_MWh.eq(114),'combined_extra_eur_GPUh'].iloc[0]); N=34920*8760; u0=.55; H=N*u0; A=c*H
rows=[]
for B in (4,6,8,10):
 for k in (.5,.75,1):rows.append(dict(base_rental_eur_GPUh=B,operator_retention=k,required_rental_premium_pct=100*c/(B*k)))
pd.DataFrame(rows).to_csv(O/'direct_rental_thresholds.csv',index=False)
rows=[]
# Provider pays fixed rental surcharge c on all consumed hours (conservative; project receives extra funding as demand grows).
# R is baseline end-user revenue per billed GPUh, k is net marginal price capture after incremental selling costs.
# m is contribution per new hour BEFORE surcharge and price uplift; same service intensity, paid demand growth x.
for R0 in (5,10,20):
 for p in (0,.025,.05,.075,.10):
  for k in (.5,.9,1):
   for m in (1,2,4):
    z=R0*p*k; denom=m+z-c; x=0 if z>=c else ((c-z)/denom if denom>0 else float('inf')); u=u0*(1+x)
    rows.append(dict(end_user_revenue_per_GPUh=R0,end_user_price_uplift_pct=100*p,net_price_capture=k,new_hour_margin_before_surcharge=m,rental_surcharge_eur_GPUh=c,required_paid_demand_growth_pct=100*x,required_utilization_pct=100*u,feasible_capacity=u<=1,baseline_annual_incremental_cost_eur=A))
pd.DataFrame(rows).to_csv(O/'provider_end_user_demand_thresholds.csv',index=False)
print('annual cost',A,'euro per hour',c)
