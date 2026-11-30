"""Reproducible reporting sensitivities from the unchanged V9.16 ledgers."""
from pathlib import Path
import pandas as pd
import numpy as np
R=Path(__file__).resolve().parent
I=R/'V9_16_RESULTS'; O=R/'V9_17_RESULTS'; O.mkdir(exist_ok=True)
f=pd.read_csv(I/'integrated_finance.csv')
f=f[['technology','occupancy','commercial_net_contribution_eur_yr','adjusted_gap_eur_yr','gap_with_fibre_and_half_unpriced_nonfarm_payroll_eur_yr','surcharge_with_fibre_and_half_unpriced_nonfarm_payroll']].copy()
f['paid_hours']=34920*8760*f.occupancy
f['common_allowance_eur']=f.gap_with_fibre_and_half_unpriced_nonfarm_payroll_eur_yr-f.adjusted_gap_eur_yr
f['like_for_like_saving_eur']=f.groupby('occupancy').gap_with_fibre_and_half_unpriced_nonfarm_payroll_eur_yr.transform(lambda x:x[f.loc[x.index,'technology'].eq('discount_market')].iloc[0])-f.gap_with_fibre_and_half_unpriced_nonfarm_payroll_eur_yr
assert np.allclose(f.gap_with_fibre_and_half_unpriced_nonfarm_payroll_eur_yr/f.paid_hours,f.surcharge_with_fibre_and_half_unpriced_nonfarm_payroll)
assert np.allclose(f.common_allowance_eur, f.common_allowance_eur.iloc[0]);f.to_csv(O/'integrated_headline_finance.csv',index=False)
s=pd.read_csv(I/'salmon_brand_sensitivity.csv');s['break_even_raw_cost_eur_kg']=s.raw_production_cost_eur_kg+s.full_profit_eur/s.whole_available_kg
assert np.allclose(s.full_profit_eur,s.net_sales_eur-s.processing_opex_eur-s.processing_capital_annual_eur-s.raw_production_cost_eur_kg*s.whole_available_kg)
s.to_csv(O/'salmon_raw_cost_break_even.csv',index=False)
d=pd.read_csv(I/'farmer_transition_scenarios.csv');d['full_year_100_head_enteric_t']=100*105*27.2/1000;d['added_enteric_t_no_feed']=d.animal_days/365*105*27.2/1000
for e in [47,75]:
 d[f'added_enteric_t_after_{e}pct']=d.added_enteric_t_no_feed*(1-e/100)
 assert np.allclose(d[f'gross_methane_avoidance_{e}_t'],d.added_enteric_t_no_feed*e/100)
d['incremental_operator_additive_cost_if_new_enrolment_eur']=d.operator_additive_eur
# Enteric-only change relative to grain baseline (no cattle); not a complete farm LCA.
d.to_csv(O/'farmer_profit_enteric_tradeoff.csv',index=False)
(O/'VALIDATION_V9_17.txt').write_text(f'PASS: {len(f)} integrated finance rows, common allowance and paid-hour identities; {len(s)} salmon raw-cost break-even rows; {len(d)} farmer enteric exposures and mitigation identities.\nNo new physical simulation or observed price data. All input ledgers are unchanged.\n')
print((O/'VALIDATION_V9_17.txt').read_text())
