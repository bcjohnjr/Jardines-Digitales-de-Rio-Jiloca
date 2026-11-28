#!/usr/bin/env python3
"""Ten-site Jiloca circular community model, proportional population rule and hourly weather.

Python 3.11+; install numpy, pandas. All numerical assumptions in assumptions.json.
Prospective screening only: NOT an approved design, an observed emissions inventory,
or a regulator-certified environmental impact. No internet access required.
"""
from __future__ import annotations
import csv, json, hashlib, math, sys, time
from pathlib import Path
import numpy as np
import pandas as pd
from cooling_hourly_resized import run_cooling

ROOT=Path(__file__).resolve().parent
P=json.loads((ROOT/'assumptions.json').read_text(encoding='utf-8'))
OUT=ROOT  # all model inputs, scripts, and generated outputs reside in the same flat directory

def json_default(x):
    if isinstance(x,np.integer): return int(x)
    if isinstance(x,np.floating): return float(x)
    if isinstance(x,np.ndarray): return x.tolist()
    raise TypeError(str(type(x)))


def fraction_allocations(total:int, weights:np.ndarray) -> np.ndarray:
    a=weights/weights.sum()*total; whole=np.floor(a).astype(int)
    for i in np.argsort(-(a-whole))[:total-int(whole.sum())]:whole[i]+=1
    assert whole.sum()==total
    return whole

def annualize(rate:float,n:int)->float:
    return rate*(1+rate)**n/((1+rate)**n-1)

def sha256(path):
    with open(path,'rb') as f:
        h=hashlib.sha256()
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def input_sites():
    df=pd.read_csv(ROOT/'sites.csv'); df=df[df.role=='jiloca_site'].copy().reset_index(drop=True)
    assert len(df)==10
    assert df.site_id.is_unique
    assert int(df.population_working_estimate.sum())==P['population_total_expected']
    assert np.allclose(df.it_mw,df.population_working_estimate*P['IT_kW_per_resident']/1000,atol=1e-10)
    p=df.population_working_estimate.to_numpy(dtype=float); w=p/p.sum()
    v=P['vehicles']; ntot=round(p.sum()*v['free_vehicle_coverage_per_household']/v['resident_per_household'])
    cars=fraction_allocations(ntot,w)
    nevs=fraction_allocations(round(ntot*v['EV_share']),cars.astype(float))
    df['households_approx']=p/v['resident_per_household']
    df['vehicles_free']=cars;df['electric_vehicles']=nevs;df['plugin_hybrid_vehicles']=cars-nevs
    f=P['food'];lossv=1-f['crop_and_processing_loss_fraction']; losss=1-f['seafood_processing_loss_fraction']
    df['free_vegetable_kg_year']=p*f['fresh_produce_kg_per_resident_yr']
    df['free_seafood_kg_year']=p*f['seafood_kg_per_resident_yr']
    df['greenhouse_free_programme_m2']=df.free_vegetable_kg_year/(f['greenhouse_yield_kg_per_m2_yr']*lossv)
    df['RAS_area_m2']=df.free_seafood_kg_year/(f['RAS_yield_kg_per_m2_yr']*losss)
    df['greenhouse_commercial_case_m2']=w*max(f['greenhouse_commercial_expansion_area_m2'],df.greenhouse_free_programme_m2.sum())
    df['seafood_gross_t_yr']=df.RAS_area_m2*f['RAS_yield_kg_per_m2_yr']/1000
    df['produce_gross_t_yr_community']=df.greenhouse_free_programme_m2*f['greenhouse_yield_kg_per_m2_yr']/1000
    df['produce_gross_t_yr_commercial']=df.greenhouse_commercial_case_m2*f['greenhouse_yield_kg_per_m2_yr']/1000
    df['RAS_makeup_m3_yr']=df.RAS_area_m2*f['RAS_makeup_m3_per_m2_yr']
    df['greenhouse_irrigation_m3_yr_community']=df.produce_gross_t_yr_community*1000*f['greenhouse_irrigation_m3_per_kg_gross']
    df['greenhouse_irrigation_m3_yr_commercial']=df.produce_gross_t_yr_commercial*1000*f['greenhouse_irrigation_m3_per_kg_gross']
    c=P['feed_and_biogas'];total_seaweed_kg=c['enrolled_cattle']*c['feed_per_cattle_dry_kg_per_day']*365*c['daily_dosing_adherence_fraction_assumed']
    df['cattle_enrolled_assumed']=fraction_allocations(c['enrolled_cattle'],w)
    df['Asparagopsis_dry_kg_yr']=df.cattle_enrolled_assumed*c['feed_per_cattle_dry_kg_per_day']*365*c['daily_dosing_adherence_fraction_assumed']
    df['Asparagopsis_saline_area_m2']=df.Asparagopsis_dry_kg_yr/c['dry_Asparagopsis_yield_kg_per_m2_yr']
    df['salaried_used_oil_pay_eur_yr']=w*P['backup_fuels']['UCO_litres_yr_potential_unverified']*P['backup_fuels']['UCO_collection_fraction']*P['backup_fuels']['UCO_buyback_eur_per_L']
    df['biogas_manure_t_yr']=w*c['manure_wet_t_yr_potential']*c['collection_fraction']
    df['biogas_plant_waste_t_yr']=w*c['plant_waste_wet_t_yr_potential']*c['collection_fraction']
    df['alfalfa_wet_t_dried_yr']=w*P['heat']['alfalfa_wet_t_yr']
    df['fertilizer_digestate_water_removed_t_yr']=w*P['heat']['digestate_water_removed_t_yr']
    for k in ['free_vegetable_kg_year','free_seafood_kg_year']:
        assert (df[k]>0).all()
    assert np.isclose(df.Asparagopsis_dry_kg_yr.sum(),total_seaweed_kg)
    return df

def weather_arrays(sites):
    usecols=['site_id','role','time_utc','temperature_2m','shortwave_radiation','wind_speed_100m','wind_speed_10m','dew_point_2m','cloud_cover']
    print('[WEATHER] Reading original 2010-2025 climate archive...',flush=True)
    wx=pd.read_csv(ROOT/'weather_hourly_ALL_sites.csv.gz',compression='gzip',usecols=usecols,
                   dtype={'site_id':'string','role':'string','time_utc':'string','temperature_2m':'float32',
                          'shortwave_radiation':'float32','wind_speed_100m':'float32','wind_speed_10m':'float32','dew_point_2m':'float32','cloud_cover':'float32'})
    arr=[]; dates0=None
    for s in sites.site_id:
        d=wx.loc[wx.site_id==s].sort_values('time_utc')
        if dates0 is None:dates0=d.time_utc.to_numpy(copy=True)
        else:assert np.array_equal(d.time_utc.to_numpy(),dates0),s
        arr.append((d.temperature_2m.to_numpy(dtype='float64'),d.shortwave_radiation.to_numpy(dtype='float64'),d.wind_speed_100m.to_numpy(dtype='float64'),d.wind_speed_10m.to_numpy(dtype='float64'),d.dew_point_2m.to_numpy(dtype='float64'),d.cloud_cover.to_numpy(dtype='float64')))
    del wx
    dates=pd.to_datetime(dates0,utc=True)
    assert len(dates)==140256 and dates0[0]=='2010-01-01T00:00Z' and dates0[-1]=='2025-12-31T23:00Z'
    return dates,arr

def renewable_profiles(sites,weather):
    cfg=P['renewables']; totalIT=sites.it_mw.sum()
    solar=np.zeros(len(weather[0][0]));wind=np.zeros(len(solar))
    for row,(temp,ghi,v,*_) in zip(sites.itertuples(),weather):
        wt=row.it_mw/totalIT
        module=temp+cfg['PV_reference_NMOT_C_per_Wm2']*ghi
        cf_solar=np.clip(ghi/1000*cfg['PV_dc_ac_factor']*cfg['PV_other_derate']*(1-.004*np.maximum(-30,module-25)),0,1)
        v=v*cfg['wind_site_derate']
        c=cfg['wind_cutin_ms'];rated=cfg['wind_rated_ms'];co=cfg['wind_cutout_ms']
        cf_wind=np.where((v<c)|(v>=co),0,np.clip((v**3-c**3)/(rated**3-c**3),0,1))*cfg['wind_available']
        solar+=wt*cf_solar;wind+=wt*cf_wind
    return solar*cfg['solar_MW'],wind*cfg['wind_MW']

def seasonal_hourly_total(year,month,amount_per_year:float,months:list[int],drying_slot=None):
    arr=np.zeros(len(year),dtype='float64')
    eligible=np.isin(month,months)
    if drying_slot is not None:eligible &= drying_slot
    for yy in range(2010,2026):
        mask=(year==yy)&eligible
        if mask.any():arr[mask]=amount_per_year/mask.sum()
    return arr

def thermal_and_load(sites,dates,weather,commercial:bool):
    N=len(dates);year=dates.year.to_numpy();month=dates.month.to_numpy()
    hour=dates.hour.to_numpy()
    drying_slot=(dates.dayofweek.to_numpy()<6)&(hour>=8)&(hour<18)
    c=P['feed_and_biogas'];h=P['heat'];f=P['food'];r=P['renewables'];v=P['vehicles']
    heat_names=['hot_water','space_heat','digester','alfalfa_drying','digestate_drying','other_drying','greenhouse','aquaculture']
    req={k:np.zeros(N,dtype='float64') for k in heat_names}
    met={k:np.zeros(N,dtype='float64') for k in heat_names}
    load=np.zeros(N); charge=np.zeros(N); site_cooling={}
    dry_alfa=seasonal_hourly_total(year,month,h['alfalfa_wet_t_yr']*h['alfalfa_water_removed_fraction']*h['dryer_MWh_per_t_water_removed'],[5,6,7,8,9],drying_slot)
    dry_digest=seasonal_hourly_total(year,month,h['digestate_water_removed_t_yr']*h['dryer_MWh_per_t_water_removed'],[3,4,5,6,7,8,9,10],drying_slot)
    dry_other=seasonal_hourly_total(year,month,h['other_farm_water_removed_t_yr']*h['dryer_MWh_per_t_water_removed'],list(range(1,13)),drying_slot)
    dig_t=(c['manure_wet_t_yr_potential']+c['plant_waste_wet_t_yr_potential'])*c['collection_fraction']*h['digester_thermal_MWh_per_t_input']
    dry_fans=(h['alfalfa_wet_t_yr']*h['alfalfa_water_removed_fraction']+h['digestate_water_removed_t_yr']+h['other_farm_water_removed_t_yr'])*h['agricultural_dryer_base_fan_MWh_per_t_evap']
    charging_hours=np.isin(hour,np.r_[np.arange(18,24),np.arange(0,8)])
    charge_frac=charging_hours.astype(float)
    for yy in range(2010,2026):
        yy_mask=(year==yy)
        charge_frac[yy_mask]/=charge_frac[yy_mask].sum()
    for row,(temp,ghi,*_) in zip(sites.itertuples(),weather):
        pop=row.population_working_estimate;weight=pop/sites.population_working_estimate.sum()
        gh_area=row.greenhouse_commercial_case_m2 if commercial else row.greenhouse_free_programme_m2
        ra=row.RAS_area_m2
        local={
            'hot_water':np.full(N,pop*h['hot_water_litres_resident_day']*h['hot_water_rise_K']*4.186/3600/24/1000*h['connected_hot_water_fraction']),
            'space_heat':np.maximum(0,h['space_heat_reference_C']-temp)*pop/h['household_residents']*h['household_space_heat_UA_kW_per_K']/1000,
            'digester':np.full(N,dig_t*weight/8766),
            'alfalfa_drying':dry_alfa*weight,
            'digestate_drying':dry_digest*weight,
            'other_drying':dry_other*weight,
            'greenhouse':np.maximum(0,h['greenhouse_U_W_per_m2_K']*np.maximum(0,h['greenhouse_target_C']-temp)-h['solar_heat_gain_fraction']*ghi)*gh_area/1e6,
            'aquaculture':(h['RAS_base_W_per_m2']+h['RAS_temp_W_per_m2_K']*np.maximum(0,h['greenhouse_target_C']-temp))*ra/1e6
        }
        available=np.full(N,row.it_mw*h['recoverable_fraction_of_IT']*(1-h['network_loss_fraction']))
        used_source_for_site=np.zeros(N)
        for k in heat_names:
            req[k]+=local[k]
            # Direct warm-water delivery: OEM 45 C rack supply yields ~55 C rack return.
            # No heat-pump temperature lift or heat-pump electrical penalty in the data-centre boundary.
            # This is an ENERGY ceiling; user-side supply-temperature compatibility remains unverified.
            source_required=local[k]
            actually_used_source=np.minimum(available,source_required)
            met[k]+=actually_used_source
            used_source_for_site+=actually_used_source
            available-=actually_used_source
        site_cooling[row.site_id]={'residual_heat_MW':np.maximum(0,row.it_mw*1.05-used_source_for_site),
          'recoverable_surplus_MW':np.maximum(0,available.copy()),
          'drying_active':drying_slot&((dry_alfa+dry_digest+dry_other)>0),
          'site_it_mw':row.it_mw}
        farm_fans=dry_fans*weight/8766
        RAS_aux=row.seafood_gross_t_yr*1000*r['RAS_kWh_per_kg_gross_output']/1000/8766
        LED=gh_area*r['commercial_greenhouse_LED_kWh_per_m2_yr']/1000/8766
        seaweed_aux=row.Asparagopsis_dry_kg_yr*r['seaweed_processing_kWh_per_kg_dry']/1000/8766
        seaweed_pumps=row.Asparagopsis_saline_area_m2*c['seaweed_pump_kWh_per_m2_yr']/1000/8766
        EVcharge_year=(row.electric_vehicles*v['annual_distance_km']*v['EV_kWh_per_100km']/100+
                      row.plugin_hybrid_vehicles*v['annual_distance_km']*v['PHEV_electric_distance_fraction']*v['PHEV_electric_kWh_per_100km']/100)/1000
        charge+=charge_frac*EVcharge_year
        load+=(row.it_mw*r['PUE_excluding_heatpump_and_farm_loads']+farm_fans+RAS_aux+LED+seaweed_aux+seaweed_pumps)
    useful=sum(met.values()); unserved=sum(req.values())-useful
    # 45 C direct supply is NOT equivalent to 60 C sanitary storage. Model
    # an explicit electrical, customer-side booster after the isolation HX.
    boost_cfg=h.get('potable_sanitary_booster',{})
    booster=np.zeros(N,dtype='float64')
    if boost_cfg.get('enabled',False):
        start=float(boost_cfg['incoming_water_C_nominal'])
        direct=float(boost_cfg['direct_heat_water_delivery_C_assumed'])
        storage=float(boost_cfg['sanitary_storage_minimum_C_assumed'])
        eta_boost=float(boost_cfg['electric_resistance_efficiency'])
        assert 0<eta_boost<=1 and storage>=direct>start
        booster=met['hot_water']*(storage-direct)/(direct-start)/eta_boost
    load+=charge+booster
    if np.any(load<0):raise RuntimeError('Negative electricity demand')
    stats={'potable_booster_electricity_MWh_per_year':float(booster.sum()/16),
           'potable_storage_60C_target_is_not_equivalent_to_55C_GPU_return':True,
           'useful_heat_MWh_per_year':float(useful.sum()/16),
           'requested_heat_MWh_per_year':float(sum(x.sum() for x in req.values())/16),
           'unserved_heat_MWh_per_year':float(unserved.sum()/16),
           'thermal_frac_served':float(useful.sum()/max(sum(x.sum() for x in req.values()),1)),
           'heat_pump_electricity_MWh_per_year':0.0,
           'heat_delivery_temperature_feasibility':'NOT VALIDATED: 55C rack return, exchanger approach, distribution losses and end-use minimum temperatures require site design',
           'free_vehicle_charging_MWh_per_year':float(charge.sum()/16),
           'total_electricity_MWh_per_year':float(load.sum()/16),
           'yearly_thermal_breakdown_served_MWh':{k:float(vv.sum()/16) for k,vv in met.items()},
           'yearly_thermal_breakdown_unserved_MWh':{k:float((req[k]-met[k]).sum()/16) for k in met}}
    return load,stats,site_cooling

def annual_feedstocks(sites):
    c=P['feed_and_biogas']; b=P['backup_fuels'];a=P['dryer_fertilizer']
    manure=c['manure_wet_t_yr_potential']*c['collection_fraction']
    plant=c['plant_waste_wet_t_yr_potential']*c['collection_fraction']
    methane_raw=(manure*c['manure_CH4_m3_per_t']+plant*c['plant_CH4_m3_per_t'])*c['digester_capture']
    methane_eff=methane_raw*(1-c['post_capture_leak_fraction'])
    gasfuel_MWh=methane_eff*c['CH4_kWh_per_m3']/1000
    UCO=b['UCO_litres_yr_potential_unverified']*b['UCO_collection_fraction']
    biodiesel_local=UCO*b['UCO_to_biodiesel_L_per_L']
    bio_total=biodiesel_local+b['certified_external_biodiesel_L_yr']
    farm=min(bio_total,b['farmer_subsidised_renewable_fuel_L_yr'])
    biodiesel_backup_MWh=(bio_total-farm)*b['biodiesel_kWh_per_L']/1000
    digestate_mass=(manure+plant)*a['digestate_yield_t_wet_per_t_collected']
    drydigestate=max(0,digestate_mass-P['heat']['digestate_water_removed_t_yr'])
    recoverable_N=(manure+plant)*a['digestate_N_kg_per_t_wet']*a['N_recovery_fraction']
    livestock=c['enrolled_cattle']; seaweed_kg=livestock*c['feed_per_cattle_dry_kg_per_day']*365*c['daily_dosing_adherence_fraction_assumed']
    seafood_gross_t=sites.seafood_gross_t_yr.sum()
    sea_N_avail=seafood_gross_t*c['RAS_available_N_kg_per_t_seafood_gross']*c['fraction_of_RAS_N_P_accessible_to_saline_seaweed_loop']
    sea_P_avail=seafood_gross_t*c['RAS_available_P_kg_per_t_seafood_gross']*c['fraction_of_RAS_N_P_accessible_to_saline_seaweed_loop']
    sea_N_required=seaweed_kg*c['Asparagopsis_N_mass_fraction']
    sea_P_required=seaweed_kg*c['Asparagopsis_P_mass_fraction']
    return {'manure_collected_t_yr':manure,'plant_waste_collected_t_yr':plant,
            'CH4_gross_captured_m3_yr':methane_raw,'CH4_usable_m3_yr':methane_eff,
            'biogas_available_MWh_fuel_yr':gasfuel_MWh,'UCO_collected_L_yr':UCO,
            'UCO_local_biodiesel_L_yr':biodiesel_local,'external_certified_biodiesel_L_yr':b['certified_external_biodiesel_L_yr'],
            'farmer_renewable_fuel_L_yr':farm,'backup_biodiesel_MWh_fuel_yr':biodiesel_backup_MWh,
            'wet_digestate_t_yr':digestate_mass,'partially_dried_digestate_t_yr':drydigestate,
            'digestate_recovered_N_kg_yr':recoverable_N,
            'digestate_substituted_mineral_N_kg_yr':recoverable_N*a['N_verified_farm_substitution_fraction_scenario'],
            'seaweed_required_dry_kg_yr':seaweed_kg,
            'seaweed_available_dry_kg_yr':sites.Asparagopsis_saline_area_m2.sum()*c['dry_Asparagopsis_yield_kg_per_m2_yr'],
            'seaweed_separate_saline_area_m2':sites.Asparagopsis_saline_area_m2.sum(),
            'RAS_transferable_N_kg_yr':sea_N_avail,'seaweed_N_demand_kg_yr':sea_N_required,
            'RAS_transferable_P_kg_yr':sea_P_avail,'seaweed_P_demand_kg_yr':sea_P_required,
            'seaweed_saline_makeup_m3_yr':sites.Asparagopsis_saline_area_m2.sum()*c['seaweed_saline_makeup_m3_per_m2_year']}

def network_dispatch(dates,load,pv,wind,feed):
    r=P['renewables'];bf=P['backup_fuels']
    battery=r['battery_MWh'];minimum=battery*r['battery_min_soc_fraction']
    soc=battery*.60; eta=r['battery_roundtrip_each_direction_eff']
    years=dates.year.to_numpy(); month=dates.month.to_numpy();day=dates.day.to_numpy()
    # Stress assumption: 48 consecutive grid-outage hours per year (15-16 August UTC).
    outages=np.isin(day,[15,16])&(month==8)
    available_grid=~outages
    keys=['generation','load','grid_import','grid_export','battery_charge','battery_discharge','curtailment','backup_generation','unserved_pre_fuel','battery_end_soc']
    records=[]
    for yy in range(2010,2026):
        accum=dict.fromkeys(keys,0.0);worst=0.0
        ids=np.nonzero(years==yy)[0]
        for i in ids:
            gen=float(pv[i]+wind[i]); dem=float(load[i]); net=gen-dem
            accum['generation']+=gen;accum['load']+=dem
            if net>=0:
                store=min(max(0,(battery-soc)/eta),net)
                soc+=store*eta;accum['battery_charge']+=store
                net-=store
                exp=min(net,r['grid_export_MW_unapproved']) if available_grid[i] else 0
                accum['grid_export']+=exp;accum['curtailment']+=net-exp
            else:
                deficit=-net
                withdraw=min(deficit,max(0,soc-minimum)*eta)
                soc-=withdraw/eta;accum['battery_discharge']+=withdraw; deficit-=withdraw
                imp=min(deficit,r['grid_import_MW_unapproved']) if available_grid[i] else 0
                accum['grid_import']+=imp;deficit-=imp
                bk=min(deficit,r['backup_generator_MW_unapproved']);accum['backup_generation']+=bk;deficit-=bk
                accum['unserved_pre_fuel']+=deficit;worst=max(worst,deficit)
        accum['battery_end_soc']=soc
        # Fuel supply is ANNUAL, no interannual negative fuel borrowing and no fabricated imports.
        backup_e=accum['backup_generation']
        eff=bf['engine_electric_efficiency_LHV']+bf['ORC_bottoming_incremental_electric_efficiency_UNVERIFIED']
        fuel_required=backup_e/eff
        avail_L=feed['backup_biodiesel_MWh_fuel_yr']
        avail_G=feed['biogas_available_MWh_fuel_yr']
        # When liquid stocks fall under one-third of starting usable fuel inventory, blend biogas;
        # 33% biodiesel energy fraction when dual-fuel; vendor validation REQUIRED.
        threshold=bf['liquid_tank_switch_threshold_fraction']
        first_liquid=min(fuel_required,avail_L*(1-threshold))
        remaining=max(0,fuel_required-first_liquid)
        minpilot=bf['dual_fuel_min_biodiesel_energy_fraction_unverified']
        pilot_remaining=max(0,avail_L-first_liquid)
        blend_total=min(remaining,pilot_remaining/minpilot if minpilot>0 else 0,avail_G/(1-minpilot) if minpilot<1 else 0)
        pilot_blend=blend_total*minpilot
        gas_blend=blend_total*(1-minpilot)
        liquid_used=first_liquid+pilot_blend
        gas_used=gas_blend
        remaining=max(0,remaining-blend_total)
        # Additional pure biodiesel if biogas is short, but no unsupported pure-biogas CI engine mode.
        extra_liquid=min(remaining,max(0,avail_L-liquid_used))
        liquid_used+=extra_liquid;remaining-=extra_liquid
        fuel_gap=max(0,remaining)
        generation_fuel_limited=min(backup_e,(fuel_required-fuel_gap)*eff)
        unserved=accum['unserved_pre_fuel']+backup_e-generation_fuel_limited
        balance_residual=(accum['generation']+accum['grid_import']+generation_fuel_limited+accum['battery_discharge']-
                          accum['load']-accum['grid_export']-accum['battery_charge']-accum['curtailment']+unserved)
        assert abs(balance_residual)<1e-5, (yy,balance_residual)
        records.append({'year':yy,**accum,'grid_outage_hours':int(np.sum(~available_grid[ids])),
                        'backup_MWh_after_annual_fuel_limits':generation_fuel_limited,
                        'backup_biodiesel_MWh_fuel':liquid_used,'backup_biogas_MWh_fuel':gas_used,
                        'unused_biodiesel_MWh_fuel':avail_L-liquid_used,'unused_biogas_MWh_fuel':avail_G-gas_used,
                        'backup_fuel_shortage_MWh_fuel':fuel_gap,'unserved_MWh':unserved,
                        'net_balance_error_MWh':balance_residual,'peak_unserved_pre_fuel_MW':worst,
                        'grid_export_revenue_eur':accum['grid_export']*r['grid_export_eur_per_MWh'],
                        'grid_import_cost_eur':accum['grid_import']*r['grid_eur_per_MWh']})
    return pd.DataFrame(records)

def carbon_and_cost(sites,dates,pv,wind,dispatch,therm,feed,commercial:bool,cool_summary):
    r=P['renewables'];v=P['vehicles']; f=P['food'];c=P['feed_and_biogas'];bc=P['backup_fuels'];k=P['carbon'];h=P['heat'];fin=P['finance'];a=P['dryer_fertilizer']
    pop=sites.population_working_estimate.sum();it=sites.it_mw.sum()
    ref_base_e=it*r['PUE_excluding_heatpump_and_farm_loads']*8766
    comparator_PV_MW=k['baseline_gas_campus_roof_PV_MWp_per_IT_MW']*it
    pv_ref_MWh=pv.sum()/16*r['solar_MW']**(-1)*comparator_PV_MW
    baseline_gas_fuel=(ref_base_e-pv_ref_MWh)/k['SOFC_electric_efficiency_reference']
    baseline_gas_t=baseline_gas_fuel*k['SOFC_fossil_gas_tCO2e_per_MWh_fuel_including_upstream']
    EVs=sites.electric_vehicles.sum();phevs=sites.plugin_hybrid_vehicles.sum()
    baseline_gasoline=(EVs+phevs)*v['annual_distance_km']*v['baseline_petrol_litre_per_100km']/100
    PHEV_litres=phevs*v['annual_distance_km']*(1-v['PHEV_electric_distance_fraction'])*v['PHEV_petrol_litre_per_100km_engine']/100
    saved_petrol_t=(baseline_gasoline-PHEV_litres)*v['petrol_lifecycle_kgCO2e_per_litre']/1000
    vehicle_embodied_t=(EVs*v['EV_incremental_manufacture_tCO2e_over_ICE']+phevs*v['PHEV_incremental_manufacture_tCO2e_over_ICE'])/v['vehicles_life_years']
    cattle_t=c['enrolled_cattle']*c['cattle_CH4_kg_per_head_yr']*c['effective_methane_reduction_fraction_scenario']*c['daily_dosing_adherence_fraction_assumed']*c['biogenic_CH4_GWP100']/1000
    recovered_manure_t=feed['manure_collected_t_yr']*c['manure_baseline_kgCH4_per_t_collected']*c['manure_baseline_avoid_fraction']*c['biogenic_CH4_GWP100']/1000
    leakage_t=feed['CH4_gross_captured_m3_yr']*c['post_capture_leak_fraction']*c['CH4_kg_per_m3']*c['biogenic_CH4_GWP100']/1000
    fert_credit_t=feed['digestate_substituted_mineral_N_kg_yr']*a['mineral_fertilizer_kgCO2e_per_kgN']/1000
    local_seaweed_t=feed['seaweed_required_dry_kg_yr']/1000*c['seaweed_LCA_tCO2e_per_t_dry_screen']
    carbon_rows=[];cost_rows=[]
    for row in dispatch.itertuples():
        year=row.year
        DG_grid=row.grid_import*r['grid_average_tCO2e_per_MWh_scenario']
        DG_WIND=wind[dates.year==year].sum()*r['wind_lifecycle_tCO2e_per_MWh']
        DG_PV=pv[dates.year==year].sum()*r['solar_lifecycle_tCO2e_per_MWh']
        DG_battery=r['battery_MWh']*r['stationary_battery_embodied_tCO2e_per_MWh_capacity']/r['stationary_battery_life_years']
        DG_biodiesel=row.backup_biodiesel_MWh_fuel*bc['renewable_biodiesel_lifecycle_tCO2e_per_MWh_fuel']
        DG_biogas=row.backup_biogas_MWh_fuel*bc['biogas_lifecycle_tCO2e_per_MWh_fuel_excluding_leak']
        # Captured digester methane not used in the generator is NOT allowed to disappear.
        # Screen 99% flare destruction with remaining CH4 slip counted, separately from
        # the 1.5% post-capture leakage already applied to gross gas output.
        flare_slip_fraction=c['unused_biogas_flare_methane_slip_fraction_scenario']
        DG_unused_flare_CH4=(row.unused_biogas_MWh_fuel*1000/c['CH4_kWh_per_m3']*
                             c['CH4_kg_per_m3']*flare_slip_fraction*c['biogenic_CH4_GWP100']/1000)
        new_sectors_and_grid_t=DG_grid+DG_WIND+DG_PV+DG_battery+DG_biodiesel+DG_biogas+vehicle_embodied_t+local_seaweed_t+leakage_t+DG_unused_flare_CH4
        hotwater_avoided=therm['yearly_thermal_breakdown_served_MWh']['hot_water']*k['hotwater_fossil_heating_tCO2e_per_MWh_useful_scenario']
        old_drying_avoided=therm['yearly_thermal_breakdown_served_MWh']['alfalfa_drying']*k['alfalfa_conventional_drying_tCO2e_per_MWh_useful_scenario']
        subsid_fuel_credit=feed['farmer_renewable_fuel_L_yr']*bc['diesel_fossil_tCO2e_per_L']-feed['farmer_renewable_fuel_L_yr']*bc['biodiesel_kWh_per_L']/1000*bc['renewable_biodiesel_lifecycle_tCO2e_per_MWh_fuel']
        main_baseline_other=hotwater_avoided+old_drying_avoided+saved_petrol_t+recovered_manure_t+cattle_t+fert_credit_t+subsid_fuel_credit
        net_avoided_t=baseline_gas_t+main_baseline_other-new_sectors_and_grid_t
        # Avoided existing solar generation not reused as a separate electricity export credit.
        carbon_rows.append({'year':year,'comparison':'matched gas SOFC computing + incumbent mobility/heating/manure/fertilizer',
            'gas_compute_reference_tCO2e':baseline_gas_t,'petrol_avoided_gross_tCO2e':saved_petrol_t,
            'hotwater_fossil_avoided_tCO2e_assumed':hotwater_avoided,'alfalfa_reference_fossil_avoided_tCO2e':old_drying_avoided,
            'manure_methane_avoided_tCO2e':recovered_manure_t,'Asparagopsis_75pct_enteric_methane_avoided_tCO2e':cattle_t,
            'verified_mineral_N_replacement_credit_assumed_tCO2e':fert_credit_t,
            'farmer_renewable_fuel_net_fossil_substitution_tCO2e':subsid_fuel_credit,
            'DG_grid_tCO2e':DG_grid,'DG_wind_lifecycle_tCO2e':DG_WIND,'DG_PV_lifecycle_tCO2e':DG_PV,
            'DG_battery_embodied_tCO2e_annualized':DG_battery,'DG_biodiesel_lifecycle_tCO2e':DG_biodiesel,
            'DG_biogas_lifecycle_tCO2e_excluding_leak':DG_biogas,'DG_digester_methane_leakage_tCO2e':leakage_t,'DG_unused_biogas_flare_CH4_slip_tCO2e':DG_unused_flare_CH4,
            'DG_EV_and_PHEV_incremental_manufacture_tCO2e':vehicle_embodied_t,'DG_seaweed_processing_emissions_tCO2e':local_seaweed_t,
            'TOTAL_net_avoided_tCO2e_conditional':net_avoided_t,
            'food_product_substitution_credit_tCO2e_MAIN_LEDGER':0,
            'grid_export_displacement_credit_tCO2e_MAIN_LEDGER':0,
            'claim_status':'PROSPECTIVE CONDITIONAL; unverified yields, margins, baselines, methane suppression and grid approvals'})
    greenhouse_area=sites.greenhouse_commercial_case_m2.sum() if commercial else sites.greenhouse_free_programme_m2.sum()
    land_gr=greenhouse_area*f['greenhouse_CAPEX_eur_per_m2'] if 'greenhouse_CAPEX_eur_per_m2' in f else greenhouse_area*fin['greenhouse_CAPEX_eur_per_m2']
    land_ra=sites.RAS_area_m2.sum()*fin['RAS_CAPEX_eur_per_m2']
    col=float(cool_summary.loc[cool_summary.case=='expanded_55C_3C_Nminus1_quiet_night','conditional_CAPEX_eur'].sum())
    cooler=float(cool_summary.loc[cool_summary.case=='reference_dedicated_cooler','conditional_CAPEX_eur'].sum())
    fleet_CAPEX=EVs*v['EV_price_eur']+phevs*v['PHEV_price_eur']
    other={'wind':r['wind_MW']*fin['renewables_wind_CAPEX_eur_per_MW'],
           'solar':r['solar_MW']*fin['renewables_solar_CAPEX_eur_per_MW'],
           'battery':r['battery_MWh']*fin['battery_CAPEX_eur_per_MWh'],
           'farm_greenhouse':land_gr,'farm_RAS':land_ra,
           'seaweed_saline_scrubber':sites.Asparagopsis_saline_area_m2.sum()*c['seaweed_CAPEX_eur_per_m2'],
           'vehicles':fleet_CAPEX,'public_chargers':v['public_charger_CAPEX_eur'],
           'digester':c['digester_CAPEX_eur'],'waste_collection':c['waste_collection_CAPEX_eur'],
           'grid_interconnect':fin['grid_interconnection_CAPEX_eur'],
           'backup_generator':r['backup_generator_MW_unapproved']*1000*bc['generator_CAPEX_eur_per_kW'],
           'engine_ORC_unverified':r['backup_generator_MW_unapproved']*1000*bc['ORC_additional_CAPEX_eur_per_kW_backup'],
           'integrated_dryer_PVT_cooling':col,
           'digestate_drying':h['digestate_water_removed_t_yr']*fin['fertilizer_dryer_CAPEX_eur_per_t_water_evaporated_annual']}
    gross_capex=sum(other.values())
    main_capex_ann=annualize(fin['discount_rate'],fin['project_years'])*gross_capex
    fleet_ann=fleet_CAPEX/v['vehicles_life_years']
    # Prevent 25-year capital annuity PLUS 12-year fleet annual depreciation double count:
    # This project-level levelised cost uses CRF on the fleet as a separate 12-year class.
    ann_capex=annualize(fin['discount_rate'],fin['project_years'])*(gross_capex-fleet_CAPEX)+annualize(fin['discount_rate'],v['vehicles_life_years'])*fleet_CAPEX
    fixed_OM=(other['wind']*fin['wind_fixed_OM_fraction']+other['solar']*fin['solar_fixed_OM_fraction']+
              other['battery']*fin['battery_fixed_OM_fraction']+
              (land_gr+land_ra)*fin['agriculture_fixed_OM_fraction']+v['chargers_annual_OM_eur']+
              fin['other_programme_admin_eur_per_year']+c['LDAR_eur_per_year'])
    uco_cost=(feed['UCO_collected_L_yr']*(bc['UCO_buyback_eur_per_L']+bc['UCO_transport_eur_per_L'])+
              feed['UCO_local_biodiesel_L_yr']*bc['UCO_to_fuel_processing_eur_per_L']+
              feed['external_certified_biodiesel_L_yr']*bc['external_biodiesel_eur_per_L'])
    manure_cost=(feed['manure_collected_t_yr']*c['manure_collection_eur_per_t']+feed['plant_waste_collected_t_yr']*c['plant_waste_collection_eur_per_t']+
                 (feed['manure_collected_t_yr']+feed['plant_waste_collected_t_yr'])*c['digester_annual_eur_per_t_wet'])
    seaweed_OM=feed['seaweed_required_dry_kg_yr']*c['seaweed_cost_eur_per_kg']
    veg_surplus_t=max(0,(greenhouse_area*f['greenhouse_yield_kg_per_m2_yr']*(1-f['crop_and_processing_loss_fraction'])-
                         sites.free_vegetable_kg_year.sum())/1000)
    veggie_sales=veg_surplus_t*1000*f['additional_produce_market_eur_per_kg']
    digestate_sales=feed['partially_dried_digestate_t_yr']*a['fertilizer_selling_eur_per_t_partially_dry']
    drying_sales=h['alfalfa_wet_t_yr']*a['alfalfa_discount_drying_eur_per_t_wet']+h['other_farm_water_removed_t_yr']*a['other_drying_fee_eur_per_t_water_evaporated']
    sales=veggie_sales+digestate_sales+drying_sales
    farmer_fuel_subsidy_cost=feed['farmer_renewable_fuel_L_yr']*bc['farmer_fuel_subsidy_eur_per_L']
    for row in dispatch.itertuples():
        opex=(fixed_OM+uco_cost+manure_cost+seaweed_OM+farmer_fuel_subsidy_cost+row.grid_import_cost_eur+
             row.backup_MWh_after_annual_fuel_limits*bc['generator_maintenance_eur_per_MWh_e'])
        net=ann_capex+opex-row.grid_export_revenue_eur-sales
        cost_rows.append({'year':row.year,'scenario':'commercial_expansion' if commercial else 'community_first',
             'all_known_CAPEX_eur':gross_capex,'annuitized_known_CAPEX_eur':ann_capex,
             'annual_OM_and_fuel_and_energy_eur':opex,'grid_export_revenue_eur':row.grid_export_revenue_eur,
             'paid_farm_drying_services_revenue_eur':drying_sales,'paid_surplus_produce_revenue_eur':veggie_sales,
             'fertilizer_sales_revenue_eur':digestate_sales,'net_annual_cost_eur_conditional':net,
             'free_food_retail_value_eur_not_sales':pop*(f['fresh_produce_kg_per_resident_yr']*f['additional_produce_market_eur_per_kg']+
                                                          f['seafood_kg_per_resident_yr']*f['seafood_market_value_eur_per_kg']),
             'free_vehicle_fleet_assumed':int(EVs+phevs),'UCO_buyback_eur_per_year':feed['UCO_collected_L_yr']*bc['UCO_buyback_eur_per_L'],
             'CAUTION_unpriced':'IT facility/GPU capex, land, permitting, crop labour, fish feed, infrastructure; 55C and ORC performance unverified'})
    return pd.DataFrame(carbon_rows),pd.DataFrame(cost_rows),{'CAPEX':other,'fuel_total_available_e_MWh':(feed['backup_biodiesel_MWh_fuel_yr']+feed['biogas_available_MWh_fuel_yr'])*(bc['engine_electric_efficiency_LHV']+bc['ORC_bottoming_incremental_electric_efficiency_UNVERIFIED']),
             'conventional_cooler_CAPEX_comparator_eur':cooler,'veg_surplus_t_yr':veg_surplus_t}

def run():
    t0=time.monotonic();sites=input_sites();dates,wx=weather_arrays(sites)
    solar,wind=renewable_profiles(sites,wx)
    feed=annual_feedstocks(sites)
    sites.to_csv(OUT/'TEN_SITE_POPULATION_IT_FOOD_AQUACULTURE_VEHICLES.csv',index=False,float_format='%.6f')
    (OUT/'BIOMASS_FUELS_NUTRIENT_BALANCES.json').write_text(json.dumps(feed,indent=2,default=json_default),encoding='utf-8')
    summary=[]
    for commercial in [False,True]:
        name='COMMUNITY_FIRST' if not commercial else 'COMMERCIAL_GREENHOUSE_EXPANSION'
        print('[CASE]',name,flush=True)
        load,thermal,cooling_inputs=thermal_and_load(sites,dates,wx,commercial)
        print('[COOLING] Resizing five reference, dryer, PVT and heatwave/failure cases...',flush=True)
        cool_table,extra_fan_load=run_cooling(sites,dates,wx,cooling_inputs,pv_mwp=P['renewables']['solar_MW'])
        cool_table.to_csv(OUT/f'{name}_COOLING_RESIZED_SITE_16YEAR.csv',index=False,float_format='%.8f')
        cool_network=cool_table.groupby('case',as_index=False).agg(cooling_unserved_MWh_16yr=('cooling_unserved_MWh_16yr','sum'),cooling_unserved_hours_16yr=('cooling_unserved_hours_16yr','sum'),cooling_fan_and_PVT_pump_MWh_16yr=('cooling_fan_and_PVT_pump_MWh_16yr','sum'),PVT_area_m2=('PVT_area_m2','sum'),empty_dryer_airflow_m3_h_nameplate=('dryer_exhaust_airflow_m3_h_nameplate','sum'),cost_eur=('conditional_CAPEX_eur','sum'))
        cool_network.to_csv(OUT/f'{name}_COOLING_RESIZED_NETWORK_16YEAR.csv',index=False,float_format='%.8f')
        load+=extra_fan_load
        disp=network_dispatch(dates,load,solar,wind,feed)
        carbo,cost,capital=carbon_and_cost(sites,dates,solar,wind,disp,thermal,feed,commercial,cool_table)
        disp.to_csv(OUT/f'{name}_ANNUAL_GRID_BACKUP.csv',index=False,float_format='%.8f')
        carbo.to_csv(OUT/f'{name}_ANNUAL_CO2e_LEDGER.csv',index=False,float_format='%.8f')
        cost.to_csv(OUT/f'{name}_ANNUAL_ECONOMICS.csv',index=False,float_format='%.8f')
        (OUT/f'{name}_CAPEX_COMPONENTS.json').write_text(json.dumps(capital,indent=2,default=json_default),encoding='utf-8')
        (OUT/f'{name}_THERMAL_HEAT_BALANCE.json').write_text(json.dumps(thermal,indent=2,default=json_default),encoding='utf-8')
        recap={'scenario':name,'population':int(sites.population_working_estimate.sum()),'IT_MW':float(sites.it_mw.sum()),
          'IT_kW_per_resident':float(sites.it_mw.sum()*1000/sites.population_working_estimate.sum()),
          'greenhouse_area_m2':float((sites.greenhouse_commercial_case_m2 if commercial else sites.greenhouse_free_programme_m2).sum()),
          'RAS_area_m2':float(sites.RAS_area_m2.sum()),'seafood_delivered_kg_per_resident_yr':P['food']['seafood_kg_per_resident_yr'],
          'produce_delivered_kg_per_resident_yr':P['food']['fresh_produce_kg_per_resident_yr'],
          'RAS_makeup_m3_per_year':float(sites.RAS_makeup_m3_yr.sum()),
          'greenhouse_irrigation_m3_per_year':float((sites.greenhouse_irrigation_m3_yr_commercial if commercial else sites.greenhouse_irrigation_m3_yr_community).sum()),
          'free_vehicles':int(sites.vehicles_free.sum()),'EVs':int(sites.electric_vehicles.sum()),'PHEVs':int(sites.plugin_hybrid_vehicles.sum()),
          'annual_grid_import_MWh_16yr_mean':float(disp.grid_import.mean()),'annual_grid_export_MWh_16yr_mean':float(disp.grid_export.mean()),
          'annual_unserved_electricity_MWh_16yr_mean':float(disp.unserved_MWh.mean()),
          'annual_net_CO2e_reduction_t_16yr_mean_CONDITIONAL':float(carbo.TOTAL_net_avoided_tCO2e_conditional.mean()),
          'annual_net_community_cost_eur_16yr_mean_CONDITIONAL':float(cost.net_annual_cost_eur_conditional.mean()),
          'annual_heat_MWh_served':thermal['useful_heat_MWh_per_year'],
          'annual_heat_MWh_unserved':thermal['unserved_heat_MWh_per_year'],
          'annual_cooling_auxiliary_electricity_MWh':float(extra_fan_load.sum()/16),
          'cooling_unserved_MWh_16years_SELECTED_stress_quiet':float(cool_network.loc[cool_network.case=='expanded_55C_3C_Nminus1_quiet_night','cooling_unserved_MWh_16yr'].iloc[0]),
          'unverified_or_failing_assumptions':[]}
        if recap['annual_unserved_electricity_MWh_16yr_mean']>0:recap['unverified_or_failing_assumptions'].append('ELEC reliability violation under 48h grid outage / limited renewable fuel')
        if recap['annual_heat_MWh_unserved']>1e-4:recap['unverified_or_failing_assumptions'].append('THERMAL heat delivery shortfall from finite IT waste heat; backup heat required')
        if recap['cooling_unserved_MWh_16years_SELECTED_stress_quiet']>1e-4:recap['unverified_or_failing_assumptions'].append('Cooling RESIZED 55C stress quiet-hours scenario fails modeled thermal reliability; dedicated firm backup required')
        if feed['RAS_transferable_N_kg_yr']<feed['seaweed_N_demand_kg_yr'] or feed['RAS_transferable_P_kg_yr']<feed['seaweed_P_demand_kg_yr']:
            recap['unverified_or_failing_assumptions'].append('Asparagopsis nutrient transfer deficit: nutrient make-up required')
        recap['unverified_or_failing_assumptions'].extend(['Local population and product yield field verification required',
              'Water supply rights unapproved; saline Asparagopsis RAS nutrient transfer unproven',
              '55C dryer/PVT thermal heat rejection re-sized in this simplified 16-year model, but requires manufacturer limits, redundancy, acoustic and weather verification',
              'ORC 4.5 percentage point recovery, backup dual-fuel operation, gas storage and 33% minimum pilot fraction vendor unverified',
              'Net CO2e and cost exclude some embodied/operating emissions and expenses (full LCA required)',
              'Commercial greenhouse production requires market contracts, irrigation and greenhouse heating capacity'])
        summary.append(recap)
        print('  energy import/export GWh/y',round(recap['annual_grid_import_MWh_16yr_mean']/1000,1),round(recap['annual_grid_export_MWh_16yr_mean']/1000,1),
              'unserved electricity MWh/year',round(recap['annual_unserved_electricity_MWh_16yr_mean'],1),
              'unserved heat MWh/year',round(recap['annual_heat_MWh_unserved'],1),flush=True)
    (OUT/'SUMMARY_16YEAR_CONDITIONAL.json').write_text(json.dumps(summary,indent=2,default=json_default),encoding='utf-8')
    # Validating exact per-resident and product delivery, no double credit for food or grid exports.
    assert (sites.it_mw*1000/sites.population_working_estimate-4.6).abs().max()<1e-9
    assert np.isclose(sites.free_vegetable_kg_year.sum(),P['population_total_expected']*146)
    assert np.isclose(sites.free_seafood_kg_year.sum(),P['population_total_expected']*46)
    assert np.isclose((sites.greenhouse_free_programme_m2*P['food']['greenhouse_yield_kg_per_m2_yr']*(1-P['food']['crop_and_processing_loss_fraction'])).sum(),sites.free_vegetable_kg_year.sum())
    assert np.isclose((sites.RAS_area_m2*P['food']['RAS_yield_kg_per_m2_yr']*(1-P['food']['seafood_processing_loss_fraction'])).sum(),sites.free_seafood_kg_year.sum())
    assert all(x['IT_kW_per_resident']==4.6 or abs(x['IT_kW_per_resident']-4.6)<1e-9 for x in summary)
    print('[DONE] Wrote independent per-site, 16-year energy, carbon, costs and heat reports',round(time.monotonic()-t0,1),'seconds',flush=True)

if __name__=='__main__':
    run()
