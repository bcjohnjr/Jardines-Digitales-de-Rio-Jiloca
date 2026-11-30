#!/usr/bin/env python3
"""Reproducible Jiloca V9 comparison and carbon-boundary audit.
Requires recovered V8 hourly data and modules next to script.
Two wind cases: original ERA5 and *regional-proxy* wind speed sensitivity anchored to
REE's 2024 region-wide CF. The latter is not a validated Jiloca site forecast.
No claim is made that unapproved sites, grid connections or cattle have been measured.
"""
from __future__ import annotations
import json, math, sys, os, copy, hashlib, csv
from pathlib import Path
import numpy as np
import pandas as pd
import jiloca_circular_model as base

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'V9_RESULTS';OUT.mkdir(exist_ok=True)
REE_2024_WIND_GWH=11458.0
REE_2024_WIND_MW=5659.0
REGION_2024_WIND_CF=REE_2024_WIND_GWH*1000/(REE_2024_WIND_MW*8784)
GRID_SCENARIO_FACTORS=[0.10,0.139,0.20,0.258]


def wind_with_multiplier(sites,weather,multiplier):
    p=base.P['renewables']
    weights=(sites.it_mw/sites.it_mw.sum()).to_numpy()
    v=np.stack([w[2] for w in weather],axis=0)*p['wind_site_derate']*multiplier
    c=float(p['wind_cutin_ms']);r=float(p['wind_rated_ms']);co=float(p['wind_cutout_ms'])
    cf=np.where((v<c)|(v>=co),0.0,np.clip((v**3-c**3)/(r**3-c**3),0.0,1.0))*p['wind_available']
    return (weights[:,None]*cf).sum(axis=0)*p['wind_MW']


def aggregate_renewable_attribution(year,dates,pv,wind,dispatch):
    """Annual production LC emissions allocated using proportional source energy shares.
    Physical gross burden stays in main inventory; this is a separate consumption allocation.
    """
    r=base.P['renewables']; ys=dates.year.to_numpy()
    records=[]
    for row in dispatch.itertuples():
        mask=ys==row.year; W=float(wind[mask].sum());S=float(pv[mask].sum());G=W+S
        retained=max(0,G-row.grid_export-row.curtailment)
        # Includes storage energy used for eventual local consumption and conversion losses.
        retained=min(G,retained)
        retained_w=W*retained/G if G>0 else 0;retained_s=S*retained/G if G>0 else 0
        gross=W*r['wind_lifecycle_tCO2e_per_MWh']+S*r['solar_lifecycle_tCO2e_per_MWh']
        allocated=retained_w*r['wind_lifecycle_tCO2e_per_MWh']+retained_s*r['solar_lifecycle_tCO2e_per_MWh']
        assert 0<=allocated<=gross+1e-6
        records.append({'year':row.year,'gross_wind_MWh':W,'gross_solar_MWh':S,
             'total_renewable_MWh':G,'wind_CF':W/(r['wind_MW']*len(ys[mask])),
             'solar_CF':S/(r['solar_MW']*len(ys[mask])),
             'retained_local_generation_MWh':retained,
             'exported_MWh':row.grid_export,'curtailed_MWh':row.curtailment,
             'gross_renewable_lifecycle_tCO2e':gross,
             'allocated_local_renewable_lifecycle_tCO2e':allocated,
             'attributed_export_and_curtailment_tCO2e':gross-allocated})
    return pd.DataFrame(records)


def comparable_ledgers(sites,dates,pv,wind,dispatch,therm,feed,commercial,cool):
    orig,_,_=base.carbon_and_cost(sites,dates,pv,wind,dispatch,therm,feed,commercial,cool)
    attribution=aggregate_renewable_attribution(None,dates,pv,wind,dispatch)
    rr=base.P['renewables']; cc=base.P['carbon'];it=float(sites.it_mw.sum())
    hours_avg=len(dates)/16
    compute_load_MWh=it*rr['PUE_excluding_heatpump_and_farm_loads']*hours_avg
    roof_MWp=cc['baseline_gas_campus_roof_PV_MWp_per_IT_MW']*it
    pv_roof_MWh=pv.sum()/16 * roof_MWp/rr['solar_MW']
    # Gas reference retains the independently identified proposed campus PV system.
    gas_compute_t=(compute_load_MWh-pv_roof_MWh)/cc['SOFC_electric_efficiency_reference']*cc['SOFC_fossil_gas_tCO2e_per_MWh_fuel_including_upstream']+pv_roof_MWh*rr['solar_lifecycle_tCO2e_per_MWh']
    rows=[]
    for i,rec in enumerate(orig.itertuples(index=False)):
        year=int(orig.loc[i,'year']);d=dispatch.iloc[i]; att=attribution.iloc[i]
        ref_other=sum(float(orig.loc[i,k]) for k in [
          'petrol_avoided_gross_tCO2e','hotwater_fossil_avoided_tCO2e_assumed',
          'alfalfa_reference_fossil_avoided_tCO2e','manure_methane_avoided_tCO2e',
          'Asparagopsis_75pct_enteric_methane_avoided_tCO2e','verified_mineral_N_replacement_credit_assumed_tCO2e',
          'farmer_renewable_fuel_net_fossil_substitution_tCO2e'])
        grossproject=sum(float(orig.loc[i,c]) for c in orig.columns if c.startswith('DG_') and c.endswith(('tCO2e','tCO2e_annualized','tCO2e_excluding_leak')))
        # manual strong check: original physical total equals baseline - net avoided, but original baseline excludes reference PV LCA.
        expected=float(orig.loc[i,'gas_compute_reference_tCO2e'])+ref_other-float(orig.loc[i,'TOTAL_net_avoided_tCO2e_conditional'])
        if abs(grossproject-expected)>1e-3:raise AssertionError(('carbon ledger',year,grossproject,expected))
        assert abs(float(orig.loc[i,'gas_compute_reference_tCO2e'])-(gas_compute_t-pv_roof_MWh*rr['solar_lifecycle_tCO2e_per_MWh']))<1e-5
        for f in GRID_SCENARIO_FACTORS:
            adjusted_gross=grossproject - float(orig.loc[i,'DG_grid_tCO2e'])+d.grid_import*f
            net_local_gross=adjusted_gross-(att.gross_renewable_lifecycle_tCO2e-att.allocated_local_renewable_lifecycle_tCO2e)
            gas_ref=gas_compute_t+ref_other
            grid_ref=(compute_load_MWh-pv_roof_MWh)*f+pv_roof_MWh*rr['solar_lifecycle_tCO2e_per_MWh']+ref_other
            grid_only_ref=compute_load_MWh*f+ref_other
            for comparator,baseline in [('Mora_gas_SOFC_with_rooftop_PV',gas_ref),('Spanish_grid_with_matched_rooftop_PV',grid_ref),('Spanish_grid_without_rooftop_PV',grid_only_ref)]:
                rows.append(dict(year=year,comparator=comparator,grid_factor_tCO2e_per_MWh=f,
                        computation_IT_MW=it,comparator_compute_electricity_MWh=compute_load_MWh,
                        comparator_rooftop_PV_MWh=pv_roof_MWh if 'without' not in comparator else 0,
                        comparator_annual_reference_tCO2e=baseline,
                        other_avoided_sector_tCO2e=ref_other,
                        gross_project_tCO2e=adjusted_gross,
                        physically_consistent_gross_reduction_tCO2e=baseline-adjusted_gross,
                        physically_consistent_gross_reduction_pct=100*(baseline-adjusted_gross)/baseline if baseline>0 else None,
                        site_consumption_allocated_project_tCO2e=net_local_gross,
                        site_consumption_allocated_reduction_tCO2e=baseline-net_local_gross,
                        **{'export_credit_reduction_tCO2e_'+('CONSEQUENTIAL_SENSITIVITY'):baseline-adjusted_gross+d.grid_export*f},
                        export_MWh=d.grid_export,curtailment_MWh=d.curtailment,
                        excluded_export_and_curtailment_lifecycle_tCO2e=att.attributed_export_and_curtailment_tCO2e,
                        no_double_count_note='Gross reduction and export-credit sensitivity are ALTERNATIVE boundaries; never add site-allocated benefit to export credit'))
    return pd.DataFrame(rows),attribution,orig


def main():
    sites=base.input_sites();dates,weather=base.weather_arrays(sites)
    assert np.isclose(sites.it_mw.sum(),64.8462)
    rack_TDP_kW=135.0
    sites['racks_135kW_minimum_by_node']=np.ceil(sites.it_mw*1000/rack_TDP_kW).astype(int)
    sites['rack_total_nameplate_MW']=sites.racks_135kW_minimum_by_node*rack_TDP_kW/1000
    sites['headroom_MW']=sites.rack_total_nameplate_MW-sites.it_mw
    sites[['site_id','site_name','population_working_estimate','it_mw','racks_135kW_minimum_by_node','rack_total_nameplate_MW','headroom_MW']].to_csv(OUT/'rack_inventory_site_resolved.csv',index=False)
    pv,_=base.renewable_profiles(sites,weather)
    original_wind=wind_with_multiplier(sites,weather,1.0)
    yy=dates.year.to_numpy();is2024=yy==2024
    cf_baseline=original_wind[is2024].sum()/(base.P['renewables']['wind_MW']*is2024.sum())
    lo,hi=0.25,4.0
    for _ in range(35):
        mid=(lo+hi)/2
        cf=wind_with_multiplier(sites,weather,mid)[is2024].sum()/(base.P['renewables']['wind_MW']*is2024.sum())
        if cf<REGION_2024_WIND_CF:lo=mid
        else:hi=mid
    speed_scale=(lo+hi)/2
    proxy_wind=wind_with_multiplier(sites,weather,speed_scale)
    proxy_cf_2024=proxy_wind[is2024].sum()/(base.P['renewables']['wind_MW']*is2024.sum())
    assert abs(proxy_cf_2024-REGION_2024_WIND_CF)<1e-4
    metadata={'output_status':'REANALYSIS-BASED_SCENARIOS_NOT_SITING_ASSESSMENT',
      'wind_measured_source':'REE published 2024 Aragon wind production and installed capacity (region-wide)',
      'REE_2024_wind_generation_GWh':REE_2024_WIND_GWH,'REE_2024_wind_installed_MW':REE_2024_WIND_MW,
      'REE_2024_wind_capacity_factor':REGION_2024_WIND_CF,
      'Jiloca_uncalibrated_ERA5_2024_capacity_factor':float(cf_baseline),
      'regional_proxy_speed_factor':float(speed_scale),
      'region_anchor_case_note':'Multiplier calibrated to regional 2024 mean CF, which IS NOT a Jiloca wind-site measurement; no statistical validation of other years',
      'IT_MW':float(sites.it_mw.sum()),'required_135kW_racks_per_site_sum':int(sites.racks_135kW_minimum_by_node.sum()),
      'original_437_racks_equivalent_MW':437*0.135,
      'comparator':'DC Malpica AI 300 MW, Mora, Toledo; proposed on-site gas SOFC + rooftop solar; benchmark matched to 64.8462 MW IT, not 300 MW',
      'grid_factors_are_scenarios_tCO2e_per_MWh':GRID_SCENARIO_FACTORS}
    feed=base.annual_feedstocks(sites)
    summary=[]
    for wind_case,wind in [('unadjusted_ERA5',original_wind),('regional_REE_2024_anchor_sensitivity',proxy_wind)]:
        for commercial in [False,True]:
            case='commercial_greenhouse_expansion' if commercial else 'community_first'
            prefix=f'{case}_{wind_case}'
            print('DISPATCH',prefix,flush=True)
            load,therm,cooling_inputs=base.thermal_and_load(sites,dates,weather,commercial)
            cool,add_load=base.run_cooling(sites,dates,weather,cooling_inputs,pv_mwp=base.P['renewables']['solar_MW'])
            load=load+add_load
            d=base.network_dispatch(dates,load,pv,wind,feed)
            alt,attrib,orig=comparable_ledgers(sites,dates,pv,wind,d,therm,feed,commercial,cool)
            d.to_csv(OUT/f'{prefix}_ANNUAL_DISPATCH.csv',index=False)
            alt.to_csv(OUT/f'{prefix}_CARBON_COMPARATORS_AND_BOUNDARIES.csv',index=False)
            attrib.to_csv(OUT/f'{prefix}_WIND_PV_YIELD_ALLOCATION.csv',index=False)
            orig.to_csv(OUT/f'{prefix}_ORIGINAL_STYLE_GAS_LEDGER.csv',index=False)
            cf0=alt[(alt.comparator=='Mora_gas_SOFC_with_rooftop_PV')&(alt.grid_factor_tCO2e_per_MWh==0.139)]
            cf1=alt[(alt.comparator=='Spanish_grid_with_matched_rooftop_PV')&(alt.grid_factor_tCO2e_per_MWh==0.139)]
            summary.append({'case':case,'wind_case':wind_case,
             'grid_import_GWh_per_year':d.grid_import.mean()/1000,
             'grid_export_GWh_per_year':d.grid_export.mean()/1000,
             'wind_generation_GWh_per_year':attrib.gross_wind_MWh.mean()/1000,
             'solar_generation_GWh_per_year':attrib.gross_solar_MWh.mean()/1000,
             'wind_CF_16yr':attrib.gross_wind_MWh.sum()/(base.P['renewables']['wind_MW']*len(dates)),
             'solar_CF_16yr':attrib.gross_solar_MWh.sum()/(base.P['renewables']['solar_MW']*len(dates)),
             'gross_physical_gas_comparator_avoided_tCO2e_per_year':cf0.physically_consistent_gross_reduction_tCO2e.mean(),
             'gross_physical_grid_comparator_avoided_tCO2e_per_year':cf1.physically_consistent_gross_reduction_tCO2e.mean(),
             'gas_comparator_avoided_percent':cf0.physically_consistent_gross_reduction_pct.mean(),
             'grid_comparator_avoided_percent':cf1.physically_consistent_gross_reduction_pct.mean(),
             'local_renewable_lifecycle_allocated_tCO2e_year':attrib.allocated_local_renewable_lifecycle_tCO2e.mean(),
             'export_credit_sensitivity_gas_tCO2e_per_year':cf0.export_credit_reduction_tCO2e_CONSEQUENTIAL_SENSITIVITY.mean(),
             'thermal_heat_served_GWh_per_year':therm['useful_heat_MWh_per_year']/1000,
             'thermal_heat_unserved_GWh_per_year':therm['unserved_heat_MWh_per_year']/1000,
             'electricity_unserved_MWh_per_year':d.unserved_MWh.mean()})
    summarydf=pd.DataFrame(summary);summarydf.to_csv(OUT/'V9_SCENARIO_SUMMARY.csv',index=False)
    metadata['validation_checks']={'four_scenarios':len(summary)==4,'all_dispatch_balance_near_zero':all(abs(x['electricity_unserved_MWh_per_year'])<1e-6 for x in summary),
         'all_rack_nodes_within_135kW_nominal':bool((sites.headroom_MW>=-1e-8).all())}
    (OUT/'V9_ASSUMPTIONS_AND_STATUS.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
    print(summarydf.to_string(index=False),flush=True)
    return 0

if __name__=='__main__':raise SystemExit(main())
