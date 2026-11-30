#!/usr/bin/env python3
"""Independent checks of the V9.2 attribution identity and component scope."""
from pathlib import Path
import pandas as pd,numpy as np
R=Path(__file__).resolve().parent/'V9_RESULTS'
a=pd.read_csv(R/'V9_2_IT_COMMUNITY_CARBON_ANNUAL.csv')
b=pd.read_csv(R/'V9_2_IT_COMMUNITY_CARBON_SUMMARY.csv')
c=pd.read_csv(R/'V9_2_RURAL_CARBON_COMPONENTS_ANNUAL.csv')
assert len(a)==128 and len(b)==8 and len(c)==64
assert a.groupby(['case','wind_case','comparator']).size().eq(16).all()
assert a.IT_share_of_site_electricity.between(0,1).all()
assert ((a.IT_net_avoided_tCO2e+a.rural_net_avoided_tCO2e-a.combined_net_avoided_tCO2e).abs().max()<1e-5)
assert ((a.IT_reference_tCO2e+a.rural_sectors_gross_avoided_tCO2e-a.combined_reference_tCO2e).abs().max()<1e-5)
assert ((a.IT_allocated_project_tCO2e+a.rural_project_total_tCO2e-a.combined_project_tCO2e).abs().max()<1e-5)
assert ((a.combined_reference_tCO2e-a.combined_project_tCO2e-a.combined_net_avoided_tCO2e).abs().max()<1e-5)
assert a.exclude_export_credit.all()
q=b[(b.case=='community_first')&(b.wind_case=='unadjusted_ERA5')]
g=q[q.comparator=='Mora_gas_SOFC_with_rooftop_PV'].iloc[0]
s=q[q.comparator=='Spanish_grid_with_matched_rooftop_PV'].iloc[0]
assert np.isclose(g.combined_net_avoided_tCO2e_yr,250149.92719853,atol=.01)
assert np.isclose(s.combined_net_avoided_tCO2e_yr,63473.210592016,atol=.01)
assert np.isclose(g.rural_net_avoided_tCO2e_yr,s.rural_net_avoided_tCO2e_yr,atol=.001)
print('PASS: V9.2 128 year-by-comparator entries; IT/rural+project+reference identities; baseline reconciliation')
