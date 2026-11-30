"""Annual-equivalent portfolio finance screen; uses each portfolio's actual modelled annual dispatch ledger, not observed market prices."""
from pathlib import Path
import pandas as pd
import numpy as np
import v9_4_referee_economics as f
R=Path(__file__).resolve().parent
O=R/'V9_11_RESULTS'; O.mkdir(exist_ok=True)
def main():
    rate=.07; purchase=114.; wind=200.; battery=620.
    sites=f.base.input_sites(); racks=int(np.ceil(sites.it_mw*1000/135).sum()); slots=racks*72; assert slots==34920
    # Keep identical programme and cost scope. Additional portfolio-specific cooling CAPEX/O&M and other unpriced costs are excluded.
    community=f.community_nonpower_pv(sites,rate)[0]/f.apv(rate)
    screen=pd.read_csv(R/'V9_10_RESULTS/solar_five_portfolios_all_boundaries.csv').query('grid_factor_tCO2e_MWh==0.139 and comparator=="Spanish_grid_with_matched_rooftop_PV"').set_index('solar_MW')
    rows=[]
    for pv in (660,500,400,300,200):
        name='central' if pv==660 else f'solar_{pv}'
        path=R/('V9_8_RESULTS' if pv>=400 else 'V9_10_RESULTS')/f'{name}_annual_dispatch.csv'
        d=pd.read_csv(path); assert list(d.year)==list(range(2010,2026)); assert d.net_balance_error_MWh.abs().max()<1e-4; assert d.unserved_MWh.eq(0).all()
        load,imp,exp=d[['load','grid_import','grid_export']].mean()
        assets=f.pv_asset_cost({'wind':wind*f.F['renewables_wind_CAPEX_eur_per_MW'],'solar_PV':pv*f.F['renewables_solar_CAPEX_eur_per_MW']},battery*f.F['battery_CAPEX_eur_per_MWh'],rate)/f.apv(rate)
        for price in (25.,30.,40.,59.):
            net_exp=exp*(price*.93-.641653)
            power=assets+imp*purchase-net_exp; grid=load*purchase; power_gap=power-grid; gap=power_gap+community
            if price==30: assert np.isclose(power/load,screen.loc[pv,'power_cost_eur_MWh'],atol=1e-8)
            for occ in (.55,.70,.80,.85,.90,.95,1.):
                hours=slots*8760*occ; c=gap/hours
                rows.append(dict(solar_MW=pv,wind_MW=wind,battery_MWh=battery,discount_rate=rate,export_price_hypothetical_eur_MWh=price,grid_purchase_eur_MWh=purchase,local_load_MWh_yr=load,imports_MWh_yr=imp,exports_MWh_yr=exp,annual_equivalent_assets_eur=assets,annual_import_cost_eur=imp*purchase,annual_net_export_receipts_eur=net_exp,annual_net_power_cost_eur=power,net_power_cost_eur_MWh=power/load,grid_procurement_eur_yr=grid,power_premium_eur_yr=power_gap,power_premium_eur_MWh=power/load-purchase,community_nonpower_eur_yr=community,incremental_finance_gap_eur_yr=gap,paid_occupancy=occ,paid_gpu_hours_yr=hours,incremental_surcharge_eur_paid_GPU_hour=c,premium_pct_at_eur6=100*c/6,price_only_uplift_pct_R10_k090=100*c/9,no_uplift_growth_pct_m2=100*c/2,new_rental_headroom_pct=100*(1/occ-1),no_uplift_new_rentals_feasible=c/2<=1/occ-1))
    a=pd.DataFrame(rows); assert len(a)==140; assert np.allclose(a.incremental_surcharge_eur_paid_GPU_hour*a.paid_gpu_hours_yr,a.incremental_finance_gap_eur_yr)
    ref=a.query('solar_MW==660 and export_price_hypothetical_eur_MWh==30 and paid_occupancy==0.9').iloc[0]; assert np.isclose(ref.incremental_finance_gap_eur_yr,80199626.20395821)
    a.to_csv(O/'portfolio_finance_sensitivity.csv',index=False)
    central=a.query('export_price_hypothetical_eur_MWh==30'); summary=central.pivot(index='solar_MW',columns='paid_occupancy',values='incremental_surcharge_eur_paid_GPU_hour').add_prefix('surcharge_at_').join(central.query('paid_occupancy==0.9').set_index('solar_MW')[['local_load_MWh_yr','net_power_cost_eur_MWh','power_premium_eur_MWh','power_premium_eur_yr','community_nonpower_eur_yr','incremental_finance_gap_eur_yr']]); summary['gap_reduction_pct_vs_660']=100*(1-summary.incremental_finance_gap_eur_yr/ref.incremental_finance_gap_eur_yr); summary.to_csv(O/'portfolio_finance_base_summary.csv')
    print(summary.to_string()); print('PASS: 140 scenario rows; exact portfolio load/import/export ledgers; original five costs and 660 MW financing gap reproduced; all surcharge identities closed. No observed price substitution.')
if __name__=='__main__':main()
