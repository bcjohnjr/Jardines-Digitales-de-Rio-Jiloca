#!/usr/bin/env python3
"""Jiloca, Spanish gas/grid campus, SpaceX Starmind comparison.
All source-backed facts and unverified assumptions are explicitly distinguished.
Single-folder operation: Python standard library only.
"""
from __future__ import annotations
import csv,json,math
from pathlib import Path
R=Path(__file__).resolve().parent
P=json.loads((R/'triple_comparison_assumptions.json').read_text(encoding='utf-8'))
A=json.loads((R/'assumptions.json').read_text(encoding='utf-8'))
G=json.loads((R/'gpu_finance_assumptions.json').read_text(encoding='utf-8'))
D=json.loads((R/'SUMMARY_16YEAR_CONDITIONAL.json').read_text(encoding='utf-8'))[0]
T=json.loads((R/'COMMUNITY_FIRST_THERMAL_HEAT_BALANCE.json').read_text(encoding='utf-8'))

def rows(name):
 with (R/name).open(newline='',encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def avg(rs,k):return sum(float(r[k]) for r in rs)/len(rs)
def write_csv(name,rs):
 assert rs
 with (R/name).open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
def annuity(rate,years):return rate/(1-(1+rate)**(-years))
def pv_replacement(initial,year,period=4,years=20,factor=1,rate=.07):
 return sum(initial*(factor if y else 1)/(1+rate)**y for y in range(0,years,period))

c=P['financial'];m=P['marketing'];h=P['household'];s=P['satellites']
site=rows('TEN_SITE_POPULATION_IT_FOOD_AQUACULTURE_VEHICLES.csv')
community_cost=rows('COMMUNITY_FIRST_ANNUAL_ECONOMICS.csv')
grid=rows('COMMUNITY_FIRST_ANNUAL_GRID_BACKUP.csv')
co2=rows('COMMUNITY_FIRST_ANNUAL_CO2e_LEDGER.csv')
pop=int(D['population']);hh=int(D['free_vehicles']);gpus=sum(int(r['B300_GPUs_whole']) for r in rows('B300_NODE_FLEET.csv'))
network_it_mw=float(D['IT_MW']);rack_count=gpus//72;hours=8766
assert hh==sum(int(r['vehicles_free']) for r in site)
assert int(gpus)%72==0

# Source-based thermal water validation: manufacturer at inlet 45 C, 177 L/min and ~121.5 kW liquid.
ln_kw=135*.90;flow_lpm=177
rise_C=ln_kw/((flow_lpm/60)*4.186)
thermal_note={'rack_nominal_total_power_kW_lenovo':135,'liquid_fraction_approx':0.90,
 'liquid_heat_kW':ln_kw,'rack_flow_L_min_45C_supply_lenovo':flow_lpm,
 'thermally_inferred_return_C':45+rise_C,'is_60C_return_OEM_approved':False,
 'central_heat_pump_kWh':0,'nominal_GPU_rack_inlet_C':45,
 'note':'45C is rack coolant inlet; actual facility loop must allow CDU HX approach. Return computed, not a manufacturer upper limit. ~10% heat is air-side.'}
(R/'GB300_45C_DIRECT_COOLING_CHECK.json').write_text(json.dumps(thermal_note,indent=2)+'\n')

# Carbon: only the compared sectors in the existing V7 simulation, NOT a total village inventory.
credits=['gas_compute_reference_tCO2e','petrol_avoided_gross_tCO2e','hotwater_fossil_avoided_tCO2e_assumed',
 'alfalfa_reference_fossil_avoided_tCO2e','manure_methane_avoided_tCO2e','Asparagopsis_75pct_enteric_methane_avoided_tCO2e',
 'verified_mineral_N_replacement_credit_assumed_tCO2e','farmer_renewable_fuel_net_fossil_substitution_tCO2e']
carbon_rows=[]
for row in co2:
 baseline=sum(float(row[k]) for k in credits)
 net=float(row['TOTAL_net_avoided_tCO2e_conditional'])
 project=baseline-net
 carbon_rows.append({'year':row['year'],'matched_gas_campus_plus_existing_community_selected_scope_tCO2e':round(baseline,3),
  'jardines_net_tCO2e_selected_scope':round(project,3),'avoided_tCO2e':round(net,3),
  'reduction_pct_of_selected_comparator_scope':round(net/baseline*100,3),
  'status':'conditional project model; NOT a verified municipality emissions inventory'})
write_csv('COMMUNITY_CO2e_HEADLINE_16YEARS.csv',carbon_rows)
base=avg(carbon_rows,'matched_gas_campus_plus_existing_community_selected_scope_tCO2e');project=avg(carbon_rows,'jardines_net_tCO2e_selected_scope')
red=avg(carbon_rows,'avoided_tCO2e');fraction=red/base

# Annual household avoided purchases vs a 50k-EUR personally-owned alternative:
# a non-profit-owned free-use vehicle is not a 50k transfer of ownership or proof of tax exemption.
free_veg=pop*146;free_fish=pop*46
hh_components={
 'vehicle_annual_equivalent_eur':hh and c['vehicle_price_eur']/c['vehicle_economic_use_years'],
 'vehicle_charging_eur':T['free_vehicle_charging_MWh_per_year']*1000*h['retail_charging_eur_per_kWh']/hh,
 'free_vegetables_eur':free_veg*h['retail_vegetables_eur_per_kg']/hh,
 'free_seafood_eur':free_fish*h['retail_seafood_eur_per_kg']/hh,
 'space_heat_eur':T['yearly_thermal_breakdown_served_MWh']['space_heat']*1000*h['reference_heat_eur_per_kWh']/hh,
 'hot_water_eur':T['yearly_thermal_breakdown_served_MWh']['hot_water']*1000*h['reference_heat_eur_per_kWh']/hh}
benefit=sum(hh_components.values())
write_csv('HOUSEHOLD_ANNUAL_BENEFIT.csv',[{'population':pop,'free_vehicle_households':hh,'component':k,'annual_eur_per_household':round(v,2),
'annual_value_eur_network':round(v*hh,2),'caveat':'Scenario value in kind; not an audited cash saving or tax-free transfer'} for k,v in hh_components.items()]+
[{'population':pop,'free_vehicle_households':hh,'component':'TOTAL_NONADDITIVE_TO_RETAIL_BASELINE_IF_HOUSEHOLDS_ALREADY_RECEIVE_SUBSIDIES',
 'annual_eur_per_household':round(benefit,2),'annual_value_eur_network':round(benefit*hh,2),
 'caveat':'The €50k vehicle remains owned by nonprofit; tax/insurance/maintenance/lease alternatives unvalidated'}])

# Premium studies provide evidence of *willingness* not observed Jiloca demand.
# User food gift quantities are NOT sold. Commercial surplus and independent farmer product lines only.
scenario_rows=[]
for premium in m['premium_sensitivity_fraction']:
 for category,x in m['products'].items():
  annual_kg=(max(0,D['greenhouse_area_m2']*A['food']['greenhouse_yield_kg_per_m2_yr']*.85-free_veg)
   if category=='community_free_vegetables_not_for_sale' else x['assumed_commercial_kg_per_year'])
  # The commercial expansion case is alternative separately; do not sell free allocated vegetables.
  if category=='commercial_expansion_vegetables':
   annual_kg=max(0,A['food']['greenhouse_commercial_expansion_area_m2']*A['food']['greenhouse_yield_kg_per_m2_yr']*.85-free_veg)
  marketable=annual_kg*x['sale_fraction']
  scenario_rows.append({'premium_fraction':premium,'product':category,'assumed_commercial_kg_year':round(annual_kg),
   'sale_fraction':x['sale_fraction'],'base_eur_kg':x['base_eur_kg'],
   'base_sales_eur':round(marketable*x['base_eur_kg'],2),
   'incremental_premium_revenue_eur':round(marketable*x['base_eur_kg']*premium,2),
   'incremental_margin_eur_unverified':round(marketable*x['base_eur_kg']*premium*x['incremental_margin_capture_fraction'],2),
   'scope':'additional commercial sales only; independent farms require contracts and proof of volume'})
write_csv('FARMER_ECOLABEL_PREMIUM_SCENARIOS.csv',scenario_rows)

# Apples-to-apples: compare matched 64.8462 MW IT, common 31,464 B300-equivalent GPUs.
# Four-year replacement, price to buy racks absent from OEM datasheet: all assumptions user-changeable.
rate=c['real_discount_rate'];Y=c['evaluation_years'];crf=annuity(rate,Y)
land_initial=rack_count*c['liquid_GB300_rack_eur_assumed']
land_gpu_pv=pv_replacement(land_initial,0,4,Y,c['land_gpu_upgrade_relative_to_first_purchase'],rate)
# add capex from community model only once (energy/farm programme), no double-count existing GPU capex.
jiloca_annual_net=avg(community_cost,'net_annual_cost_eur_conditional')
grid_annual_kwh=network_it_mw*1000*hours*c['grid_PUE']
land_grid_energy_eur=grid_annual_kwh*c['spain_grid_eur_per_kWh']
land_gas_energy_eur=grid_annual_kwh*c['gas_plant_fuel_eur_per_kWh_e_net']
land_facility_annual=c['traditional_facility_annual_eur_per_IT_MW']*network_it_mw
# normalized annualized equipment over 20 yrs, already PV'ed for refresh.
land_gpu_equiv=land_gpu_pv*crf
# Gas mega campus at 300MW nameplate: matched allocation costs use the load share; not 300MW utilization.
# Space uses *hypothetical* 175kW/module; actual power envelope and B300 equivalence not vendor-proven.
space_records=[]
for scenario,cfg in s['scenarios'].items():
 it_per_sat=s['reported_nominal_compute_power_kW_per_module']/1000*cfg['fraction_power_usable_for_B300_equivalent_compute']
 modules=math.ceil(network_it_mw/it_per_sat)
 each_cost=cfg['satellite_assembly_eur']+cfg['satellite_mass_kg']*cfg['launch_eur_per_kg']
 launch_pv=pv_replacement(modules*each_cost,0,4,Y,cfg['replacement_unit_factor_after_first'],rate)
 ops=modules*cfg['annual_orbital_maintenance_ground_eur_per_unit']
 datacomm=cfg['annual_optical_ground_gateway_eur']
 space_annual=launch_pv*crf+ops+datacomm
 power_per_sat=s['reported_nominal_compute_power_kW_per_module']/cfg['solar_system_electric_efficiency']
 solar_m2=power_per_sat*1000/(s['solar_flux_W_m2']*cfg['solar_panel_efficiency']*cfg['sunlit_duty_fraction'])
 reject_heat_kw=s['reported_nominal_compute_power_kW_per_module']*cfg['heat_fraction_of_electrical_power']
 ideal_radiator_m2=reject_heat_kw*1000/(cfg['radiator_effectiveness_fraction']*cfg['radiator_emissivity']*5.670374419e-8*cfg['radiator_K']**4)
 space_records.append({'configuration':scenario,'matched_IT_MW':network_it_mw,
 'hypothetical_compute_kW_per_satellite':round(it_per_sat*1000,2),'satellite_count_to_match_IT':modules,
 'FCC_constellation_cap':1000000,'satellites_are_real_GPU_shipments':False,
 'assumed_satellite_mass_tonnes':cfg['satellite_mass_kg']/1000,
 'minimum_solar_array_area_m2_per_satellite_screen':round(solar_m2,2),
 'radiator_projected_area_m2_per_satellite_screen':round(ideal_radiator_m2,2),
 'annualized_all_in_ORBITAL_computing_cost_eur_excl_gpu_equivalence_validation':round(space_annual),
 'indicative_eur_per_GPU_equiv_hour':round(space_annual/(gpus*hours*c['utilization_fraction']),3),
 'one_way_vacuum_lighttime_ms_at_altitude':round(s['orbit_altitude_km']/299792.458*1000,4),
 'assumed_real_world_Earth_RTT_ms':cfg['earth_service_RTT_ms'],
 'dense_training_feasibility':'NOT DEMONSTRATED: no verified optical fabric / NCCL benchmark / same GPU performance',
 'four_year_in_place_GPU_upgrade':'NOT DEMONSTRATED: assumes whole satellite replenishment',
 'community_local_benefits':'None of Jiloca resident food, heating, vehicle or farm programmes established in this architecture',
 'source_status':'FCC granted conditional RF authority in 2026; mass/cost/radiator/GPU payload assumptions NOT verified'})
write_csv('SPACEXAI_ORBITAL_SCENARIO_COST_LATENCY_UPGRADES.csv',space_records)

# Perspective on match-model options: avoid pretending tax regimes/campus procurement are identical.
cmp=[
 {'architecture':'JARDINES DIGITALES 10 LIQUID-COOLED SITES', 'annual_known_network_eur_ex_GPU_buy_refresh':round(jiloca_annual_net),
 'annualized_liquid_cooled_GPU_purchase_and_4y_refresh_eur':round(land_gpu_equiv),
 'annualized_total_model_eur':round(jiloca_annual_net+land_gpu_equiv),
 'conditional_CO2e_annual_t':'See separate matched gas+community ledger: '+str(round(red)),
 'community_local_benefit_annual_eur':round(benefit*hh),
 'status':'conditional community-first, 660MW solar/555MW wind, unapproved 200MW interconnect; exclusions remain'},
 {'architecture':'SPAIN 300MW NAMEPLATE NATURAL GAS MEGA CAMPUS (64.846MW IT SERVICE EQUIVALENT)',
 'annual_known_network_eur_ex_GPU_buy_refresh':round(land_gas_energy_eur+land_facility_annual),
 'annualized_liquid_cooled_GPU_purchase_and_4y_refresh_eur':round(land_gpu_equiv),
 'annualized_total_model_eur':round(land_gas_energy_eur+land_facility_annual+land_gpu_equiv),
 'conditional_CO2e_annual_t':round(avg(co2,'gas_compute_reference_tCO2e')),
 'community_local_benefit_annual_eur':0,
 'status':'natural gas SOFC model comparator; fuel €/kWh_e and facility fees assumed; 300MW plant CAPEX shared only by service usage'},
 {'architecture':'SPAIN GRID-POWERED MEGA CAMPUS (64.846MW IT SERVICE EQUIVALENT)',
 'annual_known_network_eur_ex_GPU_buy_refresh':round(land_grid_energy_eur+land_facility_annual),
 'annualized_liquid_cooled_GPU_purchase_and_4y_refresh_eur':round(land_gpu_equiv),
 'annualized_total_model_eur':round(land_grid_energy_eur+land_facility_annual+land_gpu_equiv),
 'conditional_CO2e_annual_t':round(grid_annual_kwh/1000*A['renewables']['grid_average_tCO2e_per_MWh_scenario']),
 'community_local_benefit_annual_eur':0,
 'status':'Spanish grid location-average operational Scope 2 approximation only; no full supply chain'},
]
for p in space_records:
 cmp.append({'architecture':'SPACEXAI STARMIND ORBITAL '+p['configuration'],
 'annual_known_network_eur_ex_GPU_buy_refresh':p['annualized_all_in_ORBITAL_computing_cost_eur_excl_gpu_equivalence_validation'],
 'annualized_liquid_cooled_GPU_purchase_and_4y_refresh_eur':'NOT SEPARATE: hypothetical satellite assembly cost embeds orbital payload',
 'annualized_total_model_eur':p['annualized_all_in_ORBITAL_computing_cost_eur_excl_gpu_equivalence_validation'],
 'conditional_CO2e_annual_t':'UNKNOWN: launch/reentry/materials/ground network LCA not modelled',
 'community_local_benefit_annual_eur':0,'status':'Unverified cost/mass/GPU-equivalence assumptions; 2026 conditional RF authorization not built system'})
write_csv('THREE_WAY_SPANISH_GAS_GRID_SPACEXAI_COMPARISON.csv',cmp)

out={'version':'V7.1 direct 45C inlet 55C return, no central heat pumps','pop':pop,'households':hh,'IT_MW':network_it_mw,
 'liquid_GB300_NVl72_racks':rack_count,'B300_GPUs':gpus,'annual_household_value_eur':round(benefit,2),
 'total_annual_household_value_eur':round(benefit*hh,2),
 'condition_CO2e_avoided_t_per_year_selected_scope':round(red,2),
 'condition_CO2e_avoided_fraction_selected_scope':round(fraction,5),
 'gas_and_community_comparator_scope_annual_tCO2e':round(base,2),
 'Jiloca_net_model_selected_scope_annual_tCO2e':round(project,2),
 'annual_import_GWh':round(D['annual_grid_import_MWh_16yr_mean']/1000,2),
 'annual_export_GWh':round(D['annual_grid_export_MWh_16yr_mean']/1000,2),
 'heat_pump_consumption_MWh_per_year':0,'satellite_scenarios':space_records,
 'special_caveats':['Not a real-world CO2e inventory of all activities in these villages',
 'Warm-rack return is NOT automatically fit for all farm dryer or potable water heating temperatures',
 'Nonprofit-owned car does not automatically avoid Spanish tax or benefit-in-kind treatment',
 'Premiums only hypothetical additional commercial sales, not free community produce',
 '4-year orbital hardware replacement and all Starmind economics are hypothetical']}
(R/'DIRECT_WATER_THREE_WAY_RESEARCH_SUMMARY.json').write_text(json.dumps(out,indent=2)+'\n')
print('[CORRECTED DIRECT WATER] 45C in, %.2fC out; HP power = 0'%thermal_note['thermally_inferred_return_C'])
print('[HOUSEHOLD] €%.0f/household/year scenario value; [%d households]'%(benefit,hh))
print('[CO2e] %.0f t/year reduction; %.1f%% of matched selected sector baseline, NOT community total inventory'%(red,fraction*100))
print('[STARMIND] %d unverified sensitivity configurations; no fielded 1M satellite assumption'%len(space_records))
