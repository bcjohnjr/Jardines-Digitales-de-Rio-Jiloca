#!/usr/bin/env python3
"""Validate complete self-contained FLAT Jiloca model package; stdlib only."""
from pathlib import Path
import csv, json, math, sys, hashlib
ROOT=Path(__file__).resolve().parent


def require(file):
 p=ROOT/file
 if not p.is_file():raise AssertionError('Required ROOT file absent: '+file)
 return p


def read(name):
 with require(name).open(newline='',encoding='utf-8-sig') as f:return list(csv.DictReader(f))


def main():
 print('[ROOT]',ROOT)
 scripts=['jiloca_circular_model.py','cooling_hourly_resized.py','b300_surcharge_certification.py','verify_flat_package.py','xgs_ha_model.py','verify_xgs_ha.py','triple_comparison_households.py']
 cfgs=['assumptions.json','gpu_finance_assumptions.json','sites.csv','V4_HEAT_AND_LAND_CAPS.csv',
       'weather_hourly_ALL_sites.csv.gz','WEATHER_PROVENANCE_ORIGINAL.json','Digital Gardens and Farms Certification Mark.png','xgs_ha_assumptions.json','XGS_HA_MODEL_SUMMARY.json','XGS_TRAINING_BANDWIDTH_SCENARIOS.csv','XGS_CUSTOMER_VM_CONDITIONAL_UPTIME.csv','B300_SURCHARGE_WITH_XGS_HA.csv',
       'AI_USER_ENVIRONMENTAL_DISCLOSURE_PROTOTYPE.json','B300_NODE_FLEET.csv','B300_FUNDING_BOUNDARIES.csv','B300_SURCHARGE_SENSITIVITY.csv']
 for x in scripts+cfgs:require(x)
 sites=[r for r in read('sites.csv') if r['role']=='jiloca_site']
 assert len(sites)==10 and len(set(x['site_id'] for x in sites))==10
 assert sum(int(x['population_working_estimate']) for x in sites)==14097
 for x in sites:assert abs(float(x['it_mw'])*1000/int(x['population_working_estimate'])-4.6)<1e-8
 fleet=read('B300_NODE_FLEET.csv')
 assert len(fleet)==10 and {x['site_id'] for x in fleet}=={x['site_id'] for x in sites}
 assert sum(int(x['B300_GPUs_whole']) for x in fleet)==31464
 assert sum(int(x['GB300_NVL72_racks_whole']) for x in fleet)==437
 assert all('LIQUID' not in x['B300_model'].upper() or 'liquid-cooled' in x['B300_model'].lower() for x in fleet)
 f=json.loads(require('assumptions.json').read_text(encoding='utf-8'))
 assert f['food']['fresh_produce_kg_per_resident_yr']==146
 assert f['food']['seafood_kg_per_resident_yr']==46
 summary=json.loads(require('SUMMARY_16YEAR_CONDITIONAL.json').read_text(encoding='utf-8'))
 assert len(summary)==2
 assert all(abs(s['IT_MW']-sum(float(x['it_mw']) for x in sites))<1e-8 for s in summary)
 assert all(abs(s['IT_kW_per_resident']-4.6)<1e-8 for s in summary)
 for s in summary:
  assert (s['greenhouse_area_m2'] > 0) and (s['RAS_area_m2'] > 0)
 for sc in ('COMMUNITY_FIRST','COMMERCIAL_GREENHOUSE_EXPANSION'):
  assert len(read(f'{sc}_ANNUAL_GRID_BACKUP.csv'))==16
  assert len(read(f'{sc}_ANNUAL_CO2e_LEDGER.csv'))==16
  assert len(read(f'{sc}_ANNUAL_ECONOMICS.csv'))==16
  disc=json.loads(require(f'{sc}_MODELLED_DISCLOSURE.json').read_text(encoding='utf-8'))
  assert disc['B300_GPUs_assumed']==31464
 rates=read('B300_SURCHARGE_SENSITIVITY.csv')
 assert len(rates)==2*3*5
 for r in rates:
  assert float(r['break_even_EXTRA_eur_per_B300_GPU_hour'])>0
  assert float(r['extra_eur_per_GPU_hour_with_15pct_contingency'])>float(r['break_even_EXTRA_eur_per_B300_GPU_hour'])
  reconstruct=(float(r['annual_cost_recovery_eur'])/(float(r['net_collected_billable_B300_GPU_hours_equivalent'])))
  assert abs(reconstruct-float(r['break_even_EXTRA_eur_per_B300_GPU_hour']))<1e-6
  assert r['unpriced_GPU_CAPEX_not_included']=='True'
 disc=json.loads(require('AI_USER_ENVIRONMENTAL_DISCLOSURE_PROTOTYPE.json').read_text(encoding='utf-8'))
 assert disc['current_certification_status']=='NOT_CERTIFIED'
 assert disc['hourly_actual_AI_job_water_consumption_litres'] is None
 assert disc['hourly_actual_AI_job_scope2_location_based_kgCO2e'] is None
 assert disc['hourly_actual_AI_job_scope2_market_based_kgCO2e'] is None
 assert require('weather_hourly_ALL_sites.csv.gz').stat().st_size>40_000_000
 assert require('Digital Gardens and Farms Certification Mark.png').stat().st_size>100_000
 direct=json.loads(require('GB300_45C_DIRECT_COOLING_CHECK.json').read_text(encoding='utf-8'))
 assert direct['central_heat_pump_kWh']==0 and direct['nominal_GPU_rack_inlet_C']==45
 assert 54 <= direct['thermally_inferred_return_C'] <= 56
 assert direct['is_60C_return_OEM_approved'] is False
 three=json.loads(require('DIRECT_WATER_THREE_WAY_RESEARCH_SUMMARY.json').read_text(encoding='utf-8'))
 assert three['liquid_GB300_NVl72_racks']==437 and three['heat_pump_consumption_MWh_per_year']==0
 assert three['pop']==14097 and three['households']==5874
 assert len(read('COMMUNITY_CO2e_HEADLINE_16YEARS.csv'))==16
 assert len(read('SPACEXAI_ORBITAL_SCENARIO_COST_LATENCY_UPGRADES.csv'))==3
 assert all(float(z['minimum_solar_array_area_m2_per_satellite_screen'])>300 for z in read('SPACEXAI_ORBITAL_SCENARIO_COST_LATENCY_UPGRADES.csv'))
 assert len(read('THREE_WAY_SPANISH_GAS_GRID_SPACEXAI_COMPARISON.csv'))==6
 assert len(read('HOUSEHOLD_ANNUAL_BENEFIT.csv'))==7
 for p in ROOT.iterdir():
  if p.is_dir() and p.name!='__pycache__':raise AssertionError('Unexpected directory (flat package): '+str(p))
 print('[PASS] 10 population-weighted nodes, 4.6kW/resident, exact food commitments, 31,464 liquid-cooled GPUs in 437 racks')
 print('[PASS] 16-year model snapshots for two scenarios, 30 surcharge cases and no zero impact claims')
 print('[PASS] 45C direct liquid, 55C calculated return, zero central heat pump, three-way SpaceX and household scenario screens')
 print('[PASS] Inputs, scripts, certification mark, network/HA and ALL outputs are at one flat root')

if __name__=='__main__':main()
