from pathlib import Path
import pandas as pd,numpy as np
R=Path(__file__).resolve().parent;O=R/'V9_7_RESULTS';f=pd.read_csv(O/'finance_occupancy_scenarios.csv');b=pd.read_csv(O/'central_occupancy_sensitivity.csv');p=pd.read_csv(O/'annual_occupancy_profiles.csv');d=pd.read_csv(O/'provider_end_user_demand_thresholds.csv');a=pd.read_csv(R/'V9_6_RESULTS/central_carbon_allocation.csv')
assert np.allclose(a.IT_net+a.rural_net,a.physically_consistent_gross_reduction_tCO2e)
assert np.allclose(f.annual_equivalent_billed_GPU_hours*f.total_incremental_vs_grid_plus_community_eur_per_gpu_hour,f.annual_incremental_total_eur)
assert np.allclose(f.annual_equivalent_billed_GPU_hours*f.illustrative_GPU_hardware_refresh_eur_per_gpu_hour,f.annual_equivalent_hardware_eur)
assert (f.discount_weighted_paid_occupancy<=f.stabilized_rental_occupancy+1e-12).all()
const=b.query('occupancy_profile=="constant"').sort_values('stabilized_rental_occupancy');assert const.total_incremental_vs_grid_plus_community_eur_per_gpu_hour.is_monotonic_decreasing
c=const.query('occupancy_case=="central"').iloc[0];old=const.query('occupancy_case=="extreme_downside"').iloc[0]
assert np.isclose(c.annual_equivalent_billed_GPU_hours,275309280);assert np.isclose(c.total_incremental_vs_grid_plus_community_eur_per_gpu_hour,.2913073842);assert np.isclose(old.total_incremental_vs_grid_plus_community_eur_per_gpu_hour,.4766848105)
for (case,prof),g in p.groupby(['case','profile']):
 assert len(g)==25; rec=b[(b.occupancy_case==case)&(b.occupancy_profile==prof)].iloc[0];assert np.isclose((g.billed_GPU_hours*g.discount_factor).sum()/g.discount_factor.sum(),rec.annual_equivalent_billed_GPU_hours)
z=d.end_user_revenue_per_baseline_paid_GPUh*d.end_user_price_uplift_pct/100*d.net_price_capture;x=d.required_paid_demand_growth_pct/100;c=d.rental_surcharge_eur_paid_GPUh;extra=np.where(d['mode'].eq('additional_rental'),c,0);m=d.new_service_equivalent_margin_before_incremental_surcharge
assert ((z*(1+x)+m*x-c-extra*x)>=-1e-8).all();assert (d.feasible_capacity==(d.required_paid_demand_growth_pct<=d.max_growth_pct+1e-10)).all()
print(f'PASS: {len(f)} finance scenarios, {len(p)} occupancy year rows, {len(d)} downstream scenarios; central and legacy cost reconciliation; central carbon balance unchanged.')
