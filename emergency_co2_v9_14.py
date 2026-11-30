"""Finite biogas store, emergency heat, and light-matched CO2 recovery screen.
Invoked by integrated_agriculture_v9_14.py --emergency. No crop yield, removal or carbon credit assumed.
"""
import numpy as np,pandas as pd, math
from numba import njit
@njit
def dispatch(gap,production,capacity,boiler,eff):
    n=len(gap); a=np.zeros((5,n)); soc=0.0
    for i in range(n):
        soc+=production[i]
        fuel=min(gap[i]/eff,boiler/eff,soc)
        soc-=fuel; spill=max(0.,soc-capacity);soc-=spill
        a[0,i]=fuel*eff;a[1,i]=fuel;a[2,i]=max(0.,gap[i]-fuel*eff);a[3,i]=soc;a[4,i]=spill
    return a

def screen(s,dt,w,profiles,heat_dispatch,settings,p,feed,root,out):
    # Worst yearly electrical-backup gas requirement among the new five portfolios and four cases; retained in reserve.
    paths=list(out.glob('expanded_*_annual_dispatch.csv'))+list(out.glob('*/expanded_*_annual_dispatch.csv'))
    electric_reserve=max(float(pd.read_csv(x).backup_biogas_MWh_fuel.max()) for x in paths)
    annual=feed['biogas_available_MWh_fuel_yr']; thermal_budget=max(0,annual-electric_reserve)
    N=len(dt); years=dt.year.to_numpy(); local=dt.tz_convert('Europe/Madrid'); months=local.month.to_numpy(); days=len(dt)/24; h=p['heat']; ef=.9; crf=.07/(1-1.07**-25)
    rows=[];co2rows=[]; annualrows=[]
    # Local tanks allocated by IT share; this is a sizing scenario, not an installed gas distribution network.
    for case,gha,ras,st,hf,storage in [('heat_max_reference',20,24,0,1,6),('heat_max_cold_3K',20,24,3,1,6),('heat_max_70pct_heat',20,24,0,.7,6),('heat_max_compound',20,24,3,.7,6),('balanced_cold_3K',40,12,3,1,6),('starter_cold_3K',20,6,3,1,6),('extended_cold_3K',20,30,3,1,24),('larger_50ha_18ha',50,18,0,1,6),('larger_60ha_24ha',60,24,0,1,6)]:
        # 30-day gas store sized to net annual methane stream, initially empty in 2010. Hourly gas inflow has no interannual negative borrowing.
        for tankdays in (7,30,90):
            aggregate=np.zeros((7,N));boiler_total=0.;peak_sum=0.; site_short=0.; annual_co2_demand=0.;ras_co2_match=0.;flue_co2_match=0.
            for i,(row,prof) in enumerate(zip(s.itertuples(),profiles)):
                fixed,gh,led,ret,fish,fish_aux,temp=prof; share=row.it_mw/s.it_mw.sum(); ga=gha*10000*share; ra=ras*10000*share
                g=(gh+st*settings['day_U_W_m2K'])*ga/1e6; fi=(fish+st*settings['ras_temp_W_m2K'])*ra/1e6; fx=fixed+st*row.population_working_estimate/h['household_residents']*h['household_space_heat_UA_kW_per_K']/1000
                avail=np.full(N,row.it_mw*.84*.88*hf); t=heat_dispatch(fx,g,fi,avail,row.it_mw*.84*.88*storage,.95,.001)
                gap=np.maximum(0,fx-t[0])+np.maximum(0,g-t[1])+np.maximum(0,fi-t[2]); gap[gap<1e-8]=0.; boiler=row.it_mw*(.65 if tankdays<90 else 1.0); boiler_total+=boiler; peak_sum+=gap.max()
                prod=np.zeros(N)
                for y in np.unique(years):
                    mask=years==y;prod[mask]=thermal_budget*share/mask.sum()
                cap=thermal_budget*share*tankdays/365.; z=dispatch(gap,prod,cap,boiler,ef)
                assert abs(prod.sum()-z[1].sum()-z[4].sum()-z[3,-1])<1e-5
                assert np.max(np.abs(gap-z[0]-z[2]))<1e-8
                # Conservative no dosing while hot/ventilating; LED-light hours qualify if photosynthetically lit.
                light=(w[i][1]>50)|(led>5); dose=ga*.005/1000*light*(temp<20) # tonnes per hour
                # RAS respirational CO2 generation: 0.5 kg/kg feed, mixed-air recovery 30%, no storage; species-specific field measurement needed.
                feedkg=ra*(.45*12*1.6+.55*18*1.5); ras_raw=feedkg*.5/1000/8766
                ras_match=np.minimum(dose,ras_raw*.30); flue_available=z[1]*(1.96/9.94)*(1/.60)*.80 # t/MWh: methane + native biogas CO2, 60% CH4; 80% conditioned delivery
                flue_match=np.minimum(np.maximum(0,dose-ras_match),flue_available)
                aggregate[0]+=gap;aggregate[1]+=z[0];aggregate[2]+=z[1];aggregate[3]+=z[2];aggregate[4]+=dose;aggregate[5]+=ras_match;aggregate[6]+=flue_match
            annual_mwh=aggregate[2].sum()/16;annual_demand=aggregate[4].sum()/16;rasmatched=aggregate[5].sum()/16;fluematched=aggregate[6].sum()/16
            gasstore=thermal_budget*tankdays/365; capex_boiler=boiler_total*1000*180; capex_store=gasstore*1000*30; anncost=(capex_boiler+capex_store)*(crf+.025)+annual_mwh*5
            rows.append(dict(case=case,greenhouse_ha=gha,ras_ha=ras,storage_heat_hours=storage,gas_storage_days=tankdays,annual_gas_MWh_fuel=annual,electric_backup_gas_reserved_MWh_fuel=electric_reserve,thermal_gas_supply_MWh_fuel_yr=thermal_budget,gas_storage_MWh_fuel=gasstore,boiler_MW_th=boiler_total,peak_shortfall_MW_th=aggregate[0].max(),peak_residual_MW_th=aggregate[3].max(),raw_gas_storage_m3_at_60pct_CH4=gasstore*1000/(9.94*.60),heat_shortfall_before_MWh_16yr=aggregate[0].sum(),biogas_heat_MWh_16yr=aggregate[1].sum(),heat_shortfall_after_MWh_16yr=aggregate[3].sum(),worst_year_heat_shortfall_after_MWh=max(aggregate[3,years==y].sum() for y in np.unique(years)),fuel_used_MWh_yr=annual_mwh,additional_lifecycle_tCO2e_yr=annual_mwh*p['backup_fuels']['biogas_lifecycle_tCO2e_per_MWh_fuel_excluding_leak'],illustrative_boiler_storage_annual_cost_eur=anncost,increment_eur_paid_GPU_hour_90pct=anncost/(34920*8760*.9)))
            for y in np.unique(years):
                k=years==y;annualrows.append(dict(case=case,gas_storage_days=tankdays,year=y,shortfall_MWh=aggregate[0,k].sum(),biogas_heat_MWh=aggregate[1,k].sum(),fuel_used_MWh=aggregate[2,k].sum(),residual_MWh=aggregate[3,k].sum(),co2_demand_t=aggregate[4,k].sum(),ras_CO2_used_t=aggregate[5,k].sum(),flue_CO2_used_t=aggregate[6,k].sum()))
            # Dilute offgas: concentration-dependent fan energy per kg of incremental CO2 (not total CO2 in ambient carrier).
            for ppm in (800,1500,3000,10000):
                delta=(ppm-420)*1e-6; flow=rasmatched*1000/(1.84*delta); energy=flow*500/(.60*3.6e6)/1000 # MWh/year
                for price in (100,200,300):
                    # Installation, treatment and safety O&M assumptions. Excludes purification/pressurization, conditioned-air heat/moisture penalty.
                    cost=500000*(crf+.05)+energy*114+rasmatched*20; value=(rasmatched+fluematched)*price
                    co2rows.append(dict(case=case,gas_storage_days=tankdays,gas_CO2_ppm=ppm,incremental_CO2_t_yr=rasmatched,boiler_CO2_matched_t_yr=fluematched,potential_CO2_demand_t_yr=annual_demand,carrier_m3_yr=flow,fan_MWh_yr=energy,assumed_displaced_purchased_CO2_eur_t=price,illustrative_RAS_capture_cost_eur_yr=cost,conditional_gross_avoided_CO2_purchase_eur_yr=value,conditional_margin_before_flue_treatment_eur_yr=value-cost,minimum_target_900ppm_possible=ppm>900,credit_in_finance_eur_yr=0))
    df=pd.DataFrame(rows);df.to_csv(out/'biogas_emergency_heat.csv',index=False);pd.DataFrame(annualrows).to_csv(out/'biogas_emergency_annual.csv',index=False);pd.DataFrame(co2rows).to_csv(out/'co2_reuse_economics.csv',index=False)
    print(df.query('gas_storage_days==30')[['case','thermal_gas_supply_MWh_fuel_yr','heat_shortfall_before_MWh_16yr','biogas_heat_MWh_16yr','heat_shortfall_after_MWh_16yr']].to_string(index=False),flush=True)
