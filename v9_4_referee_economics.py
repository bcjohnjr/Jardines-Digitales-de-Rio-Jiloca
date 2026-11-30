#!/usr/bin/env python3
"""V9.4 referee-response audit: original + resized wind, renewables finance and social dividends.

This is an incremental auditable scenario analysis. External OMIE prices must be supplied;
never labels a synthetic/stress price as an observed price. No grid congestion or AC load-flow model.
"""
from __future__ import annotations
import argparse, csv, json, math
from pathlib import Path
import numpy as np
import pandas as pd
import jiloca_circular_model as base
import run_v9_comparators as v9
import lifecycle_economics_v9_3 as old

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'V9_4_ECONOMICS';OUT.mkdir(exist_ok=True)
D=base.P;R=D['renewables'];F=D['finance'];LIFE=25


def apv(rate):return sum((1+rate)**-y for y in range(1,LIFE+1))
def pv_cash(costs,rate):return sum(float(x)/(1+rate)**y for y,x in enumerate(costs))
def reprice(prices_file,ts,source="OMIE"):
    if prices_file:
        p=pd.read_csv(prices_file)
        if set(['timestamp_utc','price_eur_per_MWh'])-set(p):raise ValueError('OMIE file requires timestamp_utc,price_eur_per_MWh')
        p['timestamp_utc']=pd.to_datetime(p.timestamp_utc,utc=True)
        if p.timestamp_utc.duplicated().any():raise ValueError('duplicate OMIE times')
        idx=pd.DatetimeIndex(ts, tz='UTC') if not pd.DatetimeIndex(ts).tz else pd.DatetimeIndex(ts).tz_convert('UTC')
        vals=p.set_index('timestamp_utc')['price_eur_per_MWh'].astype(float).reindex(idx)
        # Allow data subsets (e.g. 2020–25) only when each whole reference year is complete.
        valid_years=[]
        for yy in sorted(set(idx.year)):
            j=idx.year==yy
            if vals[j].notna().all():valid_years.append(yy)
            elif vals[j].notna().any():raise ValueError(f'Incomplete year {yy}: partial historical prices cannot be used')
        if not valid_years:raise ValueError('No fully matched historical pricing year; request older OMIE records')
        return vals.to_numpy(), valid_years,f'observed_{source}_subset_historical_hindsight_not_forward_forecast'
    return None,[], 'NO_OBSERVED_OMIE_PRICES_SUPPLIED'


def pv_asset_cost(gencap,batt,rate):
    rows=[0.0]*(LIFE+1)
    wind=gencap['wind'];solar=gencap['solar_PV'];battery=batt
    rows[0]=wind+solar+battery
    for y in range(1,LIFE+1):
        rows[y]+=wind*F['wind_fixed_OM_fraction']+solar*F['solar_fixed_OM_fraction']+battery*F['battery_fixed_OM_fraction']
        if y==13:rows[y]+=solar*.12
        if y==15:rows[y]+=wind*.10+battery
    return pv_cash(rows,rate)


def community_nonpower_pv(sites,rate):
    rural,_,om,sales=old.choose_cash_costs(sites,commercial=False)
    cash=[0.]*(LIFE+1);cash[0]=sum(rural.values())
    for y in range(1,LIFE+1):
        cash[y]=om-sales
        if y in (12,24):cash[y]+=rural['vehicles']
    cash[LIFE]-=rural['vehicles']*11/12
    return pv_cash(cash,rate),rural,om,sales


def finance_for_case(hourly,sites,windmw,wind_case,rate,price,case_tag,energy_price,grid_purchase,merchant_zero_curtail=True):
    rural,gen,om,sales=old.choose_cash_costs(sites,commercial=False)
    gen['wind']=windmw*F['renewables_wind_CAPEX_eur_per_MW']
    year_idx=hourly.year.to_numpy();years=sorted(set(year_idx)); nyrs=len(years)
    all_export=hourly.export_MWh.to_numpy();all_import=hourly.import_MWh.to_numpy();all_load=hourly.site_total_load_MWh.to_numpy()
    if isinstance(price,np.ndarray):
        if len(price)!=len(all_export):raise ValueError('hourly price vector length mismatch')
        # For partial observed prices, must use only matched whole years for finance.
        mask=np.isfinite(price)
        if not mask.any():raise ValueError('no prices')
        exp=all_export[mask];imp=all_import[mask];load=all_load[mask];pr=price[mask]
        # Each covered year must be complete; annualized by observed number of years.
        n_match_years=len(set(year_idx[mask]));label=f'{n_match_years} observed price year(s), not full 2010–25'
    else:
        exp,imp,load=all_export,all_import,all_load
        pr=np.full(exp.shape,float(price));n_match_years=nyrs;label=case_tag
    # Merchant zero/negative offers are curtailed instead of sold, with no change to behind-the-meter electricity.
    positive=pr>0 if merchant_zero_curtail else np.ones(len(pr),bool)
    sold=np.where(positive,exp,0.)
    # Revenue net of explicitly modelled 7% 2026 IVPEE and export-MWh regulatory sensitivity.
    annual_gross=float((sold*pr).sum()/n_match_years)
    sold_mwh=float(sold.sum()/n_match_years)
    additional_curtail=float((exp-sold).sum()/n_match_years)
    ivpee=.07*max(0.,annual_gross)
    export_charge=0.641653*sold_mwh # 2026 published reference, NOT claimed for 2010–25
    net_exp=annual_gross-ivpee-export_charge
    annual_import=float(imp.sum()/n_match_years)
    annual_local_load=float(load.sum()/n_match_years)
    annual_internal_renewable=annual_local_load-annual_import
    assetpv=pv_asset_cost(gen,R['battery_MWh']*F['battery_CAPEX_eur_per_MWh'],rate)
    # no fixed charges or electricity tax on purchases; grid-only is screen, not contracted offer.
    power_pv=assetpv+(annual_import*grid_purchase-net_exp)*apv(rate)
    grid_only_pv=annual_local_load*grid_purchase*apv(rate)
    rural_pv,rural_cap,rural_om,rural_sales=community_nonpower_pv(sites,rate)
    gpu_racks=int(np.ceil(sites.it_mw*1000/135).sum());gpu_hours=gpu_racks*72*8760*.55
    # hardware capital component separate, not from actual supplier quotation.
    gpucash=[0.]*(LIFE+1)
    for y in range(0,LIFE,4):gpucash[y]+=gpu_racks*4.2e6
    unused=max(0,4-(LIFE-(LIFE-1)//4*4))
    gpucash[LIFE]-=gpu_racks*4.2e6*unused/4
    hardware_per_gpuhr=pv_cash(gpucash,rate)/(gpu_hours*apv(rate))
    return {'version':'V9.4','design':wind_case,'wind_MW':windmw,'discount_rate_real':rate,'price_case':case_tag,
        'market_price_note':label,'capture_price_gross_eur_MWh':(annual_gross/sold_mwh if sold_mwh else 0),
        'grid_import_GWh_yr':annual_import/1000,'export_before_market_GWh_yr':float(exp.sum()/n_match_years)/1000,
        'export_sold_GWh_yr':sold_mwh/1000,'zero_price_extra_curtail_GWh_yr':additional_curtail/1000,
        'annual_export_gross_mEUR':annual_gross/1e6,'annual_export_net_of_2026_tax_fee_mEUR':net_exp/1e6,
        'yearly_asset_cost_CRFeur_m':assetpv/apv(rate)/1e6,
        'community_nonpower_cost_annual_eur':rural_pv/apv(rate),
        'community_per_household_eur_yr':rural_pv/apv(rate)/(sites.population_working_estimate.sum()/2.4),
        'community_nonpower_cost_per_tCO2e_eur':rural_pv/apv(rate)/24716,
        'annualized_net_project_power_eur':power_pv/apv(rate),
        'local_demand_MWh_yr':annual_local_load,
        'net_power_cost_eur_local_MWh':power_pv/apv(rate)/annual_local_load,
        'base_grid_purchase_eur_MWh':grid_purchase,
        'self_build_minus_grid_power_eur_per_gpu_hour':(power_pv-grid_only_pv)/(gpu_hours*apv(rate)),
        'nonpower_community_eur_per_gpu_hour':rural_pv/(gpu_hours*apv(rate)),
        'total_incremental_vs_grid_plus_community_eur_per_gpu_hour':(power_pv-grid_only_pv+rural_pv)/(gpu_hours*apv(rate)),
        'illustrative_GPU_hardware_refresh_eur_per_gpu_hour':hardware_per_gpuhr,
        'overall_note':'All uncontracted inputs scenarios; IT staff/insurance/grid connections/gas reference/OEM electricity prices excluded.'}


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--omie-prices',type=Path);ap.add_argument('--price-source',choices=['OMIE','ENTSOE'],default='OMIE');ap.add_argument('--all-designs',action='store_true',help='Run all four 16-year physical scenarios; slow');args=ap.parse_args()
    sites=base.input_sites();dates,weather=base.weather_arrays(sites)
    if round(float(sites.it_mw.sum()),4)!=64.8462:raise AssertionError('IT design changed')
    windbase=float(R['wind_MW']);pv,pv_inputs=base.renewable_profiles(sites,weather)
    meta=json.loads((ROOT/'V9_RESULTS'/'V9_ASSUMPTIONS_AND_STATUS.json').read_text())
    mult=float(meta['regional_proxy_speed_factor'])
    prices,valid_years,price_status=reprice(args.omie_prices,dates,args.price_source)
    summary=[];finance=[];w_lcoe=[]
    feed=base.annual_feedstocks(sites)
    for tag,mw,mul in [('ERA5_555MW',555.,1.),('regionalproxy_555MW',555.,mult),('regionalproxy_300MW',300.,mult),('regionalproxy_200MW',200.,mult)]:
        if tag!='regionalproxy_200MW' and not args.all_designs: continue
        R['wind_MW']=mw
        wind=v9.wind_with_multiplier(sites,weather,mul)
        commercial=False
        load,thermal,cooling=base.thermal_and_load(sites,dates,weather,commercial)
        cool,extra=base.run_cooling(sites,dates,weather,cooling,pv_mwp=R['solar_MW'])
        actual_load=load+extra
        dispatch=base.network_dispatch(dates,actual_load,pv,wind,feed)
        ledgers,attrib,orig=v9.comparable_ledgers(sites,dates,pv,wind,dispatch,thermal,feed,commercial,cool)
        dispatch.to_csv(OUT/f'{tag}_ANNUAL_DISPATCH.csv',index=False)
        ledgers.to_csv(OUT/f'{tag}_COMPARATOR_CARBON.csv',index=False)
        h=old.hourly_replay(sites,dates,weather,pv,wind,'community_first')
        grp=h.groupby('year').agg(grid_export=('export_MWh','sum'),grid_import=('import_MWh','sum'),curtailment=('curtailment_MWh','sum'))
        assert max(abs(grp[k].to_numpy()-dispatch[k].to_numpy()).max() for k in ['grid_export','grid_import','curtailment'])<1e-4
        b=ledgers[(ledgers.comparator=='Spanish_grid_with_matched_rooftop_PV')&(ledgers.grid_factor_tCO2e_per_MWh==0.139)]
        g=ledgers[(ledgers.comparator=='Mora_gas_SOFC_with_rooftop_PV')&(ledgers.grid_factor_tCO2e_per_MWh==0.139)]
        summary.append({'design':tag,'wind_MW':mw,'wind_CF':float(attrib.gross_wind_MWh.sum()/(mw*len(dates))),
         'PV_MW':R['solar_MW'],'solar_CF':float(attrib.gross_solar_MWh.sum()/(R['solar_MW']*len(dates))),
         'grid_import_GWh_year':dispatch.grid_import.mean()/1000,'grid_export_GWh_year':dispatch.grid_export.mean()/1000,
         'curtailment_GWh_year':dispatch.curtailment.mean()/1000,
         'grid_comparator_gross_avoided_tCO2e_year':b.physically_consistent_gross_reduction_tCO2e.mean(),
         'gas_comparator_gross_avoided_tCO2e_year':g.physically_consistent_gross_reduction_tCO2e.mean(),
         'unserved_MWh_yr':dispatch.unserved_MWh.mean()})
        for rate in (.05,.07,.09):
            c=base.P['renewables'];f=base.P['finance'];genwind=mw*f['renewables_wind_CAPEX_eur_per_MW'];solar=c['solar_MW']*f['renewables_solar_CAPEX_eur_per_MW']
            for tech,capex,first_y,om_frac,degrade,ren_t,ren_p in [('wind',genwind,attrib.gross_wind_MWh.mean(),f['wind_fixed_OM_fraction'],.003,15,.10),('solar_PV',solar,attrib.gross_solar_MWh.mean(),f['solar_fixed_OM_fraction'],.005,13,.12)]:
                costs=[capex]+[capex*om_frac]*(LIFE)
                costs[ren_t]+=capex*ren_p
                gen=[0.]+[first_y*((1-degrade)**(y-1)) for y in range(1,LIFE+1)]
                w_lcoe.append({'design':tag,'technology':tech,'discount_rate':rate,'installed_MW':mw if tech=='wind' else c['solar_MW'],'LCOE_eur_MWh':pv_cash(costs,rate)/pv_cash(gen,rate)})
            for p in (25.,30.,40.,59.):
                finance.append(finance_for_case(h,sites,mw,tag,rate,p,f'flat_eur{int(p)}_sensitivity',None,R['grid_eur_per_MWh']))
            if prices is not None:
                finance.append(finance_for_case(h,sites,mw,tag,rate,prices,f'{args.price_source}_actual_complete_years_only',None,R['grid_eur_per_MWh']))
        print(tag,'done',flush=True)
    R['wind_MW']=windbase
    df=pd.DataFrame(finance);df.to_csv(OUT/'FINANCE_SCENARIOS.csv',index=False)
    pd.DataFrame(summary).to_csv(OUT/'PHYSICAL_AND_CARBON_SCENARIOS.csv',index=False)
    pd.DataFrame(w_lcoe).to_csv(OUT/'LCOE_DISCOUNT_SENSITIVITY.csv',index=False)
    metaout={'price_input':price_status,'observed_complete_years':valid_years,'price_source':args.price_source,'live_OMIE_data_downloaded':False,
      'discount_rates':[.05,.07,.09],'wind_fleet_MW_rerun':[200] if not args.all_designs else [555,300,200],
      'omitted_costs':['grid network upgrades and fees pending quotes','land, staff, aquaculture feed and insurance','uncontracted market basis and balancing','verified wind site yields','GPU power PPA and realized rental prices'],
      'sources':['https://www.omie.es/es/file-access-list?realdir=marginalpdbc','https://sede.agenciatributaria.gob.es/Sede/impuestos-especiales-medioambientales/impuesto-sobre-valor-produccion-energia-electrica.html'],
      'note':'2026 tax applied as *future constant* scenario only, not as historical 2010–2025 policy; full weather repeated as a forward-year planning proxy.'}
    (OUT/'RUN_STATUS.json').write_text(json.dumps(metaout,indent=2))
    print(df[(df.design=='regionalproxy_200MW')&(df.discount_rate_real==.07)][['price_case','annual_export_net_of_2026_tax_fee_mEUR','community_per_household_eur_yr','community_nonpower_cost_per_tCO2e_eur','net_power_cost_eur_local_MWh','total_incremental_vs_grid_plus_community_eur_per_gpu_hour']].to_string(index=False),flush=True)

if __name__=='__main__':main()
