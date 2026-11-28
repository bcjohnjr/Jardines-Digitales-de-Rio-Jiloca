#!/usr/bin/env python3
"""Independent counterfactual and efficacy sensitivity using the same real-weather model.
Runs a NO-SEAWEED ten-site energy re-dispatch, then compares it to feed-at-dose
cases with efficacy varied while seaweed production burdens are held fixed.
All conclusions remain prospective: feed permission, efficacy, herd size and
seaweed cultivation footprints have not been independently established.
"""
from pathlib import Path
import subprocess,sys,tempfile,shutil,json
import pandas as pd
ROOT=Path(__file__).resolve().parent
STEM='COMMUNITY_FIRST'
base=pd.read_csv(ROOT/f'{STEM}_ANNUAL_CO2e_LEDGER.csv')
base_energy=pd.read_csv(ROOT/f'{STEM}_ANNUAL_GRID_BACKUP.csv')
A=json.loads((ROOT/'assumptions.json').read_text(encoding='utf-8'))
base_effect=float(A['feed_and_biogas']['effective_methane_reduction_fraction_scenario'])
if base_effect<=0:raise ValueError('Need positive efficacy in reference run')
# For a feed-free counterfactual, rerun hourly electric dispatch and carbon;
# eliminating cultivation reduces pumping/process electricity and cradle LCA.
with tempfile.TemporaryDirectory(prefix='jiloca_no_algae_') as tmp:
    dest=Path(tmp)
    files=['jiloca_circular_model.py','cooling_hourly_resized.py','assumptions.json',
           'cooling_assumptions.json','sites.csv']
    for n in files:shutil.copy2(ROOT/n,dest/n)
    wa=ROOT/'weather_hourly_ALL_sites.csv.gz'
    try:(dest/wa.name).symlink_to(wa)
    except OSError:shutil.copy2(wa,dest/wa.name)
    aa=json.loads((dest/'assumptions.json').read_text())
    aa['feed_and_biogas']['enrolled_cattle']=0
    aa['feed_and_biogas']['effective_methane_reduction_fraction_scenario']=0.0
    (dest/'assumptions.json').write_text(json.dumps(aa,indent=2))
    proc=subprocess.run([sys.executable,'-u',str(dest/'jiloca_circular_model.py')],cwd=dest,text=True,capture_output=True,timeout=240)
    if proc.returncode:raise RuntimeError('No-feed full dispatch failed: '+proc.stdout[-2000:]+proc.stderr[-2000:])
    nofeed=pd.read_csv(dest/f'{STEM}_ANNUAL_CO2e_LEDGER.csv')
    no_energy=pd.read_csv(dest/f'{STEM}_ANNUAL_GRID_BACKUP.csv')
rows=[]
for eff in [0,.25,.5,.75,.9]:
    if eff==0:
        net=float(nofeed.TOTAL_net_avoided_tCO2e_conditional.mean())
        grid=float(no_energy.grid_import.mean())
        direct=0
        flag='No seaweed fed, no cultivation, separate full hourly rerun'
    else:
        # Same cultivation burden and dispatch at every positive efficacy;
        # direct enteric credit varies as reduction fraction (no second animal baseline).
        direct=float(base['Asparagopsis_75pct_enteric_methane_avoided_tCO2e'].mean())*eff/base_effect
        net=float((base.TOTAL_net_avoided_tCO2e_conditional-
                base.Asparagopsis_75pct_enteric_methane_avoided_tCO2e+direct).mean())
        grid=float(base_energy.grid_import.mean())
        flag='Same algae dosing and electricity; efficacy sensitivity only'
    rows.append({'efficacy':eff,'feed_status':'not fed' if eff==0 else 'fed',
         'enteric_methane_credit_tCO2e_per_year':direct,
         'net_selected_boundary_avoided_tCO2e_per_year':net,
         'grid_import_MWh_per_year':grid,
         'claim_status':flag})
pd.DataFrame(rows).to_csv(ROOT/'ASPARAGOPSIS_EFFICACY_FULL_DISPATCH_SENSITIVITY.csv',index=False,float_format='%.6f')
(ROOT/'ASPARAGOPSIS_NO_FEED_COUNTERFACTUAL_REPORT.json').write_text(json.dumps({
  'model_period':'2010-2025','reference_efficiency':base_effect,
  'with_75pct_seaweed_avoided_tCO2e_annual_mean':float(base.TOTAL_net_avoided_tCO2e_conditional.mean()),
  'without_seaweed_avoided_tCO2e_annual_mean':float(nofeed.TOTAL_net_avoided_tCO2e_conditional.mean()),
  'difference_in_net_avoided_tCO2e_annual_mean':float(base.TOTAL_net_avoided_tCO2e_conditional.mean()-nofeed.TOTAL_net_avoided_tCO2e_conditional.mean()),
  'without_seaweed_grid_import_MWh_annual_mean':float(no_energy.grid_import.mean()),
  'note':'Both actual reruns, using the same weather 2010-2025; modeled efficacy is NOT a measured livestock outcome.'},indent=2))
print('No-feed baseline and efficacy sensitivity complete')
print(pd.DataFrame(rows).to_string(index=False))
