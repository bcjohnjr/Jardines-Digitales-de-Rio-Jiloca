#!/usr/bin/env python3
import json,sys
from pathlib import Path
import pandas as pd,numpy as np
R=Path(__file__).resolve().parent; d=R/'V9_RESULTS'
a=pd.read_csv(d/'V9_SCENARIO_SUMMARY.csv')
assert len(a)==4
b=a[(a.case=='community_first')&(a.wind_case=='unadjusted_ERA5')].iloc[0]
assert np.isclose(b.gross_physical_gas_comparator_avoided_tCO2e_per_year,250149.927199,atol=.01)
assert np.isclose(b.gross_physical_grid_comparator_avoided_tCO2e_per_year,63473.210592,atol=.01)
assert abs(a.electricity_unserved_MWh_per_year).max()<1e-4
sites=pd.read_csv(d/'rack_inventory_site_resolved.csv')
assert len(sites)==10 and np.isclose(sites.it_mw.sum(),64.8462)
assert int(sites.racks_135kW_minimum_by_node.sum())==485
assert (sites.rack_total_nameplate_MW>=sites.it_mw-1e-9).all()
for case in ['community_first','commercial_greenhouse_expansion']:
 for wind in ['unadjusted_ERA5','regional_REE_2024_anchor_sensitivity']:
  stem=f'{case}_{wind}'
  disp=pd.read_csv(d/f'{stem}_ANNUAL_DISPATCH.csv')
  carbon=pd.read_csv(d/f'{stem}_CARBON_COMPARATORS_AND_BOUNDARIES.csv')
  ann=pd.read_csv(d/f'{stem}_WIND_PV_YIELD_ALLOCATION.csv')
  assert len(disp)==len(ann)==16 and len(carbon)==16*4*3
  assert abs(disp.net_balance_error_MWh).max()<1e-3
  assert abs(disp.unserved_MWh).max()<1e-3
  assert ann.allocated_local_renewable_lifecycle_tCO2e.le(ann.gross_renewable_lifecycle_tCO2e+1e-8).all()
  x=carbon.loc[(carbon.comparator=='Spanish_grid_with_matched_rooftop_PV')&(np.isclose(carbon.grid_factor_tCO2e_per_MWh,.139))]
  assert (x.physically_consistent_gross_reduction_tCO2e>0).all()
print('PASS: V9.1 four 16-year scenarios, matched gas/grid computing references, rack inventory, energy conservation, lifecycle allocation')
