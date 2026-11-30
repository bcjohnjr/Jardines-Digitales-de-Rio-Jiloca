from pathlib import Path
import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
M=Path(__file__).resolve().parent; O=M/'V9_6_RESULTS'; F=M/'V9_6_FIGURES';F.mkdir(exist_ok=True)
C=pd.read_csv(M/'V9_4_ECONOMICS/regionalproxy_200MW_COMPARATOR_CARBON.csv'); A=pd.read_csv(O/'central_carbon_allocation.csv'); Q=pd.read_csv(M/'V9_4_ECONOMICS/FINANCE_SCENARIOS.csv'); B=Q.query('discount_rate_real==.07 and design=="regionalproxy_200MW"').sort_values('capture_price_gross_eur_MWh'); H=pd.read_csv(O/'provider_end_user_demand_thresholds.csv'); rural=A.rural_net.mean()/1000
plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':120,'savefig.dpi':600})
colors=['#225d75','#568e69','#ad8a43','#b9bec5']
def save(fig,n):
 f=F/f'Figure_{n:02d}.tiff'; fig.savefig(f,dpi=600,bbox_inches='tight',pil_kwargs={'compression':'tiff_lzw'}); fig.savefig(F/f'Figure_{n:02d}.png',dpi=180,bbox_inches='tight');plt.close(fig);return F/f'Figure_{n:02d}.png'
# central dispatch figure
fig,ax=plt.subplots(figsize=(7,3.8)); a=pd.read_csv(M/'V9_4_ECONOMICS/PHYSICAL_AND_CARBON_SCENARIOS.csv').query('design=="regionalproxy_200MW"').iloc[0]; vals=[a.wind_MW*a.wind_CF*8766/1000,a.PV_MW*a.solar_CF*8766/1000,a.grid_import_GWh_year,a.grid_export_GWh_year,a.curtailment_GWh_year]; lab=['Wind','Solar PV','Grid imports','Potential exports','Curtailment']; ax.barh(lab,vals,color=[colors[0],colors[1],colors[2],colors[0],colors[3]]);ax.invert_yaxis();ax.set_xlabel('Annual electricity (GWh)');ax.set_xlim(0,930); [ax.text(v+10,i,f'{v:.1f}',va='center') for i,v in enumerate(vals)];fig.tight_layout();save(fig,2)
fig,ax=plt.subplots(figsize=(7,3.3)); g=C[np.isclose(C.grid_factor_tCO2e_per_MWh,.139)].groupby("comparator").mean(numeric_only=True); vals=[g.gross_project_tCO2e.iloc[0]/1000,g.loc["Spanish_grid_with_matched_rooftop_PV","comparator_annual_reference_tCO2e"]/1000,g.loc["Mora_gas_SOFC_with_rooftop_PV","comparator_annual_reference_tCO2e"]/1000]; ax.barh(['Project inventory','Matched grid + rural','Matched gas + rural'],vals,color=colors[:3]);ax.invert_yaxis();ax.set_xlabel('Annual emissions (ktCO₂e)');ax.set_xlim(0,350); [ax.text(v+4,i,f'{v:.1f}',va='center') for i,v in enumerate(vals)];fig.tight_layout();save(fig,3)
fig,ax=plt.subplots(figsize=(7,3.6)); g=A.groupby("comparator").IT_net.mean()/1000;vals=[g.loc["Spanish_grid_with_matched_rooftop_PV"],g.loc["Mora_gas_SOFC_with_rooftop_PV"]]; ax.barh(['Matched grid','Matched gas'],vals,color=colors[0],label='IT allocation');ax.barh(['Matched grid','Matched gas'],[rural]*2,left=vals,color=colors[1],label='Rural allocation');ax.set_xlim(0,285);ax.set_xlabel('Net avoided emissions (ktCO₂e/year)');ax.legend(loc='lower center',bbox_to_anchor=(.5,1.02),ncol=2,frameon=False);fig.tight_layout();save(fig,4)
fig,ax=plt.subplots(figsize=(7,3.6));
for j,(name,lbl) in enumerate([('Spanish_grid_with_matched_rooftop_PV','Matched grid'),('Mora_gas_SOFC_with_rooftop_PV','Matched gas')]):
 a=C[C.comparator.eq(name)].groupby('grid_factor_tCO2e_per_MWh').physically_consistent_gross_reduction_tCO2e.mean()/1000;ax.plot(a.index,a.values,'o-',label=lbl,color=colors[j]);
ax.set_xlabel('Assumed grid factor (tCO₂e/MWh)');ax.set_ylabel('Net avoided (ktCO₂e/year)');ax.set_ylim(0,290);ax.legend(loc='lower center',bbox_to_anchor=(.5,1.02),ncol=2,frameon=False);fig.tight_layout();save(fig,5)
fig,ax=plt.subplots(figsize=(7,3.6)); x=B.capture_price_gross_eur_MWh;ax.bar(x.astype(int).astype(str),B.nonpower_community_eur_GPUh if 'nonpower_community_eur_GPUh' in B else B.nonpower_community_eur_per_gpu_hour,color=colors[1],label='Non-power community');ax.bar(x.astype(int).astype(str),B.self_build_minus_grid_power_eur_per_gpu_hour,bottom=B.nonpower_community_eur_per_gpu_hour,color=colors[0],label='Power cost difference');ax.set_xlabel('Assumed export price (€/MWh)');ax.set_ylabel('Incremental cost (€/GPU-hour)');ax.set_ylim(0,.6);ax.legend(loc='lower center',bbox_to_anchor=(.5,1.02),ncol=2,frameon=False);fig.tight_layout();save(fig,8)
fig,ax=plt.subplots(figsize=(7,3.6));
for j,k in enumerate([.5,.9,1]):
 h=H.query('end_user_revenue_per_GPUh==10 and new_hour_margin_before_surcharge==2 and net_price_capture==@k');ax.plot(h.end_user_price_uplift_pct,h.required_paid_demand_growth_pct,'o-',label=f'{k:.0%} net price capture',color=colors[j]);
ax.set_xlabel('End-user service price uplift (%)');ax.set_ylabel('Required paid-demand growth (%)');ax.set_ylim(bottom=0);ax.legend(loc='lower center',bbox_to_anchor=(.5,1.02),ncol=3,frameon=False,fontsize=9);fig.tight_layout();save(fig,9)
