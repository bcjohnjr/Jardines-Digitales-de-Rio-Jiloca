#!/usr/bin/env python3
"""Jiloca V9.3 lifetime renewable power + community GPU premium.

RUN: python lifecycle_economics_v9_3.py [--prices-csv /path/OMIE_prices.csv]
Inputs: previously reproduced V9_RESULTS/*.csv, assumptions.json and hourly weather archive.
Prices are explicit stress assumptions unless a *complete* UTC hourly file is supplied.
This financial analysis is forward-looking, not a quotation, signed PPA or bankable forecast.
"""
from __future__ import annotations
import argparse, csv, json, math, sys
from pathlib import Path
import numpy as np
import pandas as pd
import jiloca_circular_model as base
import run_v9_comparators as v9

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'V9_3_ECONOMICS'; OUT.mkdir(exist_ok=True)
D=json.loads((ROOT/'assumptions.json').read_text(encoding='utf-8'))
R=D['renewables']; F=D['finance']; C=D['feed_and_biogas']; V=D['vehicles']; B=D['backup_fuels']; H=D['heat']; A=D['dryer_fertilizer']; FOOD=D['food']
LIFE=25; DISCOUNT=float(F['discount_rate']); GPU_PER_RACK=72
HOURS_PER_YEAR=8766.0 # 2010–2025 UTC hour count /16; future calendar-year equivalent

def npv(series, rate=DISCOUNT):
    return sum(float(x)/(1+rate)**t for t,x in enumerate(series))

def annuity_pv(n=LIFE):return sum(1/(1+DISCOUNT)**t for t in range(1,n+1))

def asset_lcoe(name,capex,first_year_MWh,life_years,om_fraction,degradation,renewal_t=None,renewal_pct=0.0, salvage=False):
    """Real-EUR discounted LCOE; no thermal-credit invented for PVT."""
    life_years=int(life_years); costs=[capex]+[capex*om_fraction]*(life_years)
    if renewal_t and renewal_t<life_years: costs[renewal_t]+=capex*renewal_pct
    mwh=[0]+[first_year_MWh*((1-degradation)**(t-1)) for t in range(1,life_years+1)]
    energy_pv=npv(mwh); cost_pv=npv(costs)
    return {'technology':name,'life_years':life_years,'initial_CAPEX_eur':capex,'annual_first_year_MWh':first_year_MWh,
           'fixed_OM_eur_per_year':capex*om_fraction,'annual_real_degradation_fraction':degradation,
           'replacement_year':renewal_t or '', 'replacement_pct_CAPEX':renewal_pct,
           'discounted_costs_eur':cost_pv,'discounted_generation_MWh':energy_pv,
           'LCOE_eur_per_MWh':cost_pv/energy_pv if energy_pv else float('nan'),
           'assumption_status':'scenario; plant costs, technical performance and financing unverified'}

def hourly_replay(sites,dates,weather,pv,wind,scenario):
    """Replays published physical aggregate dispatch rules, outputs *hourly* imports/exports.
    Backup-fuel annual caps are audited in published annual dispatch; here only gross
    grid-trade volumes are used and are checked against saved V9 annual results.
    """
    commercial=scenario=='commercial_greenhouse_expansion'
    load,thermal,cooling_inputs=base.thermal_and_load(sites,dates,weather,commercial)
    cool,additional=base.run_cooling(sites,dates,weather,cooling_inputs,pv_mwp=R['solar_MW'])
    load=np.asarray(load+additional,dtype=float)
    n=len(load); exp=np.zeros(n); imp=np.zeros(n); curtain=np.zeros(n)
    batt=R['battery_MWh']; low=batt*R['battery_min_soc_fraction']; soc=batt*0.60
    eta=R['battery_roundtrip_each_direction_eff']
    yrs=dates.year.to_numpy(); mo=dates.month.to_numpy(); day=dates.day.to_numpy()
    for i in range(n):
        net=float(pv[i]+wind[i]-load[i]);available=not(mo[i]==8 and day[i] in (15,16))
        if net>=0:
            store=min(max(0,(batt-soc)/eta),net);soc+=store*eta;net-=store
            e=min(net,R['grid_export_MW_unapproved']) if available else 0
            exp[i]=e;curtain[i]=net-e
        else:
            deficiency=-net;w=min(deficiency,max(0,soc-low)*eta)
            soc-=w/eta;deficiency-=w
            imp[i]=min(deficiency,R['grid_import_MW_unapproved']) if available else 0
    return pd.DataFrame({'timestamp_utc':dates,'year':yrs,'export_MWh':exp,'import_MWh':imp,'curtailment_MWh':curtain,'site_total_load_MWh':load})

def price_vector(hourly, prices_path=None):
    ts=pd.DatetimeIndex(hourly['timestamp_utc'])
    if prices_path:
        data=pd.read_csv(prices_path)
        cols={'timestamp_utc','price_eur_per_MWh'}
        if not cols.issubset(data.columns):raise ValueError('Prices CSV needs timestamp_utc,price_eur_per_MWh')
        data['timestamp_utc']=pd.to_datetime(data['timestamp_utc'],utc=True,errors='raise')
        if data.timestamp_utc.duplicated().any():raise ValueError('Duplicate UTC market-price timestamps')
        series=data.set_index('timestamp_utc')['price_eur_per_MWh'].astype(float)
        ts_utc=ts.tz_localize('UTC') if ts.tz is None else ts.tz_convert('UTC')
        matched=series.reindex(ts_utc)
        if matched.isna().any():raise ValueError(f'OMIE price records incomplete: {matched.isna().sum()} missing hours. Refuse silent interpolation.')
        return matched.to_numpy(), 'user_supplied_hourly_observed_price', 'raw submitted prices; economic forward extrapolation still a scenario'
    # Explicit nonobserved deterministic hourly price SHAPE with hourly mean normalized to €59/MWh.
    hr=ts.hour.to_numpy();weekday=ts.dayofweek.to_numpy()
    shape=np.where((hr>=10)&(hr<17),0.70,np.where((hr>=17)&(hr<22),1.25,1.0)).astype(float)
    shape=np.where(weekday>=5,shape*0.90,shape)
    p=shape*(59.0/shape.mean())
    return p,'illustrative_diurnal_price_shape','NOT historic OMIE hourly prices; 59 EUR/MWh hourly average'

def choose_cash_costs(sites,commercial=False):
    """Source-recoverable network finance terms, with unpriced inputs separately flagged."""
    feed=base.annual_feedstocks(sites)
    pop=sites.population_working_estimate.sum()
    EVs=sites.electric_vehicles.sum();phevs=sites.plugin_hybrid_vehicles.sum()
    fleet=(EVs+phevs)*V['EV_price_eur']
    gr_area=(sites.greenhouse_commercial_case_m2.sum() if commercial else sites.greenhouse_free_programme_m2.sum());ras_area=sites.RAS_area_m2.sum()
    rural_capex={
      'vehicles':fleet,
      'public_chargers':V['public_charger_CAPEX_eur'],
      'greenhouses':gr_area*F['greenhouse_CAPEX_eur_per_m2'],
      'aquaculture':ras_area*F['RAS_CAPEX_eur_per_m2'],
      'seaweed_saline_cultivation':sites.Asparagopsis_saline_area_m2.sum()*C['seaweed_CAPEX_eur_per_m2'],
      'digester':C['digester_CAPEX_eur'],
      'waste_collection':C['waste_collection_CAPEX_eur'],
      'digestate_dryers':H['digestate_water_removed_t_yr']*F['fertilizer_dryer_CAPEX_eur_per_t_water_evaporated_annual']
    }
    generation_capex={'wind':R['wind_MW']*F['renewables_wind_CAPEX_eur_per_MW'],
      'solar_PV':R['solar_MW']*F['renewables_solar_CAPEX_eur_per_MW'],
      'battery':R['battery_MWh']*F['battery_CAPEX_eur_per_MWh']}
    rural_annual_OM=(
      (rural_capex['greenhouses']+rural_capex['aquaculture'])*F['agriculture_fixed_OM_fraction']+
      V['chargers_annual_OM_eur']+F['other_programme_admin_eur_per_year']+C['LDAR_eur_per_year']+
      feed['UCO_collected_L_yr']*(B['UCO_buyback_eur_per_L']+B['UCO_transport_eur_per_L'])+
      feed['UCO_local_biodiesel_L_yr']*B['UCO_to_fuel_processing_eur_per_L']+
      B['certified_external_biodiesel_L_yr']*B['external_biodiesel_eur_per_L']+
      feed['manure_collected_t_yr']*C['manure_collection_eur_per_t']+
      feed['plant_waste_collected_t_yr']*C['plant_waste_collection_eur_per_t']+
      (feed['manure_collected_t_yr']+feed['plant_waste_collected_t_yr'])*C['digester_annual_eur_per_t_wet']+
      feed['seaweed_required_dry_kg_yr']*C['seaweed_cost_eur_per_kg']+
      B['farmer_subsidised_renewable_fuel_L_yr']*B['farmer_fuel_subsidy_eur_per_L'])
    veg_surplus_t=max(0,(gr_area*FOOD['greenhouse_yield_kg_per_m2_yr']*(1-FOOD['crop_and_processing_loss_fraction'])-
                         sites.free_vegetable_kg_year.sum())/1000)
    rural_annual_sales=(veg_surplus_t*1000*FOOD['additional_produce_market_eur_per_kg']+
      feed['partially_dried_digestate_t_yr']*A['fertilizer_selling_eur_per_t_partially_dry']+
      H['alfalfa_wet_t_yr']*A['alfalfa_discount_drying_eur_per_t_wet']+
      H['other_farm_water_removed_t_yr']*A['other_drying_fee_eur_per_t_water_evaporated'])
    return rural_capex,generation_capex,rural_annual_OM,rural_annual_sales

def year_cash_series(sites, scenario, wind_case, hourly, capex, gen_capex, om_rural, rural_sales, capture_price, export_allocation, use_gpu_upfront=False, gpu_rack_capex=4.2e6, utilization=.55, price_real_escalation=0.0):
    it_MW=float(sites.it_mw.sum()); rackcount=int(np.ceil(sites.it_mw*1000/135).sum())
    gpu_count=rackcount*GPU_PER_RACK
    # PUE includes cooling auxiliaries; non-IT includes charging and farm equipment.
    compute_annual=it_MW*R['PUE_excluding_heatpump_and_farm_loads']*HOURS_PER_YEAR
    total_annual=float(hourly.site_total_load_MWh.sum()/16)
    rural_share=np.clip((total_annual-compute_annual)/total_annual,0,1)
    gen_share=rural_share
    export_annual=float(hourly.export_MWh.sum()/16)
    import_annual=float(hourly.import_MWh.sum()/16)
    annual_export_rev_base=float(hourly.export_MWh.to_numpy() @ capture_price /16)
    if export_allocation=='none':export_alloc=0.0
    elif export_allocation=='pro_rata':export_alloc=rural_share
    elif export_allocation=='all':export_alloc=1.0
    else:raise ValueError(export_allocation)
    # GPU premium finances known rural costs only; base computing operations/GPU equipment excluded.
    gross_capex_rural=sum(capex.values())+gen_share*sum(gen_capex.values())
    yearly=[0.0]*(LIFE+1)
    yearly[0]=gross_capex_rural
    for y in range(1,LIFE+1):
        # Generation replacements, counted only on rural-allocated share. PVT extra excluded unless selected separately.
        if y==13:yearly[y]+=gen_share*gen_capex['solar_PV']*.12
        if y==15:yearly[y]+=gen_share*(gen_capex['wind']*.10+gen_capex['battery'])
        if y==12:yearly[y]+=capex['vehicles']
        if y==24:yearly[y]+=capex['vehicles']
        if y==LIFE:yearly[y]-=capex['vehicles']*11/12 # terminal salvage, year24 fleet has 11/12 useful life remaining
        wind_om=gen_capex['wind']*F['wind_fixed_OM_fraction']
        pv_om=gen_capex['solar_PV']*F['solar_fixed_OM_fraction']
        batt_om=gen_capex['battery']*F['battery_fixed_OM_fraction']
        year_price_mul=(1+price_real_escalation)**(y-1)
        annual_grid_import=import_annual*R['grid_eur_per_MWh']*year_price_mul
        annual_export_rev=annual_export_rev_base*year_price_mul
        yearly[y]+=om_rural+gen_share*(wind_om+pv_om+batt_om+annual_grid_import)-rural_sales-export_alloc*annual_export_rev
    gpu_hours_pv=sum((gpu_count*8760*utilization)/(1+DISCOUNT)**year for year in range(1,LIFE+1))
    required_surcharge=max(0.0,npv(yearly))/gpu_hours_pv
    # Financing all known non-GPU assets is different from the community-only premium; report separately.
    return {'wind_case':wind_case,'scenario':scenario,'utilization':utilization,'export_allocation':export_allocation,
      'annual_export_MWh_mean':export_annual,'annual_import_MWh_mean':import_annual,'export_capture_price_eur_per_MWh':annual_export_rev_base/export_annual if export_annual else 0,
      'annual_export_revenue_eur_y1':annual_export_rev_base,'annual_grid_import_cost_eur_y1':import_annual*R['grid_eur_per_MWh'],
      'rural_demand_share_assumed':rural_share,'initial_rural_and_allocated_energy_CAPEX_eur':gross_capex_rural,
      'annual_community_OM_eur_y1':om_rural,'annual_community_sales_eur_y1':rural_sales,
      'export_receipts_fraction_allocated_to_community':export_alloc,
      'community_net_present_cost_eur_25y':npv(yearly),
      'community_surplus_present_value_eur_25y':max(0.0,-npv(yearly)),
      'gpu_racks_135kW_site_rounded':rackcount,'gpu_count_assuming_72_per_rack':gpu_count,
      'billable_GPU_hours_per_year':gpu_count*8760*utilization,
      'required_community_GPU_premium_eur_per_GPUh':required_surcharge,
      'real_export_price_escalation':price_real_escalation,
      'warning':'conditional cost-recovery surcharge, excludes GPU capital and operations, unpriced costs, land, taxes, financing constraints, grid fees, PPA guarantees, and regulatory permits'}

def gpu_hardware_increment(racks,utilization,initial_rack_eur=4.2e6,life=4):
    # Alternative all-in GPU refresh financing; residual hardware at year 25 discounted, not cost of community programme.
    annual_hours=racks*GPU_PER_RACK*8760*utilization
    pv_h=annual_hours*annuity_pv()
    purchases=sum((racks*initial_rack_eur)/(1+DISCOUNT)**y for y in range(0,LIFE,life))
    last=((LIFE-1)//life)*life
    leftover=max(0,life-(LIFE-last))
    salvage=racks*initial_rack_eur*leftover/life/(1+DISCOUNT)**LIFE
    return (purchases-salvage)/pv_h

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--prices-csv');ap.add_argument('--skip-hourly',action='store_true');args=ap.parse_args()
    sites=base.input_sites();dates,weather=base.weather_arrays(sites)
    if not abs(sites.it_mw.sum()-64.8462)<1e-5:raise AssertionError('Network IT mismatch')
    pv,_=base.renewable_profiles(sites,weather)
    wind0=v9.wind_with_multiplier(sites,weather,1.0)
    meta=json.loads((ROOT/'V9_RESULTS/V9_ASSUMPTIONS_AND_STATUS.json').read_text(encoding='utf-8'))
    wind1=v9.wind_with_multiplier(sites,weather,meta['regional_proxy_speed_factor'])
    wind_cases={'unadjusted_ERA5':wind0,'regional_REE_2024_anchor_sensitivity':wind1}
    capex,gen_capex,rural_om,rural_sales=choose_cash_costs(sites,commercial=False)
    lcoe=[];premia=[];price_cases=[30,59,90]
    for wind_case,wind in wind_cases.items():
        att=pd.read_csv(ROOT/f'V9_RESULTS/community_first_{wind_case}_WIND_PV_YIELD_ALLOCATION.csv')
        firstwind=float(att.gross_wind_MWh.mean());firstpv=float(att.gross_solar_MWh.mean())
        lcoe.append(asset_lcoe(f'wind_{wind_case}',gen_capex['wind'],firstwind,25,F['wind_fixed_OM_fraction'],.003,15,.10))
        lcoe.append(asset_lcoe(f'solar_PV_{wind_case}',gen_capex['solar_PV'],firstpv,25,F['solar_fixed_OM_fraction'],.005,13,.12))
        for premium in [0,.20,.40]:
            lcoe.append(asset_lcoe(f'PVT_electricity_ALTERNATIVE_plus_{int(premium*100)}pct_{wind_case}',
              gen_capex['solar_PV']*(1+premium),firstpv,25,F['solar_fixed_OM_fraction'],.005,13,.12))
        for scenario in ['community_first','commercial_greenhouse_expansion']:
            capex,gen_capex,rural_om,rural_sales=choose_cash_costs(sites,commercial=(scenario=='commercial_greenhouse_expansion'))
            print('Hourly dispatch recovery',scenario,wind_case,flush=True)
            hourly=hourly_replay(sites,dates,weather,pv,wind,scenario)
            expected=pd.read_csv(ROOT/f'V9_RESULTS/{scenario}_{wind_case}_ANNUAL_DISPATCH.csv')
            hby=hourly.groupby('year').agg(grid_export=('export_MWh','sum'),grid_import=('import_MWh','sum'),curtailment=('curtailment_MWh','sum'))
            for k in ['grid_export','grid_import','curtailment']:
                deviation=float(abs(hby[k].values-expected[k].values).max())
                if deviation>1e-4:raise AssertionError((scenario,wind_case,k,deviation))
            prices,price_source,price_note=price_vector(hourly,args.prices_csv)
            # store hourly market-capture diagnostics by year, not 4x large 140k row files
            hourly['assumed_export_price_eur_per_MWh']=prices
            yearly=hourly.groupby('year').apply(lambda f: pd.Series({'export_MWh':f.export_MWh.sum(),
                   'import_MWh':f.import_MWh.sum(),'captured_export_revenue_eur':(f.export_MWh*f.assumed_export_price_eur_per_MWh).sum(),
                   'weighted_export_price_eur_MWh':(f.export_MWh*f.assumed_export_price_eur_per_MWh).sum()/max(1,f.export_MWh.sum()),
                   'mean_reference_market_price_eur_MWh':f.assumed_export_price_eur_per_MWh.mean()}),include_groups=False)
            yearly.to_csv(OUT/f'{scenario}_{wind_case}_YEARLY_HOURLY_PRICE_CAPTURE.csv')
            print('  mean exports',hourly.export_MWh.sum()/16,'price source',price_source,flush=True)
            for p in price_cases:
                adjusted_prices=prices*p/59.0
                for allocation in ['none','pro_rata','all']:
                    for u in [.35,.55,.75]:
                        for real_price_growth in [-.02,0.0,.02]:
                            rec=year_cash_series(sites,scenario,wind_case,hourly,capex,gen_capex,rural_om,rural_sales,adjusted_prices,allocation,utilization=u,price_real_escalation=real_price_growth)
                            rec['assumed_flat_price_mean_eur_per_MWh']=p
                            rec['price_source']=price_source
                            rec['standalone_gpu_hardware_refresh_eur_per_GPUh_ILLUSTRATIVE']=gpu_hardware_increment(rec['gpu_racks_135kW_site_rounded'],u)
                            premia.append(rec)
    pd.DataFrame(lcoe).to_csv(OUT/'RENEWABLE_LIFETIME_LCOE_25Y.csv',index=False)
    df=pd.DataFrame(premia);df.to_csv(OUT/'COMMUNITY_GPU_PREMIUM_SENSITIVITY_25Y.csv',index=False)
    # Export receipt projections and sensitivity: repeat 16-year observations as representative future generation, NOT forecast weather.
    export_rows=[]
    for wc in wind_cases:
        for scenario in ['community_first','commercial_greenhouse_expansion']:
            subset=df[(df.wind_case==wc)&(df.scenario==scenario)&(df.utilization==.55)&(df.export_allocation=='pro_rata')&(df.real_export_price_escalation==0)]
            for rec in subset.itertuples():
                for growth in [-.02,0,.02]:
                    flows=[0]+[rec.annual_export_revenue_eur_y1*(1+growth)**(y-1) for y in range(1,LIFE+1)]
                    export_rows.append({'scenario':scenario,'wind_case':wc,'base_market_price_eur_MWh':rec.assumed_flat_price_mean_eur_per_MWh,
                      'real_price_change_per_year':growth,'first_year_revenue_eur':flows[1],
                      'twentyfive_year_gross_undiscounted_revenue_eur':sum(flows[1:]),
                      'twentyfive_year_discounted_revenue_eur':npv(flows)})
    pd.DataFrame(export_rows).to_csv(OUT/'EXPORT_REVENUE_25YEAR_PRICE_SCENARIOS.csv',index=False)
    # Extra construction and staffing that were not priced in V8 are parametrized,
    # NOT assumed to be zero for financial adequacy. No double-counting with known capex.
    extra=[]
    for rec in premia:
        if rec['scenario']!='community_first' or rec['export_allocation']!='pro_rata' or rec['assumed_flat_price_mean_eur_per_MWh']!=59 or rec['real_export_price_escalation']!=0:continue
        billable_pv=rec['billable_GPU_hours_per_year']*annuity_pv()
        for extra_initial in [0,100e6,300e6]:
            for extra_annual in [0,10e6,30e6]:
                extra.append({'wind_case':rec['wind_case'],'utilization':rec['utilization'],
                  'extra_unpriced_community_initial_CAPEX_eur':extra_initial,
                  'extra_unpriced_community_annual_OM_eur':extra_annual,
                  'GPU_premium_eur_per_GPUh':rec['required_community_GPU_premium_eur_per_GPUh']+
                  (extra_initial+extra_annual*annuity_pv())/billable_pv,
                  'status':'sensitivity only; not validated community bids'})
    pd.DataFrame(extra).to_csv(OUT/'MISSING_COMMUNITY_COST_SENSITIVITY.csv',index=False)
    central=df[(df.scenario=='community_first')&(df.utilization==.55)&(df.assumed_flat_price_mean_eur_per_MWh==59)&(df.export_allocation=='pro_rata')&(df.real_export_price_escalation==0)]
    report={'version':'V9.3','finance_boundary':'real 2026 EUR, project 25 years; no assumed future spot-price observations',
       'source':'original 2010-2025 ERA5 hourly archive, V9.2 four scenarios, optional complete hourly price CSV',
       'price_source':price_source,'price_source_note':price_note,'discount_rate_real':DISCOUNT,
       'initial_CAPEX_component_rural_eur':capex,'initial_CAPEX_component_generation_eur':gen_capex,
       'rural_OM_annual_eur_approx':rural_om,'rural_sales_annual_eur_approx':rural_sales,
       'central_attribution':central.to_dict(orient='records'),
       'exclusions':['No contracted sale price, congestion, negative-price curtailment or balancing charge','No audited plant procurement','Unpriced land/permitting/crop wages/fish feed/water','Community benefits conditional on permitting','GPU rack and refresh costs are hypothetical, not vendor quotes','PVT conversion only an alternative electricity LCOE; no unverified thermal credit','Annual weather and load repeated as 16-year representative profile, not 25-year forecast']}
    (OUT/'FINANCE_AUDIT_AND_ASSUMPTIONS.json').write_text(json.dumps(report,indent=2,default=str),encoding='utf-8')
    print('central economic outputs:');print(central[['wind_case','export_capture_price_eur_per_MWh','required_community_GPU_premium_eur_per_GPUh','community_net_present_cost_eur_25y']].to_string(index=False))
    print('SUCCESS',OUT)

if __name__=='__main__':main()
