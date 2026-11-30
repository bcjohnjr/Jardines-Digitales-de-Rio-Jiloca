#!/usr/bin/env python3
"""V9.2: transparent IT versus rural/community sector carbon attribution.

Reads the *existing* V9.1 annual production-boundary ledgers; no simulation
output is fabricated or modified. Annual rows retain each reference, the
project gross total, and a reversible bookkeeping split of emissions into
IT and non-IT uses. This is an allocation convention, NOT an independent
counterfactual proving the communities alone achieve the stated savings.

Numerical method:
- Reference computing emissions = total matched baseline - avoided baseline
  emissions from incumbent transport, heating, manure, cattle, fertilizer,
  farming and drying.
- Common electricity infrastructure emissions = V9.1 electricity imports,
  wind/PV lifecycle, stationary batteries, and dispatched backup fuels.
  Allocate these based on IT-PUE annual electricity / total project load.
- Non-shared emissions (EV/PHEV incremental manufacture, seaweed production,
  methane leak and unused biogas flare slip) belong to the rural programme.
- Net IT and net rural reductions must sum EXACTLY to the unchanged V9.1
  production-boundary avoided-emissions figure, with no export credit.

All these values are *prospective screening scenarios*, not measured local
carbon savings. Credits for food substitution and export displacement remain
EXCLUDED from the headline.
"""
from pathlib import Path
import pandas as pd
import numpy as np
import json

ROOT=Path(__file__).resolve().parent
R=ROOT/'V9_RESULTS'
CF=0.139
SCENARIOS=[('community_first','unadjusted_ERA5'),('community_first','regional_REE_2024_anchor_sensitivity'),('commercial_greenhouse_expansion','unadjusted_ERA5'),('commercial_greenhouse_expansion','regional_REE_2024_anchor_sensitivity')]
COMPARATORS=['Mora_gas_SOFC_with_rooftop_PV','Spanish_grid_with_matched_rooftop_PV']
SHARED=['DG_grid_tCO2e','DG_wind_lifecycle_tCO2e','DG_PV_lifecycle_tCO2e','DG_battery_embodied_tCO2e_annualized','DG_biodiesel_lifecycle_tCO2e','DG_biogas_lifecycle_tCO2e_excluding_leak']
RURAL_DIRECT=['DG_digester_methane_leakage_tCO2e','DG_unused_biogas_flare_CH4_slip_tCO2e','DG_EV_and_PHEV_incremental_manufacture_tCO2e','DG_seaweed_processing_emissions_tCO2e']
RURAL_GROSS=['petrol_avoided_gross_tCO2e','hotwater_fossil_avoided_tCO2e_assumed','alfalfa_reference_fossil_avoided_tCO2e','manure_methane_avoided_tCO2e','Asparagopsis_75pct_enteric_methane_avoided_tCO2e','verified_mineral_N_replacement_credit_assumed_tCO2e','farmer_renewable_fuel_net_fossil_substitution_tCO2e']


def run():
    p=json.loads((ROOT/'assumptions.json').read_text(encoding='utf-8'))
    sites=pd.read_csv(ROOT/'sites.csv')
    sites=sites.loc[sites.role.eq('jiloca_site')]
    it_mw=float(sites.it_mw.sum())
    assert np.isclose(it_mw,64.8462)
    it_energy=it_mw*float(p['renewables']['PUE_excluding_heatpump_and_farm_loads'])*8766
    outputs=[]; detail=[]
    for case,wind_case in SCENARIOS:
        prefix=f'{case}_{wind_case}'
        orig=pd.read_csv(R/f'{prefix}_ORIGINAL_STYLE_GAS_LEDGER.csv')
        cmp=pd.read_csv(R/f'{prefix}_CARBON_COMPARATORS_AND_BOUNDARIES.csv')
        d=pd.read_csv(R/f'{prefix}_ANNUAL_DISPATCH.csv')
        base=orig.merge(d[['year','load']],on='year',validate='one_to_one')
        assert len(base)==16
        assert base.year.is_unique
        for _,k in base.iterrows():
            yr=int(k.year)
            if not (k.load>it_energy):
                raise AssertionError(f'Cannot allocate IT consumption above total electrical load ({prefix} {yr})')
            frac_it=it_energy/float(k.load)
            energy_cost=sum(float(k[n]) for n in SHARED)
            rural_direct=sum(float(k[n]) for n in RURAL_DIRECT)
            rural_gross=sum(float(k[n]) for n in RURAL_GROSS)
            for name in COMPARATORS:
                x=cmp.loc[(cmp.year==yr)&(cmp.comparator==name)&np.isclose(cmp.grid_factor_tCO2e_per_MWh,CF)]
                assert len(x)==1,(prefix,yr,name)
                x=x.iloc[0]
                total_project=float(x.gross_project_tCO2e)
                if not np.isclose(total_project,energy_cost+rural_direct,atol=2e-6):
                    raise AssertionError(f'Project emissions mismatch at {prefix} {yr}: {total_project}, {energy_cost+rural_direct}')
                if not np.isclose(rural_gross,float(x.other_avoided_sector_tCO2e),atol=2e-6):
                    raise AssertionError(f'Rural reference mismatch {prefix} {yr}')
                reference_it=float(x.comparator_annual_reference_tCO2e)-rural_gross
                it_cost=energy_cost*frac_it
                rural_cost=energy_cost*(1-frac_it)+rural_direct
                net_it=reference_it-it_cost
                net_rural=rural_gross-rural_cost
                combined=net_it+net_rural
                if not np.isclose(combined,float(x.physically_consistent_gross_reduction_tCO2e),atol=1e-6):
                    raise AssertionError(f'Split fails to close {prefix} {yr}')
                if not np.isclose(it_cost+rural_cost,total_project,atol=1e-6):
                    raise AssertionError(f'Project costs fail to close {prefix} {yr}')
                outputs.append(dict(case=case,wind_case=wind_case,year=yr,comparator=name,
                    grid_factor_tCO2e_MWh=CF,IT_capacity_MW=it_mw,
                    IT_electricity_MWh_reference=it_energy,total_project_electricity_MWh=float(k.load),
                    IT_share_of_site_electricity=frac_it,
                    IT_reference_tCO2e=reference_it,
                    IT_allocated_project_tCO2e=it_cost,
                    IT_net_avoided_tCO2e=net_it,
                    rural_sectors_gross_avoided_tCO2e=rural_gross,
                    rural_allocated_shared_electricity_tCO2e=energy_cost*(1-frac_it),
                    rural_direct_project_tCO2e=rural_direct,
                    rural_project_total_tCO2e=rural_cost,
                    rural_net_avoided_tCO2e=net_rural,
                    combined_reference_tCO2e=float(x.comparator_annual_reference_tCO2e),
                    combined_project_tCO2e=total_project,
                    combined_net_avoided_tCO2e=combined,
                    combined_reduction_percent=float(x.physically_consistent_gross_reduction_pct),
                    exclude_export_credit=True,
                    methodology='Attribution of V9.1 production emissions: common energy emissions by IT-PUE electricity share; vehicle, seaweed and digester direct emissions to rural programme. Conditional assumptions, not independent causal reductions.'))
            detail.append({'case':case,'wind_case':wind_case,'year':yr,**{n:float(k[n]) for n in RURAL_GROSS},
                           'rural_gross_total_tCO2e':rural_gross, 'common_project_electricity_and_backup_tCO2e':energy_cost,
                           'rural_direct_vehicle_seaweed_digester_tCO2e':rural_direct})
    raw=pd.DataFrame(outputs)
    raw.to_csv(R/'V9_2_IT_COMMUNITY_CARBON_ANNUAL.csv',index=False,float_format='%.10f')
    summary=raw.groupby(['case','wind_case','comparator'],sort=False).agg(
        IT_reference_tCO2e_yr=('IT_reference_tCO2e','mean'),
        IT_project_allocated_tCO2e_yr=('IT_allocated_project_tCO2e','mean'),
        IT_net_avoided_tCO2e_yr=('IT_net_avoided_tCO2e','mean'),
        rural_gross_avoided_tCO2e_yr=('rural_sectors_gross_avoided_tCO2e','mean'),
        rural_project_allocated_tCO2e_yr=('rural_project_total_tCO2e','mean'),
        rural_net_avoided_tCO2e_yr=('rural_net_avoided_tCO2e','mean'),
        combined_reference_tCO2e_yr=('combined_reference_tCO2e','mean'),
        combined_project_tCO2e_yr=('combined_project_tCO2e','mean'),
        combined_net_avoided_tCO2e_yr=('combined_net_avoided_tCO2e','mean'),
        combined_reduction_percent=('combined_reduction_percent','mean'),
        IT_electricity_share=('IT_share_of_site_electricity','mean'),
    ).reset_index()
    summary.to_csv(R/'V9_2_IT_COMMUNITY_CARBON_SUMMARY.csv',index=False,float_format='%.10f')
    pd.DataFrame(detail).to_csv(R/'V9_2_RURAL_CARBON_COMPONENTS_ANNUAL.csv',index=False,float_format='%.10f')
    status={'version':'V9.2','underlying_model':'V9.1 unchanged hourly 2010–2025 output',
        'calculation':'Additional IT/community carbon accounting ATTRIBUTION, not additional abatement',
        'rural_scope':'transport, hot water, farm drying, manure, enteric methane, fertilizer and farming fuel',
        'shared_emissions_allocation':'Proportional to annual modeled electricity IT demand at PUE 1.12 / total modeled project electrical load; other direct incremental community costs allocated entirely to rural sectors',
        'credits_excluded':['exported electricity','food substitution','curtailed energy'],
        'factors_unverified':['0.139 tCO2e/MWh grid','cattle inventory and mitigation','local wind siting and grid approvals','community use and fossil baselines'],
        'rows':len(raw),'rural_breakdown_rows':len(detail),'max_annual_identity_error_tCO2e':float((raw.IT_net_avoided_tCO2e+raw.rural_net_avoided_tCO2e-raw.combined_net_avoided_tCO2e).abs().max())}
    (R/'V9_2_CARBON_ATTRIBUTION_METHOD.json').write_text(json.dumps(status,indent=2),encoding='utf-8')
    print(summary.loc[(summary.case=='community_first')&(summary.wind_case=='unadjusted_ERA5')].to_string(index=False),flush=True)
    print('PASS: 128 annual comparator allocation rows; 64 rural component rows; all identities close',flush=True)
    return summary

if __name__=='__main__':run()
