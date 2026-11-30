"""Five-portfolio cost and alternative carbon boundaries; no observed price substitution."""
from pathlib import Path
import pandas as pd,numpy as np
R=Path(__file__).resolve().parent; O=R/'V9_10_RESULTS'; P=R/'V9_8_RESULTS';O.mkdir(exist_ok=True)
def main():
 phys=pd.concat([pd.read_csv(P/'physical_sensitivities.csv'),pd.read_csv(O/'additional_physical_sensitivities.csv')]);rows=[]
 anchor=29.5e6/272201000
 for case in ['central','solar_500','solar_400','solar_300','solar_200']:
  base=P if case in ['central','solar_500','solar_400'] else O
  led=pd.read_csv(base/f'{case}_carbon.csv'); dispatch=pd.read_csv(base/f'{case}_annual_dispatch.csv');orig=pd.read_csv(base/f'{case}_original_ledger.csv');cool=pd.read_csv(base/f'{case}_cooling.csv')
  gross=orig[[c for c in orig.columns if c.startswith('DG_') and c.endswith(('tCO2e','tCO2e_annualized','tCO2e_excluding_leak'))]].sum(axis=1)
  assert np.allclose(gross,orig.gas_compute_reference_tCO2e+led.query('comparator=="Spanish_grid_with_matched_rooftop_PV" and grid_factor_tCO2e_per_MWh==0.139').other_avoided_sector_tCO2e.to_numpy()-orig.TOTAL_net_avoided_tCO2e_conditional,rtol=0,atol=1e-3)
  assert len(dispatch)==16 and dispatch.net_balance_error_MWh.abs().max()<1e-4
  h=phys.query('case==@case and comparator=="Spanish_grid_with_matched_rooftop_PV"').iloc[0]; cs=cool[cool.case.eq('expanded_55C_3C_Nminus1_quiet_night')];assert len(cs)==10
  for f,label in [(anchor,'REE 2025 operational generation'),(.139,'illustrative constant factor')]:
   for cmp in ['Spanish_grid_with_matched_rooftop_PV','Mora_gas_SOFC_with_rooftop_PV']:
    g=led[led.comparator.eq(cmp)].groupby('grid_factor_tCO2e_per_MWh').mean(numeric_only=True)
    def val(k):return float(np.interp(f,g.index,g[k]))
    ref=val('comparator_annual_reference_tCO2e'); prod=val('physically_consistent_gross_reduction_tCO2e'); local=val('site_consumption_allocated_reduction_tCO2e'); export=val('export_credit_reduction_tCO2e_CONSEQUENTIAL_SENSITIVITY');
    assert np.isclose(ref-val('gross_project_tCO2e'),prod) and np.isclose(export-prod,h.export_GWh*1000*f) and local>=prod
    rows.append(dict(case=case,solar_MW=h.solar_MW,grid_factor_tCO2e_MWh=f,factor_scope=label,comparator=cmp,reference_tCO2e=ref,production_avoided_tCO2e=prod,consumption_avoided_tCO2e=local,export_credit_avoided_tCO2e=export,production_avoided_pct=100*prod/ref,consumption_avoided_pct=100*local/ref,export_credit_avoided_pct=100*export/ref,power_cost_eur_MWh=h.power_cost_eur_MWh,imports_GWh=h.grid_import_GWh,exports_GWh=h.export_GWh,curtailment_GWh=h.curtailment_GWh,unserved_MWh_16yr=h.unserved_MWh_16yr,selected_cooling_unserved_MWh_16yr=cs.cooling_unserved_MWh_16yr.sum(),conditional_cooling_CAPEX_eur=cs.conditional_CAPEX_eur.sum(),backup_biogas_lifecycle_tCO2e_yr=orig.DG_biogas_lifecycle_tCO2e_excluding_leak.mean()))
 d=pd.DataFrame(rows);d.to_csv(O/'solar_five_portfolios_all_boundaries.csv',index=False);assert len(d)==20;assert d.unserved_MWh_16yr.eq(0).all() and d.selected_cooling_unserved_MWh_16yr.eq(0).all()
 a=d.query('grid_factor_tCO2e_MWh==0.139 and comparator=="Spanish_grid_with_matched_rooftop_PV"');print(a[['solar_MW','power_cost_eur_MWh','production_avoided_tCO2e','consumption_avoided_tCO2e','export_credit_avoided_tCO2e','backup_biogas_lifecycle_tCO2e_yr']].to_string(index=False)); print('PASS: 20 comparator/factor rows; carbon closure including backup biogas; 16-year dispatch and cooling screens; export-credit identity')
if __name__=='__main__':main()
