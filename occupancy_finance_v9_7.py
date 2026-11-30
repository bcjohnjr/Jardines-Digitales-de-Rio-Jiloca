"""Commercial paid reservation hours, not GPU activity or electrical load.
Recompute from archived annualized cash costs; physical dispatch is held fixed.
All occupancy, ramp and customer-demand scenarios are illustrative, not forecasts.
"""
from pathlib import Path
import numpy as np
import pandas as pd
R=Path(__file__).resolve().parent; O=R/'V9_7_RESULTS'; O.mkdir(exist_ok=True)
N=485*72*8760; LIFE=25
SCENARIOS={'extreme_downside':.55,'bear':.70,'conservative':.80,'central':.90,'bull':.95,'full':1.0}
def apv(r): return sum((1+r)**-y for y in range(1,LIFE+1))
def hardware_annual(r):
    cash=485*4.2e6*sum((1+r)**-y for y in range(0,LIFE,4))-485*4.2e6*.75/(1+r)**LIFE
    return cash/apv(r)
def profile(o,transition=False):
    # Effective paid share of installed slots. Refresh credit reduces billing only, not modeled power.
    return [min(o,{1:.70,2:.80}.get(y,o))*(1-14/365 if transition and y in range(5,26,4) else 1) if transition else o for y in range(1,LIFE+1)]
def effective(o,r,transition): return sum(p/(1+r)**y for y,p in enumerate(profile(o,transition),1))/apv(r)
def main():
    f=pd.read_csv(R/'V9_4_ECONOMICS/FINANCE_SCENARIOS.csv'); a=pd.read_csv(R/'V9_6_RESULTS/central_carbon_allocation.csv'); rural=a.rural_net.mean()
    rows=[]
    for rec in f.to_dict('records'):
        r=rec['discount_rate_real']; power=rec['annualized_net_project_power_eur']-rec['local_demand_MWh_yr']*rec['base_grid_purchase_eur_MWh']; comm=rec['community_nonpower_cost_annual_eur']; hw=hardware_annual(r)
        for name,o in SCENARIOS.items():
            for trans in (False,True):
                e=effective(o,r,trans); H=N*e; row=rec.copy();row.update(version='V9.7',occupancy_case=name,stabilized_rental_occupancy=o,stabilized_vacancy=1-o,occupancy_profile='ramp_refresh_credit' if trans else 'constant',discount_weighted_paid_occupancy=e,annual_equivalent_billed_GPU_hours=H,annual_incremental_power_eur=power,annual_incremental_total_eur=power+comm,annual_equivalent_hardware_eur=hw,self_build_minus_grid_power_eur_per_gpu_hour=power/H,nonpower_community_eur_per_gpu_hour=comm/H,total_incremental_vs_grid_plus_community_eur_per_gpu_hour=(power+comm)/H,illustrative_GPU_hardware_refresh_eur_per_gpu_hour=hw/H,community_nonpower_cost_per_tCO2e_eur=comm/rural if rec['design']=='regionalproxy_200MW' else np.nan)
                rows.append(row)
    allf=pd.DataFrame(rows);allf.to_csv(O/'finance_occupancy_scenarios.csv',index=False)
    b=allf.query('design=="regionalproxy_200MW" and discount_rate_real==.07 and price_case=="flat_eur30_sensitivity"').copy();b.to_csv(O/'central_occupancy_sensitivity.csv',index=False)
    central=b.query('occupancy_case=="central" and occupancy_profile=="constant"').iloc[0];c=central.total_incremental_vs_grid_plus_community_eur_per_gpu_hour;A=central.annual_incremental_total_eur; H=central.annual_equivalent_billed_GPU_hours
    base=[]
    for t in (60,85,114):
        for _,v in b.iterrows():
            power=(v.net_power_cost_eur_local_MWh-t)*v.local_demand_MWh_yr;h=v.annual_equivalent_billed_GPU_hours
            base.append(dict(grid_or_PPA_eur_MWh=t,occupancy_case=v.occupancy_case,occupancy_profile=v.occupancy_profile,paid_occupancy=v.discount_weighted_paid_occupancy,power_extra_eur_GPUh=power/h,community_eur_GPUh=v.nonpower_community_eur_per_gpu_hour,total_extra_eur_GPUh=power/h+v.nonpower_community_eur_per_gpu_hour,hardware_eur_GPUh=v.illustrative_GPU_hardware_refresh_eur_per_gpu_hour))
    pd.DataFrame(base).to_csv(O/'ppa_grid_gpu_comparison.csv',index=False)
    direct=[]
    for _,v in b.iterrows():
        for B in (4,6,8,10):
            for k in (.5,.75,1):
                direct.append(dict(occupancy_case=v.occupancy_case,occupancy_profile=v.occupancy_profile,base_rental_eur_GPUh=B,operator_retention=k,required_rental_premium_pct=100*v.total_incremental_vs_grid_plus_community_eur_per_gpu_hour/(B*k)))
    pd.DataFrame(direct).to_csv(O/'direct_rental_thresholds.csv',index=False)
    demand=[]
    # R, m normalized per baseline paid rental hour or baseline service-volume equivalent, respectively.
    # Spare reservation: existing rent is sunk, so no additional surcharge until effective service capacity is exhausted.
    # Expansion: proportional new paid rental hours, conservative same-fleet limit; not computational utilization.
    for mode in ('reserved_spare','additional_rental'):
      for q in (.60,.80,1.):
       for R0 in (5,10,20):
        for p in (0,.025,.05,.075,.10):
         for k in (.5,.9,1):
          for m in (1,2,4):
           z=R0*p*k; extra=c if mode=='additional_rental' else 0; den=m+z-extra
           g=0 if z>=c else ((c-z)/den if den>0 else np.inf)
           cap=(1/.9-1) if mode=='additional_rental' else (1/q-1)
           demand.append(dict(mode=mode,assumed_service_capacity_use=q,end_user_revenue_per_baseline_paid_GPUh=R0,end_user_price_uplift_pct=100*p,net_price_capture=k,new_service_equivalent_margin_before_incremental_surcharge=m,rental_surcharge_eur_paid_GPUh=c,required_paid_demand_growth_pct=100*g,max_growth_pct=100*cap,feasible_capacity=g<=cap+1e-12,required_fleet_rental_occupancy_pct=90*(1+g) if mode=='additional_rental' else 90,baseline_annual_incremental_cost_eur=A))
    pd.DataFrame(demand).to_csv(O/'provider_end_user_demand_thresholds.csv',index=False)
    yr=[]
    for name,o in SCENARIOS.items():
      for trans in (False,True):
       for y,e in enumerate(profile(o,trans),1):yr.append(dict(case=name,profile='ramp_refresh_credit' if trans else 'constant',year=y,stabilized_occupancy=o,effective_paid_occupancy=e,billed_GPU_hours=N*e,discount_factor=(1.07)**-y))
    pd.DataFrame(yr).to_csv(O/'annual_occupancy_profiles.csv',index=False)
    assert np.allclose(allf.total_incremental_vs_grid_plus_community_eur_per_gpu_hour*allf.annual_equivalent_billed_GPU_hours,allf.annual_incremental_total_eur)
    assert np.allclose(allf.illustrative_GPU_hardware_refresh_eur_per_gpu_hour*allf.annual_equivalent_billed_GPU_hours,allf.annual_equivalent_hardware_eur)
    assert np.isclose(c*H,A) and np.isclose(H,N*.9)
    dd=pd.DataFrame(demand); z=dd.end_user_revenue_per_baseline_paid_GPUh*dd.end_user_price_uplift_pct/100*dd.net_price_capture;g=dd.required_paid_demand_growth_pct/100;extra=np.where(dd['mode'].eq('additional_rental'),c,0); assert ((z*(1+g)+dd.new_service_equivalent_margin_before_incremental_surcharge*g-c-extra*g)>=-1e-8).all()
    print('PASS: all finance, refresh, demand thresholds and capacity constraints');print(b[['occupancy_case','occupancy_profile','discount_weighted_paid_occupancy','annual_equivalent_billed_GPU_hours','total_incremental_vs_grid_plus_community_eur_per_gpu_hour','illustrative_GPU_hardware_refresh_eur_per_gpu_hour']].to_string(index=False));print('central annual incremental',A,'power',central.self_build_minus_grid_power_eur_per_gpu_hour,'community',central.nonpower_community_eur_per_gpu_hour)
if __name__=='__main__':main()
