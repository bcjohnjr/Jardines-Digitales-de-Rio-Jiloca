#!/usr/bin/env python3
"""V8: conservative hourly farm heat-cascade and orbital compute screening.
Runs from a flat repository root; no credentials; numpy/pandas + Python standard library.
All orbital assumptions are illustrative, NOT verified Starmind design parameters.
"""
from __future__ import annotations
import csv, json, math, sys
from pathlib import Path
import numpy as np
import pandas as pd
from jiloca_circular_model import (input_sites, weather_arrays, thermal_and_load, renewable_profiles,
                                   annual_feedstocks, network_dispatch, P)
ROOT=Path(__file__).resolve().parent
CFG=json.loads((ROOT/'orbital_cascade_assumptions.json').read_text(encoding='utf-8'))
TRI=json.loads((ROOT/'triple_comparison_assumptions.json').read_text(encoding='utf-8'))
SIGMA=5.670374419e-8

def out(name, records):
    p=ROOT/name
    pd.DataFrame(records).to_csv(p,index=False,float_format='%.8f')
    print('[OUTPUT]',p.name,len(records),flush=True)

def annuity(rate,n):return rate/(1-(1+rate)**(-n))

def heat_cascade():
    c=CFG['heat_cascade'];h=P['heat'];f=P['food'];r=P['renewables']
    sites=input_sites();dates,weather=weather_arrays(sites)
    base_load,thermal,cooling=thermal_and_load(sites,dates,weather,commercial=False)
    year=dates.year.to_numpy(dtype=int)
    n=len(year); hours=n/16
    site_rows=[]; annual_demand=np.zeros(n);annual_gh_e=np.zeros(n)
    gh_gross_total=sea_gross_total=water_gh_total=water_sea_total=0.
    delivered_total=needed_total=0.;nominal_waste=0.
    saved_per_site=[]
    site_cap_profiles=[]
    for row,w in zip(sites.itertuples(),weather):
        tair,ghi,*_=w
        surplus=cooling[row.site_id]['recoverable_surplus_MW']
        # One unit of new greenhouse/aquaculture floor area imposes these loads at each hour.
        gh_one=np.maximum(0,(c['greenhouse_U_W_m2_K']*np.maximum(0,c['greenhouse_target_C']-tair)
                            -c['greenhouse_radiation_gain_fraction']*ghi))/1e6
        ras_one=(c['RAS_base_W_m2']+c['RAS_additional_W_m2_K']*np.maximum(0,c['RAS_temperature_setpoint_C']-tair))/1e6
        area_ratio=c['greenhouse_to_RAS_area_ratio_candidate'];target=c['heat_reliability_target_energy_fraction']
        # Solve physically: only residual recoverable IT heat AFTER all promised uses can feed expansion.
        # Max additional greenhouse area bounded relative to existing area; allocate RAS by explicit ratio.
        limit=row.greenhouse_free_programme_m2*c['additional_area_limit_per_site_as_fraction_existing_community_gh']
        def evaluate(area):
            gh_req=area*gh_one; ras_req=(area/area_ratio)*ras_one
            gh_serv=np.minimum(surplus,gh_req)
            ras_serv=np.minimum(np.maximum(0,surplus-gh_serv),ras_req)
            req=gh_req+ras_req;served=gh_serv+ras_serv
            thermal_ratio=float(served.sum()/max(1e-10,req.sum()))
            cold=req>1e-8
            good=float(np.count_nonzero(served[cold]>=req[cold]-1e-8)/max(1,np.count_nonzero(cold)))
            return thermal_ratio,good,float(served.sum()),float(req.sum()),float(gh_serv.sum()),float(ras_serv.sum()),gh_req,ras_req
        lo,hi=0.,limit
        for _ in range(42):
            mid=(lo+hi)/2
            ratio,good,*_=evaluate(mid)
            if ratio>=target and good>=c['heat_reliability_target_cold_hours_fraction']:lo=mid
            else:hi=mid
        area=lo;reas=area/area_ratio
        site_cap_profiles.append((row.site_id,area,gh_one,ras_one,surplus))
        ratio,good,served,req,sh,sr,gh_req,ras_req=evaluate(area)
        # Ensure none of this is interpreted as certified output: nonzero unmet heat remains possible.
        annual_demand+=gh_req+ras_req
        gross_gh=area*f['greenhouse_yield_kg_per_m2_yr'];gross_sea=reas*f['RAS_yield_kg_per_m2_yr']
        gh_gross_total+=gross_gh;sea_gross_total+=gross_sea
        water_gh= gross_gh*f['greenhouse_irrigation_m3_per_kg_gross']
        water_sea=reas*f['RAS_makeup_m3_per_m2_yr']
        water_gh_total+=water_gh;water_sea_total+=water_sea
        delivered_total+=served;needed_total+=req;nominal_waste+=surplus.sum()
        base_aux_MWh_year=(area*r['commercial_greenhouse_LED_kWh_per_m2_yr']/1000+gross_sea*r['RAS_kWh_per_kg_gross_output']/1000)
        annual_gh_e+=base_aux_MWh_year / hours
        site_rows.append({'site_id':row.site_id,'population':int(row.population_working_estimate),
              'base_community_gh_m2':row.greenhouse_free_programme_m2,'base_RAS_m2':row.RAS_area_m2,
              'added_greenhouse_m2':area,'added_RAS_m2':reas,
              'gross_extra_produce_t_yr':gross_gh/1000,'gross_extra_seafood_t_yr':gross_sea/1000,
              'saleable_extra_produce_t_yr':gross_gh*(1-f['crop_and_processing_loss_fraction'])/1000,
              'saleable_extra_seafood_t_yr':gross_sea*(1-f['seafood_processing_loss_fraction'])/1000,
              'additional_irrigation_m3_yr':water_gh,'additional_RAS_makeup_m3_yr':water_sea,
              'residual_recoverable_heat_before_extra_MWh_yr':surplus.sum()/16,
              'incremental_heat_needed_MWh_yr':req/16,'incremental_heat_delivered_MWh_yr':served/16,
              'incremental_heat_missing_MWh_yr':(req-served)/16,
              'incremental_thermal_service_fraction':ratio,'fully_supplied_hours_fraction_where_demand':good,
              'incremental_annual_electricity_MWh_yr':base_aux_MWh_year,
              'water_permits_and_biological_yields_status':'UNVERIFIED; limits and market demand not established'})
    out('HEAT_CASCADE_TEN_NODE_EXPANSION.csv',site_rows)
    # Ambitious alternatives: how much emergency heat and water would be required?
    # Additional area is NOT guaranteed to grow the stated crop or fish output.
    expanded=[]
    for multiplier in [1,2,4,8]:
        totarea=totras=heatreq=heatmet=peakgap=0.
        for name,basearea,gh_one,ras_one,surplus in site_cap_profiles:
            area=basearea*multiplier;ras=area/c['greenhouse_to_RAS_area_ratio_candidate']
            req_g=area*gh_one;req_r=ras*ras_one
            served_g=np.minimum(surplus,req_g);served_r=np.minimum(np.maximum(0,surplus-served_g),req_r)
            totarea+=area;totras+=ras;heatreq+=(req_g+req_r).sum()/16;heatmet+=(served_g+served_r).sum()/16
            peakgap+=float(np.max(np.maximum(0,req_g+req_r-served_g-served_r)))
        expanded.append({'expansion_multiple_base_conservative':multiplier,
          'additional_gh_m2':totarea,'additional_RAS_m2':totras,
          'additional_heat_demand_MWh_yr':heatreq,'recoverable_heat_delivered_MWh_yr':heatmet,
          'missing_firm_thermal_backup_MWh_yr':heatreq-heatmet,
          'thermal_fraction_met':heatmet/max(1e-10,heatreq),
          'sum_of_site_peak_required_backup_MW_screen':peakgap,
          'additional_water_input_m3_yr_screen':totarea*f['greenhouse_yield_kg_per_m2_yr']*f['greenhouse_irrigation_m3_per_kg_gross']+totras*f['RAS_makeup_m3_per_m2_yr'],
          'status':'Only 1x is fitted to thermal reliability target; 2x/4x/8x outputs require otherwise unprovided backup heat and water. Production not guaranteed'})
    out('HEAT_CASCADE_HIGH_UTILISATION_SENSITIVITY.csv',expanded)
    # Compare redispatched electrical loads on a LIKE-FOR-LIKE basis, using the same baseline load in both.
    # The original cooling fan power is not re-simulated; comparison is therefore only incremental farm load.
    solar,wind=renewable_profiles(sites,weather); feed=annual_feedstocks(sites)
    before=network_dispatch(dates,base_load,solar,wind,feed)
    after=network_dispatch(dates,base_load+annual_gh_e,solar,wind,feed)
    annual=[];emissions=0.; revsum=0.
    sale_fraction=c['fraction_production_saleable']
    annual_sale_gh=gh_gross_total*(1-f['crop_and_processing_loss_fraction'])*sale_fraction
    annual_sale_sea=sea_gross_total*(1-f['seafood_processing_loss_fraction'])*sale_fraction
    initial_capex=sum(s['added_greenhouse_m2']*c['incremental_gh_CAPEX_eur_m2']+s['added_RAS_m2']*c['incremental_RAS_CAPEX_eur_m2'] for s in site_rows)
    annual_finance=initial_capex*annuity(c['annualized_capital_discount_rate'],c['assets_years'])
    annual_farm_opex=sum(s['added_greenhouse_m2']*c['incremental_gh_opex_eur_m2_yr']+s['gross_extra_seafood_t_yr']*1000*c['incremental_RAS_opex_eur_kg_gross'] for s in site_rows)
    for b,a in zip(before.to_dict('records'),after.to_dict('records')):
        assert b['year']==a['year']
        e_import=a['grid_import']-b['grid_import']; export_lost=b['grid_export']-a['grid_export']
        backup_extra=a['backup_MWh_after_annual_fuel_limits']-b['backup_MWh_after_annual_fuel_limits']
        unserved_extra=a['unserved_MWh']-b['unserved_MWh']
        e_annual=annual_gh_e[year==b['year']].sum()
        # Comparability includes increased dispatch; lost exports not credited as avoided emissions.
        marginal_co2=max(0,e_import)*r['grid_average_tCO2e_per_MWh_scenario']
        annual.append({'year':b['year'],'added_farm_electricity_MWh':e_annual,
          'increase_grid_import_MWh':e_import,'reduction_grid_export_MWh':export_lost,
          'change_backup_output_MWh':backup_extra,'change_unserved_electricity_MWh':unserved_extra,
          'incremental_grid_emissions_tCO2e_grid_factor_screen':marginal_co2,
          'rejected_heat_avoided_MWh':delivered_total/16,
          'comment':'Baseline and expanded redispatch use same pre-cooling auxiliary load; fan savings are excluded'})
    out('HEAT_CASCADE_YEARLY_GRID_DELTA.csv',annual)
    for premium in c['farm_premium_sensitivity']:
        sale=(annual_sale_gh*c['extra_gh_output_market_eur_kg']+annual_sale_sea*c['extra_RAS_output_market_eur_kg'])*(1+premium)
        profit=sale-annual_finance-annual_farm_opex-np.mean([x['increase_grid_import_MWh']*r['grid_eur_per_MWh']+x['reduction_grid_export_MWh']*r['grid_export_eur_per_MWh'] for x in annual])
        saved_per_site.append({'premium_fraction':premium,'saleable_vegetables_t_yr':annual_sale_gh/1000,
            'saleable_seafood_t_yr':annual_sale_sea/1000,'total_extra_sales_eur_yr':sale,
            'incremental_farm_CAPEX_eur':initial_capex,'annuitized_CAPEX_eur_yr':annual_finance,
            'incremental_farm_OPEX_eur_yr':annual_farm_opex,
            'net_incremental_farm_margin_before_tax_eur_yr_screen':profit})
    out('HEAT_CASCADE_FARM_REVENUE_PREMIUMS.csv',saved_per_site)
    summary={'programme':'Jiloca direct warm-liquid heat cascade after pre-existing household, dryer, greenhouse, RAS and digester obligations',
       'additional_gh_m2':sum(x['added_greenhouse_m2'] for x in site_rows),
       'additional_RAS_m2':sum(x['added_RAS_m2'] for x in site_rows),
       'additional_gh_gross_t_yr':gh_gross_total/1000,'additional_RAS_gross_t_yr':sea_gross_total/1000,
       'additional_freshwater_input_m3_yr':water_gh_total+water_sea_total,
       'initial_recoverable_waste_heat_MWh_per_yr':nominal_waste/16,
       'incremental_useful_heat_MWh_per_yr':delivered_total/16,
       'incremental_demand_heat_MWh_per_yr':needed_total/16,
       'incremental_heat_unserved_MWh_per_yr':(needed_total-delivered_total)/16,
       'incremental_heat_satisfied_fraction':delivered_total/max(1e-10,needed_total),
       'incremental_gh_and_RAS_electricity_MWh_yr':float(annual_gh_e.sum()/16),
       'incremental_grid_import_MWh_yr':float(np.mean([x['increase_grid_import_MWh'] for x in annual])),
       'incremental_grid_export_reduction_MWh_yr':float(np.mean([x['reduction_grid_export_MWh'] for x in annual])),
       'added_capex_eur':initial_capex,'annualized_capex_eur':annual_finance,
       'caveats':['Additional farm heating is DIRECT at assumed temperature grades; no data-centre heat pump',
          'This assumes same hourly source availability as previous heat-ledger, and no new system heat bottlenecks',
          'Extra farm electric load redispatched, but reduced cooling fan power not credited',
          'No water rights, farm-market proof, salmonids/seafood species-temperature feasibility or vendor heat network design',
          'Existing downstream thermal grade 55C-to-52C, then 40/30/22C is conceptual, not multi-stage exergetic equipment design']}
    (ROOT/'HEAT_CASCADE_SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n')
    print('[CASCADE]',round(summary['additional_gh_m2']/1e4,2),'ha extra GH',round(summary['additional_RAS_m2']/1e4,2),'ha extra RAS', 'heat used',round(delivered_total/16/1000,1),'GWh/y',flush=True)
    return summary

def orbital_tech():
    orbital=CFG['orbital'];tri=TRI['satellites']
    summary=json.loads((ROOT/'DIRECT_WATER_THREE_WAY_RESEARCH_SUMMARY.json').read_text())
    matched_it_kw=summary['IT_MW']*1000
    rows=[]; risks=[]; training=[]
    solar_flux=orbital['solar_constant_W_m2'];c=orbital['speed_of_light_km_s']
    for name,p in tri['scenarios'].items():
        module_total_kw=float(tri['reported_nominal_compute_power_kW_per_module'])
        compute_kw=module_total_kw*p['fraction_power_usable_for_B300_equivalent_compute']
        modules=math.ceil(matched_it_kw/compute_kw)
        total_mass_t=modules*p['satellite_mass_kg']/1000
        solar_m2=(module_total_kw*1000/(solar_flux*p['solar_panel_efficiency']*p['solar_system_electric_efficiency']*p['sunlit_duty_fraction']))
        eclipse_storage_kWh=module_total_kw*1.5*(1-p['sunlit_duty_fraction'])  # 1.5-h orbit duration screen
        hot_kw=module_total_kw*p['heat_fraction_of_electrical_power']
        T=p['radiator_K'];Tspace=orbital['starlight_space_temperature_K']
        Tearth=orbital['earth_equivalent_radiant_temperature_K'];view=orbital['earth_radiator_view_factor']
        q_m2=(p['radiator_effectiveness_fraction']*p['radiator_emissivity']*SIGMA*
                max(0,T**4-(view*Tearth**4+(1-view)*Tspace**4)))
        radiator_m2=hot_kw*1000/q_m2
        payload_limit=orbital['launch_delivery_mass_t_per_launch']
        replacement_count=math.ceil(modules/orbital['satellite_compute_life_years'])
        delivered_mass_for_cycle=total_mass_t/(1-orbital['launch_failure_rate_screen'])
        launches_cycle=math.ceil(delivered_mass_for_cycle/payload_limit)
        launches_per_year=launches_cycle/orbital['satellite_compute_life_years']
        launch_co2_y=launches_per_year*orbital['rocket_fuel_CO2_t_per_launch_screen']
        embodied_screen=[total_mass_t*1000*x/orbital['satellite_compute_life_years']/1000 for x in orbital['launch_LCA_kgCO2e_per_kg_spacecraft_manufactured_screen']]
        b_cost=next((x for x in summary['satellite_scenarios'] if x['configuration']==name),None)
        for hazard in orbital['per_satellite_year_collision_hazard_screen']:
            for failed in orbital['per_reentry_control_failure_probability_screen']:
                risks.append({'orbital_scenario':name,'hypothetical_satellite_count':modules,
                  'annual_hard_collision_hazard_per_satellite_ASSUMED':hazard,
                  'expected_satellite_collision_involvements_per_year':modules*hazard,
                  'collision_probability_at_least_one_involvement_yr':1-math.exp(-modules*hazard),
                  'reentries_per_year_replacement_screen':modules/orbital['satellite_compute_life_years'],
                  'failed_controlled_reentries_expected_per_yr_SCREEN':modules/orbital['satellite_compute_life_years']*failed,
                  'uncontrolled_reentry_fraction_assumed':failed,
                  'ground_casualty_probability':'UNKNOWN: no vehicle fragmentation / orbital geometry / aerothermal survival / impact population data',
                  'collision_cascade_analysed':False})
        for links in orbital['crosslink_Gbps_per_terminal']:
            for payload_gb in orbital['synchronous_allreduce_per_module_GB_per_step']:
                for hops in orbital['orbital_optical_hops_assumed']:
                    effective=links*orbital['optical_link_net_goodput_fraction']
                    # optimistic ring allreduce link bound, assumes dedicated, uniformly schedulable links.
                    collective_Gb=payload_gb*8*2*(modules-1)/modules
                    comm_seconds=collective_Gb/effective + hops*(orbital['inter_satellite_link_path_length_km']/c*1e3+orbital['routing_switching_ms_per_hop'])/1000
                    efficiency=orbital['training_step_compute_seconds_assumed']/(orbital['training_step_compute_seconds_assumed']+comm_seconds)
                    training.append({'case':name,'satellites':modules,'laser_Gbps_each':links,
                      'hops':hops,'collective_payload_GB_per_module_per_step':payload_gb,
                      'assumed_compute_seconds_per_training_step':orbital['training_step_compute_seconds_assumed'],
                      'communication_lower_bound_seconds_per_step':round(comm_seconds,4),
                      'best_case_compute_fraction_step':round(efficiency,6),
                      'interpretation':'Optimistic ring lower bound: excludes ISL topology congestion, loss, gateway dependence, actual GPU FLOPs, collective re-sharding, faults; NOT a demonstrated frontier-training fabric'})
        rows.append({'scenario':name,'matched_IT_MW':summary['IT_MW'],
            'hypothetical_compute_power_kW_per_satellite':compute_kw,'satellites_required':modules,
            'module_total_electrical_kW':module_total_kw,
            'solar_array_area_m2_per_satellite':solar_m2,'solar_array_area_network_m2':solar_m2*modules,
            'nominal_eclipse_battery_kWh_per_module_screen':eclipse_storage_kWh,
            'radiator_area_m2_per_satellite':radiator_m2,'radiator_area_network_m2':radiator_m2*modules,
            'radiator_surface_temperature_C_screen':T-273.15,'annual_replacements_required_count_scheduled_screen':replacement_count,
            'nominal_4_year_replacement_launches_screen':launches_cycle,
            'annualized_launches_for_full_replacement_screen':launches_per_year,
            'rocket_CO2_t_per_year_screen':launch_co2_y,
            'orbital_material_embodied_tCO2e_per_year_low':embodied_screen[0],
            'orbital_material_embodied_tCO2e_per_year_central':embodied_screen[1],
            'orbital_material_embodied_tCO2e_per_year_high':embodied_screen[2],
            'combined_material_plus_rocket_tCO2e_per_year_central_SCREEN':launch_co2_y+embodied_screen[1],
            'orbital_non_CO2_radiative_forcing':'OMITTED_NOT_ZERO',
            'total_launch_mass_tonnes_per_4year_refresh':total_mass_t,
            'assumed_RTT_ground_ms_unverified':p['earth_service_RTT_ms'],
            'hard_floor_one_way_up_down_space_ms':2*tri['orbit_altitude_km']/c*1000,
            'annualized_hypothetical_all_in_eur':b_cost['annualized_all_in_ORBITAL_computing_cost_eur_excl_gpu_equivalence_validation'] if b_cost else '',
            'source_status':'FCC conditional authorization; system design/mass/price/throughput unverified'})
    out('ORBITAL_THERMAL_SOLAR_LAUNCH_CARBON.csv',rows)
    out('ORBITAL_LASER_TRAINING_SENSITIVITY.csv',training)
    out('ORBITAL_COLLISION_REENTRY_SENSITIVITY.csv',risks)
    # Extrapolation deliberately limited: saturating density and fleet geometries not represented.
    milestone=[{'orbital_modules':n,
         'scheduled_annual_end_of_life_reentries_if_4yr_life':n/orbital['satellite_compute_life_years'],
         'annual_replacement_launches_at_10t_per_sat_and_125t_rocket':
           math.ceil(n*10/1000/orbital['launch_delivery_mass_t_per_launch']/orbital['satellite_compute_life_years']),
         'launch_CO2_t_yr_if_replaced_all_4yr_screen':
           math.ceil(n*10/1000/orbital['launch_delivery_mass_t_per_launch']/orbital['satellite_compute_life_years'])*orbital['rocket_fuel_CO2_t_per_launch_screen'],
         'note':'Illustrative fixed mass/rocket/period; not forecast; collision rates cannot be scaled linearly with fleet density'} for n in [500,1000,10000,100000,1000000]]
    out('ORBITAL_CONSTELLATION_SCALE_SCREEN.csv',milestone)
    assert all(x['radiator_area_m2_per_satellite']>0 and x['solar_array_area_m2_per_satellite']>0 for x in rows)
    print('[ORBITAL]',len(rows),'unverified mass/power cost scenarios',len(training),'laser-training screens')
    return rows

def main():
    s=heat_cascade();v=orbital_tech()
    (ROOT/'V8_INTEGRATED_SUMMARY.json').write_text(json.dumps({'heat_cascade':s,'orbital':v},indent=2)+'\n')
if __name__=='__main__':main()
