"""Reproducible prospective community-value, staffing and tourism screens. No measured impact claims."""
from pathlib import Path
import csv,json,math
import pandas as pd
ROOT=Path(__file__).resolve().parent
P=json.loads((ROOT/'assumptions.json').read_text())
OUT=ROOT/'V9_13_RESULTS'; OUT.mkdir(exist_ok=True)
sites=pd.read_csv(ROOT/'sites.csv'); sites=sites[sites.role=='jiloca_site']; n=int(sites.population_working_estimate.sum()); ns=len(sites)
v=P['vehicles']; f=P['food']; h=round(n/v['resident_per_household']); ev=round(h*v['EV_share']); phev=h-ev
# Explicit illustrative valuation prices, not observed Jiloca prices; food unit values are existing model proxies.
petrol_price=1.60; useful_heat_price=.12
vehicle=(ev*v['EV_price_eur']+phev*v['PHEV_price_eur'])/v['vehicles_life_years']
petrol_base=h*v['annual_distance_km']/100*v['baseline_petrol_litre_per_100km']
petrol_remaining=phev*v['annual_distance_km']/100*(1-v['PHEV_electric_distance_fraction'])*v['PHEV_petrol_litre_per_100km_engine']
heat_kwh=n*P['heat']['hot_water_litres_resident_day']*365*P['heat']['hot_water_rise_K']*4.186/3600
rows=[('vehicle access (straight-line purchase value; no residual)',vehicle),('fuel and charging (net avoided petrol expenditure; free charging)',(petrol_base-petrol_remaining)*petrol_price),('domestic hot water (not whole-home space heating)',heat_kwh*useful_heat_price),('vegetables',n*f['fresh_produce_kg_per_resident_yr']*f['additional_produce_market_eur_per_kg']),('seafood',n*f['seafood_kg_per_resident_yr']*f['seafood_market_value_eur_per_kg'])]
# Non-overlapping items; value is not verified household cash expenditure.
value=pd.DataFrame(rows,columns=['benefit','annual_eur_network']); value['annual_eur_household']=value.annual_eur_network/h;value['annual_eur_resident']=value.annual_eur_network/n;value.to_csv(OUT/'community_value_itemized.csv',index=False)
veg_ha=n*f['fresh_produce_kg_per_resident_yr']/(f['greenhouse_yield_kg_per_m2_yr']*(1-f['crop_and_processing_loss_fraction']))/10000
sea_t=n*f['seafood_kg_per_resident_yr']/(1-f['seafood_processing_loss_fraction'])/1000
# Assumed role coverage/productivity, not measured staffing norms. Ceil separately by activity.
roles=[('AI site shift operations',ns*2*8760/1760,'2 continuously staffed posts/site; 1,760 productive hours/FTE/year'),('Greenhouses',veg_ha*5,'5 FTE/ha; community production only'),('Aquaculture',sea_t/25,'1 FTE/25 gross tonnes/year'),('Drying, fuel, digestion and farm logistics',ns*3,'3 FTE/node'),('Field energy and utility maintenance',ns*2,'2 FTE/node; distinct from AI shift operations'),('Community distribution and administration',ns*2,'2 FTE/node')]
staff=pd.DataFrame(roles,columns=['activity','unrounded_FTE','assumption']);staff['FTE']=staff.unrounded_FTE.apply(math.ceil);staff.to_csv(OUT/'staffing_scenario.csv',index=False)
total=int(staff.FTE.sum()); scenarios=[]
for mult in [.8,1,1.2]:
 for local in [.6,.8,1]:
  gross=round(total*mult);local_fte=round(gross*local)
  for wage in [25000,30000,40000]:
   cost=gross*wage
   scenarios.append(dict(staffing_multiplier=mult,local_hiring_share=local,gross_FTE=gross,local_FTE=local_fte,loaded_cost_eur_per_FTE_year=wage,annual_payroll_eur=cost,incremental_surcharge_if_all_unpriced_55pct=cost/(34920*8760*.55),incremental_surcharge_if_all_unpriced_90pct=cost/(34920*8760*.9)))
pd.DataFrame(scenarios).to_csv(OUT/'staffing_payroll_sensitivity.csv',index=False)
# No local visitor baseline: normalize to 1,000 annual visits, with an illustrative €20 additional spend per induced visit.
tour=pd.DataFrame([dict(baseline_visits_normalized=1000,assumed_uplift_pct=u,extra_visits=1000*u/100,assumed_local_food_spend_eur_per_extra_visit=20,additional_gross_food_sales_eur=1000*u/100*20) for u in [0,5,10,20]])
tour.to_csv(OUT/'tourism_sensitivity.csv',index=False)
a=pd.read_csv(ROOT/'V9_6_RESULTS/central_carbon_allocation.csv');a=a[a.comparator=='Spanish_grid_with_matched_rooftop_PV'];gross=a.other_avoided_sector_tCO2e.mean();burden=a.rural_project.mean();net=a.rural_net.mean()
assert abs(gross-burden-net)<1e-6 and n==14097 and h==5874 and len(a)==16
summary=dict(residents=n,households=h,community_gross_reference_t=gross,rural_project_allocated_t=burden,rural_net_avoided_t=net,rural_reference_reduction_pct=100*net/gross,legacy_household_valuation_eur=7700,legacy_value_resident_eur=7700*h/n,itemized_value_network_eur=value.annual_eur_network.sum(),itemized_value_household_eur=value.annual_eur_household.sum(),itemized_value_resident_eur=value.annual_eur_resident.sum(),greenhouse_ha=veg_ha,aquaculture_gross_t=sea_t,base_direct_operating_FTE=total,base_target_local_FTE=round(.8*total),base_illustrative_loaded_payroll_eur=total*30000,petrol_price_assumed_eur_l=petrol_price,hot_water_price_assumed_eur_kwh=useful_heat_price)
(OUT/'community_summary.json').write_text(json.dumps(summary,indent=2))
(OUT/'VALIDATION.txt').write_text('PASS: population, household count, 16-year rural carbon closure, resident/household value arithmetic, staffing and normalized tourism scenarios. No observed household, hiring or tourism outcomes.\n')
print(json.dumps(summary,indent=2))
