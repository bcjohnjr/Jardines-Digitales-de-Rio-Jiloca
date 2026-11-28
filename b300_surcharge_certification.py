#!/usr/bin/env python3
"""Flat-root B300 GPU-hour funding / transparency calculations for ten-site Jiloca.

Uses annual cost and CO2e outputs from jiloca_circular_model.py. Standard-library only.
This is a prospective, conditional research calculation, NOT commercial pricing,
carbon certification, audited water accounting or a declaration of zero emissions.
"""
from __future__ import annotations
import csv
import json
import math
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent


def load_json(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8'))


def load_csv(name):
    with (ROOT / name).open(newline='',encoding='utf-8-sig') as file:
        return list(csv.DictReader(file))


def save_csv(name, fields, records):
    with (ROOT / name).open('w',newline='',encoding='utf-8') as file:
        writer=csv.DictWriter(file,fieldnames=fields)
        writer.writeheader()
        for row in records:writer.writerow(row)


def annuity(rate,years):
    if rate == 0: return 1/years
    return rate*(1+rate)**years/((1+rate)**years-1)


def assert_nonnegative_finite(number, label):
    if not math.isfinite(number) or number < 0: raise ValueError(f'Bad {label}: {number}')


def run():
    A=load_json('assumptions.json')
    F=load_json('gpu_finance_assumptions.json')
    summaries={x['scenario']:x for x in load_json('SUMMARY_16YEAR_CONDITIONAL.json')}
    sites=load_csv('sites.csv')
    rows=[r for r in sites if r['role']=='jiloca_site']
    if len(rows)!=10: raise AssertionError('Expected exactly ten community nodes')
    reserve=float(F['site_it_non_server_reserve_fraction'])
    server=float(F['server_nameplate_it_kw'])
    gpus=int(F['gpus_per_server'])
    assert 0<reserve<1 and 0<server and gpus==72
    fleet=[]
    total_it=0.0
    for s in rows:
        n=int(s['population_working_estimate'])
        it=float(s['it_mw'])
        assert abs(it*1000/n-4.6)<1e-8, f'{s["site_id"]}: does not satisfy 4.6 kW/person'
        kW=it*1000
        servers=math.floor((kW*(1-reserve)+1e-9)/server)
        assigned=servers*server
        assert assigned<=kW*(1-reserve)+1e-8
        total_it+=it
        fleet.append({
          'site_id':s['site_id'],'population_working_estimate_UNVERIFIED':n,
          'site_IT_MW_exact_4p6kW_person':round(it,6),
          'site_server_IT_budget_kW':round(kW*(1-reserve),3),
          'GB300_NVL72_racks_whole':servers,'B300_GPUs_whole':servers*gpus,
          'GB300_rack_IT_nameplate_kW':round(assigned,2),
          'other_IT_reserved_kW':round(kW*reserve,2),
          'unassigned_server_budget_kW':round(kW*(1-reserve)-assigned,3),
          'B300_model':'Liquid-cooled GB300 NVL72, 72 B300 GPUs per 132kW rack, 10pct IT reserve; OEM supply 40C target'})
    save_csv('B300_NODE_FLEET.csv',list(fleet[0].keys()),fleet)
    assert abs(total_it-sum(int(s['population_working_estimate']) for s in rows)*4.6/1000)<1e-7
    total_gpus=sum(x['B300_GPUs_whole'] for x in fleet)
    assert total_gpus>0
    avail=float(F['availability_fraction']); comm=float(F['collection_royalty_fraction'])
    hrs=float(F['mean_year_hours_from_2010_2025_weather'])
    contingency=float(F['capital_contingency_fraction_for_surcharge'])
    assert 0<avail<=1 and 0<=comm<1 and 0<=contingency<1 and hrs==8766
    finance=A['finance']; v=A['vehicles']; feed=load_json('BIOMASS_FUELS_NUTRIENT_BALANCES.json'); bc=A['backup_fuels']; h=A['heat']; d=A['dryer_fertilizer']; r=A['renewables']
    crf=annuity(float(finance['discount_rate']),int(finance['project_years']))
    crf_vehicles=annuity(float(finance['discount_rate']),int(v['vehicles_life_years']))
    cases=[]
    sweeps=[]
    for name in ['COMMUNITY_FIRST','COMMERCIAL_GREENHOUSE_EXPANSION']:
        caps=load_json(f'{name}_CAPEX_COMPONENTS.json')['CAPEX']
        ec=load_csv(f'{name}_ANNUAL_ECONOMICS.csv')
        cb=load_csv(f'{name}_ANNUAL_CO2e_LEDGER.csv')
        en=load_csv(f'{name}_ANNUAL_GRID_BACKUP.csv')
        assert len(ec)==16 and len(cb)==16 and len(en)==16
        assert [int(x['year']) for x in ec]==list(range(2010,2026))
        full=mean(float(x['net_annual_cost_eur_conditional']) for x in ec)
        direct_cap=sum(float(caps[k]) * (crf_vehicles if k=='vehicles' else crf) for k in F['community_capex_categories'])
        direct_fixed=(float(caps['farm_greenhouse'])+float(caps['farm_RAS']))*finance['agriculture_fixed_OM_fraction']+v['chargers_annual_OM_eur']+finance['other_programme_admin_eur_per_year']+A['feed_and_biogas']['LDAR_eur_per_year']
        uco=feed['UCO_collected_L_yr']*(bc['UCO_buyback_eur_per_L']+bc['UCO_transport_eur_per_L'])+feed['UCO_local_biodiesel_L_yr']*bc['UCO_to_fuel_processing_eur_per_L']+feed['external_certified_biodiesel_L_yr']*bc['external_biodiesel_eur_per_L']
        manure=feed['manure_collected_t_yr']*A['feed_and_biogas']['manure_collection_eur_per_t']+feed['plant_waste_collected_t_yr']*A['feed_and_biogas']['plant_waste_collection_eur_per_t']+(feed['manure_collected_t_yr']+feed['plant_waste_collected_t_yr'])*A['feed_and_biogas']['digester_annual_eur_per_t_wet']
        seaweed=feed['seaweed_required_dry_kg_yr']*A['feed_and_biogas']['seaweed_cost_eur_per_kg']
        farmer=feed['farmer_renewable_fuel_L_yr']*bc['farmer_fuel_subsidy_eur_per_L']
        sales=mean(sum(float(x[k]) for k in ['paid_farm_drying_services_revenue_eur','paid_surplus_produce_revenue_eur','fertilizer_sales_revenue_eur']) for x in ec)
        direct=direct_cap+direct_fixed+uco+manure+seaweed+farmer-sales
        shared_cap_crf=sum(float(caps[k])*crf for k in F['shared_energy_capex_categories'])
        shared_fixed=float(caps['wind'])*finance['wind_fixed_OM_fraction']+float(caps['solar'])*finance['solar_fixed_OM_fraction']+float(caps['battery'])*finance['battery_fixed_OM_fraction']
        grid_import=mean(float(x['grid_import_cost_eur']) for x in en)
        generation_maintenance=mean(float(x['backup_MWh_after_annual_fuel_limits'])*bc['generator_maintenance_eur_per_MWh_e'] for x in en)
        community_plus_shared=direct+float(F['shared_energy_capex_allocation_fraction'])*shared_cap_crf+float(F['shared_energy_annual_opex_allocation_fraction'])*(shared_fixed+grid_import+generation_maintenance)
        balances={'community_programme_direct':direct, 'community_plus_25pct_shared_energy':community_plus_shared, 'all_known_network_cost':full}
        if not (0<direct<community_plus_shared<full):raise AssertionError((name,balances))
        for k,budget in balances.items():
            assert_nonnegative_finite(budget,k)
            cases.append({'scenario':name,'funding_boundary':k,'annual_eur':round(budget,2),'annual_eur_with_15pct_contingency':round(budget*(1+contingency),2),'contingency_fraction':contingency,'source':'V4 conditional cost snapshot / separated capital and OPEX classes; excludes GPU CAPEX and several farm costs'})
            for util in F['billable_gpu_utilizations']:
                util=float(util)
                assert 0<util<=1
                billable=total_gpus*hrs*avail*util
                retained=billable*(1-comm)
                base=budget/retained
                add=base*(1+contingency)
                sweeps.append({'scenario':name,'funding_boundary':k,'B300_GPU_count':total_gpus,
                  'system_availability_fraction_assumed':avail,'billable_utilization_assumed':util,
                  'retention_after_royalty_fraction':1-comm,'billable_B300_GPU_hours_per_year':round(billable,2),
                  'net_collected_billable_B300_GPU_hours_equivalent':round(retained,2),
                  'annual_cost_recovery_eur':round(budget,2),'break_even_EXTRA_eur_per_B300_GPU_hour':round(base,6),
                  'extra_eur_per_GPU_hour_with_15pct_contingency':round(add,6),
                  'not_supplier_quotes':'True','unpriced_GPU_CAPEX_not_included':'True'})
        co2_avoided=mean(float(x['TOTAL_net_avoided_tCO2e_conditional']) for x in cb)
        grid_t=mean(float(x['DG_grid_tCO2e']) for x in cb)
        carbon_terms=['DG_grid_tCO2e','DG_wind_lifecycle_tCO2e','DG_PV_lifecycle_tCO2e','DG_battery_embodied_tCO2e_annualized','DG_biodiesel_lifecycle_tCO2e','DG_biogas_lifecycle_tCO2e_excluding_leak','DG_digester_methane_leakage_tCO2e','DG_EV_and_PHEV_incremental_manufacture_tCO2e','DG_seaweed_processing_emissions_tCO2e','DG_unused_biogas_flare_CH4_slip_tCO2e']
        conditional_gross=mean(sum(float(x[c]) for c in carbon_terms) for x in cb)
        water_m3=(float(summaries[name]['RAS_makeup_m3_per_year'])+float(summaries[name]['greenhouse_irrigation_m3_per_year'])+float(feed['seaweed_saline_makeup_m3_yr']))
        if name=='COMMUNITY_FIRST':water_community=water_m3;carbon_community=conditional_gross;grid_community=grid_t;avoided_community=co2_avoided
        rec={'scenario':name,'B300_GPUs_assumed':total_gpus,'annual_conditional_net_avoided_tCO2e_against_multi_sector_baseline':co2_avoided,
         'annual_conditionally_modelled_project_footprint_tCO2e_partial_lifecycle_and_operating':conditional_gross,
         'annual_conditionally_modelled_location_based_grid_tCO2e':grid_t,'gross_food_water_makeup_and_irrigation_m3_year_unverified':water_m3,
         'unverified_key_points':['No site meters or water-quality observations','No contracted renewable attributes or residual mix','No job-level utilization or hardware power trace','Greenhouse/RAS and seaweed water not verified','All numbers prospective and conditional']}
        (ROOT/f'{name}_MODELLED_DISCLOSURE.json').write_text(json.dumps(rec,indent=2),encoding='utf-8')
    fields=list(sweeps[0])
    save_csv('B300_SURCHARGE_SENSITIVITY.csv',fields,sweeps)
    finance_rows=[]
    for r0 in cases:
        finance_rows.append(r0)
    save_csv('B300_FUNDING_BOUNDARIES.csv',list(finance_rows[0].keys()),finance_rows)
    util=float(F['default_billable_gpu_utilization']); billable=total_gpus*hrs*avail*util
    m_litres=water_community*1000/billable
    # These are numeric estimates, *not* an accredited environmental certificate.
    draft={'designation':'PROPOSED certification concept; NOT certified or approved',
      'mark_file':'Digital Gardens and Farms Certification Mark.png',
      'mark_display_rule':'Only with prominent PROPOSED / NOT CERTIFIED overlay until objective independent audit is complete',
      'site_count':10,'population_working_estimate_NOT_OFFICIAL':int(sum(int(s['population_working_estimate']) for s in rows)),
      'it_MW':round(total_it,6),'IT_kW_per_resident':4.6,'B300_GPUs_assumed':total_gpus,
      'retail_billable_hours_per_year_at_75pct_utilization_and_99p5pct_availability':billable,
      'modelled_gross_farm_RAS_seaweed_water_makeup_and_irrigation_L_per_billable_GPU_hour_NOT_water_consumption':m_litres,
      'conditional_partial_project_emissions_tCO2e_yr':carbon_community,
      'conditional_grid_only_emissions_tCO2e_yr':grid_community,
      'conditional_multisector_comparator_avoided_tCO2e_yr':avoided_community,
      'hourly_actual_AI_job_water_consumption_litres':None,
      'hourly_actual_AI_job_scope2_location_based_kgCO2e':None,
      'hourly_actual_AI_job_scope2_market_based_kgCO2e':None,
      'hourly_actual_AI_job_energy_kWh':None,
      'hourly_actual_heat_recovery_kWh':None,
      'auditor':None,'certification_issue_date':None,'certification_expiry_date':None,
      'current_certification_status':'NOT_CERTIFIED',
      'public_claims_prohibited_until_audited':['zero carbon','zero water consumption','no heat wasted','fossil fuel free','locally powered 24/7'],
      'accounting_note':'GHG avoided versus counterfactual is NOT absolute-zero operation; operational inventory, heat meter, WUE, annual hourly matching, embodied LCA and water-stress data needed'}
    (ROOT/'AI_USER_ENVIRONMENTAL_DISCLOSURE_PROTOTYPE.json').write_text(json.dumps(draft,indent=2),encoding='utf-8')
    from energy_water_claims import run as run_claims
    from render_certification_label import generate
    run_claims()
    generate()
    print('[GPU] Ten nodes; IT=%.4f MW; %d liquid-cooled B300 GPUs in %d GB300 NVL72 racks'%(total_it,total_gpus,total_gpus//72))
    for funding in ['community_programme_direct','community_plus_25pct_shared_energy','all_known_network_cost']:
        e=next(x for x in sweeps if x['scenario']=='COMMUNITY_FIRST' and x['funding_boundary']==funding and x['billable_utilization_assumed']==util)
        print('[EUR/B300-hour] %-39s %.4f  (%.4f with contingency)'%(funding,e['break_even_EXTRA_eur_per_B300_GPU_hour'],e['extra_eur_per_GPU_hour_with_15pct_contingency']))
    print('[NOTICE] Routine cooling-water consumption is a MODELED zero-design target, NOT metered total WUE. Annual net electricity balance is CASE-SPECIFIC and still includes hourly grid imports; emissions are not zero. The mark is PROPOSED/UNVERIFIED.')

if __name__=='__main__':run()
