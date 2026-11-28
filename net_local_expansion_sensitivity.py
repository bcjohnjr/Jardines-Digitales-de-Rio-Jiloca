#!/usr/bin/env python3
"""Weather-matched network energy dispatch of solar/wind expansion sensitivity.

Does NOT alter core model assumptions, re-price GPU hours, or certify any site.
Rebuilds original community-first load and selected cooling auxiliaries, then
scales both wind & solar capacity profiles equally and tests two hypothetical
export-connection ceilings. No new land, permissions or dispatch revenue claims.
"""
from pathlib import Path
import csv,json
import jiloca_circular_model as m
from cooling_hourly_resized import run_cooling
ROOT=Path(__file__).resolve().parent

def run():
    s=m.input_sites(); dates, weather=m.weather_arrays(s)
    solar, wind=m.renewable_profiles(s,weather)
    feed=m.annual_feedstocks(s)
    load,therm,cooling=m.thermal_and_load(s,dates,weather,commercial=False)
    _,fan=run_cooling(s,dates,weather,cooling,pv_mwp=m.P['renewables']['solar_MW'])
    load=load+fan
    r=m.P['renewables']; default_export=r['grid_export_MW_unapproved']
    finance=m.P['finance']; ann=m.annualize(float(finance['discount_rate']),int(finance['project_years']))
    results=[]
    try:
        for expcap in (default_export,200):
            r['grid_export_MW_unapproved']=expcap
            for scale in (1,1.5,2,2.5,3,4,5):
                out=m.network_dispatch(dates,load,solar*scale,wind*scale,feed)
                imports=out.grid_import.mean()/1000;exports=out.grid_export.mean()/1000
                annual_min=(out.grid_export-out.grid_import).min()/1000
                solar_new=(scale-1)*r['solar_MW']; wind_new=(scale-1)*r['wind_MW']
                addcap=solar_new*finance['renewables_solar_CAPEX_eur_per_MW']+wind_new*finance['renewables_wind_CAPEX_eur_per_MW']
                # Conservative, incomplete annualized added renewable capex + fixed O&M, excludes
                # enlarged PVT hydraulic array, switchgear, land, financing fees and grid export upgrades.
                om=solar_new*finance['renewables_solar_CAPEX_eur_per_MW']*finance['solar_fixed_OM_fraction']+wind_new*finance['renewables_wind_CAPEX_eur_per_MW']*finance['wind_fixed_OM_fraction']
                results.append({'scenario':'COMMUNITY_FIRST_NETWORK_ONLY','solar_wind_simultaneous_capacity_multiplier':scale,
                  'total_solar_nameplate_MW':round(r['solar_MW']*scale,3),'total_wind_nameplate_MW':round(r['wind_MW']*scale,3),
                  'assumed_grid_export_limit_MW_UNAPPROVED':expcap,
                  'annual_mean_generation_GWh':round(out.generation.mean()/1000,3),
                  'annual_mean_load_GWh':round(out.load.mean()/1000,3),
                  'annual_mean_grid_import_GWh':round(imports,3),
                  'annual_mean_grid_export_GWh':round(exports,3),
                  'annual_mean_net_grid_export_GWh':round(exports-imports,3),
                  'lowest_year_net_grid_export_GWh':round(annual_min,3),
                  'years_with_net_export':int((out.grid_export>=out.grid_import).sum()),
                  'full_16years_net_grid_export':bool((out.grid_export>=out.grid_import).all()),
                  'mean_electric_unserved_MWh_annual':round(out.unserved_MWh.mean(),3),
                  'mean_annual_curtailment_GWh':round(out.curtailment.mean()/1000,3),
                  'additional_solar_MW':round(solar_new,3),
                  'additional_wind_MW':round(wind_new,3),
                  'partial_additional_CAPEX_eur_UNVERIFIED':round(addcap,2),
                  'partial_additional_annualized_CAPEX_plus_OM_eur_UNVERIFIED':round(addcap*ann+om,2),
                  'note':'PROSPECTIVE dispatch; unapproved 200MW export cap; no line-flow, location, land, permits or market/EAC certification'})
                print('[SUPPLY] export_cap=%sMW scale=%s imports=%.1f exports=%.1f GWh/y; net exporter in %d/16 years'%(
                    expcap,scale,imports,exports,results[-1]['years_with_net_export']),flush=True)
    finally: r['grid_export_MW_unapproved']=default_export
    path=ROOT/'NET_LOCAL_RENEWABLE_EXPANSION_SENSITIVITY.csv'
    with path.open('w',newline='',encoding='utf-8') as f:
        wr=csv.DictWriter(f,fieldnames=list(results[0]));wr.writeheader();wr.writerows(results)
    print('[SENSITIVITY] completed',len(results),'network-wide screens at',path)
    return results
if __name__=='__main__':run()
