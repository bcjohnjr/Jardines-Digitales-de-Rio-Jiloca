#!/usr/bin/env python3
"""Flat-root verification of modeled zero routine cooling-water and annual NET-local supply.

Reads saved 16-year model outputs; writes checkable annual and summary CSV/JSON.
No external dependency; no login; no invented site-level measurements.
"""
from pathlib import Path
import csv, json
ROOT=Path(__file__).resolve().parent

def readcsv(p):
    with (ROOT/p).open(encoding='utf-8-sig',newline='') as h: return list(csv.DictReader(h))
def writecsv(p, rows):
    with (ROOT/p).open('w',newline='',encoding='utf-8') as h:
        w=csv.DictWriter(h,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def run():
    cfg=json.loads((ROOT/'water_and_net_claims.json').read_text(encoding='utf-8'))
    water=cfg['data_centre_cooling_boundary']
    assert water['routine_cooling_water_consumption_m3_per_year_assumed']==0.0
    assert water['routine_cooling_water_withdrawal_m3_per_year_assumed']==0.0
    assert water['total_EU_W_IN_m3_per_year'] is None
    summary=[]; annual=[]
    for case in ('COMMUNITY_FIRST','COMMERCIAL_GREENHOUSE_EXPANSION'):
        ys=readcsv(case+'_ANNUAL_GRID_BACKUP.csv')
        assert len(ys)==16 and [int(x['year']) for x in ys]==list(range(2010,2026))
        for r in ys:
            y=int(r['year']); imp=float(r['grid_import']); exp=float(r['grid_export'])
            gen=float(r['generation']); load=float(r['load'])
            cur=float(r['curtailment']);unserved=float(r['unserved_MWh'])
            assert min(imp,exp,gen,load,cur)>=0
            row={'scenario':case,'year':y,'modelled_local_generation_MWh':round(gen,6),
              'modelled_electric_load_MWh':round(load,6),'modelled_grid_import_MWh':round(imp,6),
              'modelled_grid_export_MWh':round(exp,6),
              'modelled_net_grid_export_MWh':round(exp-imp,6),
              'net_local_export_ge_import_this_year':bool(exp+1e-5>=imp),
              'modelled_grid_import_during_year':bool(imp>0),
              'modelled_renewable_curtailment_MWh':round(cur,6),
              'unserved_electricity_MWh':round(unserved,6),
              'data_status':'UNVERIFIED NETWORK AGGREGATE; NOT PER-SITE METERED'}
            annual.append(row)
        subset=[x for x in annual if x['scenario']==case]
        mean=lambda col:sum(float(x[col]) for x in subset)/len(subset)
        imp=mean('modelled_grid_import_MWh');exp=mean('modelled_grid_export_MWh')
        summ={'scenario':case,'IT_kW_per_resident':4.6,
            'modeled_cooling_routine_consumptive_water_m3_per_year':0.0,
            'modeled_cooling_routine_withdrawal_m3_per_year':0.0,
            'whole_data_centre_WUE_L_per_kWh':'UNKNOWN; OTHER SITE WATER AND INITIAL FILL NOT METERED',
            'community_greenhouse_aquaculture_water_scope':'SEPARATE; >0',
            'annual_avg_grid_import_GWh':round(imp/1000,3),
            'annual_avg_grid_export_GWh':round(exp/1000,3),
            'annual_avg_NET_grid_export_GWh':round((exp-imp)/1000,3),
            'years_net_grid_exporter':sum(bool(x['net_local_export_ge_import_this_year']) for x in subset),
            'years_evaluated':len(subset),
            'net_locally_powered_annual_modelled_16year_mean_condition':exp+1e-5>=imp,
            'all_16_historical_years_net_export_condition':all(x['net_local_export_ge_import_this_year'] for x in subset),
            'site_specific_locally_powered_status':'UNKNOWN (network model cannot certify individual node)',
            'grid_import_emissions_not_cancelled_by_export':True,
            'audited_claim_status':'NOT AUDITED; DESIGN SCENARIO ONLY'}
        summary.append(summ)
        discfile=ROOT/(case+'_MODELLED_DISCLOSURE.json')
        if discfile.exists():
            d=json.loads(discfile.read_text(encoding='utf-8'))
            d['data_centre_cooling_routine_consumptive_water_m3_yr_DESIGN_TARGET']=0.0
            d['data_centre_total_WUE_L_per_kWh_NOT_YET_DETERMINED']=None
            d['community_farm_water_separate_boundary']=True
            d['net_annual_local_grid_exporter_THIS_MODEL']=summ['net_locally_powered_annual_modelled_16year_mean_condition']
            d['grid_import_MWh_per_year']=round(imp,3)
            d['grid_export_MWh_per_year']=round(exp,3)
            d['net_local_electricity_scope']='NETWORK AGGREGATE / UNVERIFIED, NOT EACH NODE'
            discfile.write_text(json.dumps(d,indent=2),encoding='utf-8')
    writecsv('NET_LOCAL_ENERGY_YEARLY_AUDIT.csv',annual)
    writecsv('NET_LOCAL_ENERGY_BOUNDARY_SUMMARY.csv',summary)
    draft_path=ROOT/'AI_USER_ENVIRONMENTAL_DISCLOSURE_PROTOTYPE.json'
    if draft_path.exists():
        d=json.loads(draft_path.read_text(encoding='utf-8'))
        d['modelled_zero_routine_cooling_water_consumption_m3_yr']=0.0
        d['modelled_zero_routine_cooling_water_consumption_status']='ENGINEERING DESIGN TARGET, UNVERIFIED'
        d['data_centre_total_EU_WUE_L_per_kWh']=None
        d['whole_community_water_consumption_zero']=False
        d['net_local_electricity_annual_condition_this_model']=summary[0]['net_locally_powered_annual_modelled_16year_mean_condition']
        d['network_annual_grid_import_GWh_16year_mean']=summary[0]['annual_avg_grid_import_GWh']
        d['network_annual_grid_export_GWh_16year_mean']=summary[0]['annual_avg_grid_export_GWh']
        d['energy_label_condition']='Annual net-export criterion only; hourly grid imports/emissions still disclosed; site-level not established'
        d['public_claims_prohibited_until_audited']=['zero carbon','fossil fuel free','zero TOTAL data-centre WUE','no heat wasted','locally powered 24/7','net locally powered when model still net imports electricity']
        draft_path.write_text(json.dumps(d,indent=2),encoding='utf-8')
    (ROOT/'WATER_AND_ELECTRICITY_CLAIMS_AUDIT.json').write_text(json.dumps({'water':water,'energy_summary':summary,'research_only':True},indent=2),encoding='utf-8')
    print('[WATER] Routine evaporative cooling water target = 0 m3/year (not meter-verified); total WUE remains unknown.')
    for s in summary: print('[GRID]',s['scenario'],'imports',s['annual_avg_grid_import_GWh'],'GWh/y; exports',s['annual_avg_grid_export_GWh'],'GWh/y; net exporter=',s['net_locally_powered_annual_modelled_16year_mean_condition'])
    return summary
if __name__=='__main__':run()
