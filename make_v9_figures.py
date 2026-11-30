from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parent
R=ROOT/'V9_RESULTS'
OUT=ROOT/'FIGURES';OUT.mkdir(parents=True,exist_ok=True)
plt.rcParams.update({'font.size':9,'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False,'savefig.dpi':600})
def save(n):
 plt.savefig(OUT/f'Figure_{n:02d}.tiff',dpi=600,bbox_inches='tight',pad_inches=.15)
 plt.savefig(OUT/f'Figure_{n:02d}.png',dpi=190,bbox_inches='tight',pad_inches=.15)
 from PIL import Image
 with Image.open(OUT/f'Figure_{n:02d}.tiff') as t: t.save(OUT/f'Figure_{n:02d}.tmp.tiff',format='TIFF',compression='tiff_lzw',dpi=(600,600))
 (OUT/f'Figure_{n:02d}.tmp.tiff').replace(OUT/f'Figure_{n:02d}.tiff')
 plt.close()

s=pd.read_csv(R/'rack_inventory_site_resolved.csv').sort_values('it_mw')
fig,ax=plt.subplots(figsize=(8,5.3)); y=np.arange(len(s))
ax.barh(y,s.it_mw,color='#276587',height=.65)
ax.set_yticks(y,labels=s.site_name.str.replace('Torremocha-Torrelacarcel-Alba shared node','Torremocha / Torrelacárcel / Alba',regex=False))
ax.set_xlim(0,25);ax.set_xlabel('Nominal IT capacity (MW)')
for j,v in enumerate(s.it_mw):ax.text(v+.18,j,f'{v:.2f}',va='center',fontsize=8)
ax.grid(axis='x',alpha=.16)
fig.text(.70,.17,'64.846 MW total IT\n485 site-level 135-kW racks\n485 racks: 65.475 MW TDP',fontsize=9,ha='left',va='center',bbox=dict(facecolor='white',alpha=.9,edgecolor='#bbbbbb'))
fig.subplots_adjust(left=.33,right=.98,top=.96,bottom=.12);save(1)

summary=pd.read_csv(R/'V9_SCENARIO_SUMMARY.csv');k=summary[summary.case=='community_first'].sort_values('wind_case')
base=summary[(summary.case=='community_first')&(summary.wind_case=='unadjusted_ERA5')].iloc[0]
proxy=summary[(summary.case=='community_first')&(summary.wind_case=='regional_REE_2024_anchor_sensitivity')].iloc[0]
# Wind and yearly dispatch
fig,ax=plt.subplots(figsize=(8.3,4.7))
names=['ERA5 original','REE regional-CF proxy']
data=np.array([[base.wind_generation_GWh_per_year,base.grid_export_GWh_per_year,base.grid_import_GWh_per_year,172.246145],
 [proxy.wind_generation_GWh_per_year,proxy.grid_export_GWh_per_year,proxy.grid_import_GWh_per_year,503.920822]])
x=np.arange(2);w=.19
for i,(l,c) in enumerate(zip(['Wind generation','Grid export','Grid import','Curtailment'],['#277da1','#6b9f5d','#c1874b','#8788b7'])):
 ax.bar(x+(i-1.5)*w,data[:,i],width=w,color=c,label=l)
ax.set_xticks(x,labels=names);ax.set_ylabel('16-year annual mean (GWh/year)');ax.set_ylim(0,1350);ax.legend(loc='upper left',ncol=2,fontsize=8,frameon=False)
ax.grid(axis='y',alpha=.15);fig.subplots_adjust(left=.11,right=.99,top=.96,bottom=.13);save(2)

p=R/'community_first_unadjusted_ERA5_CARBON_COMPARATORS_AND_BOUNDARIES.csv';d=pd.read_csv(p);f=d[np.isclose(d.grid_factor_tCO2e_per_MWh,.139)].groupby('comparator',sort=False).agg(reference=('comparator_annual_reference_tCO2e','mean'),project=('gross_project_tCO2e','mean'),avoided=('physically_consistent_gross_reduction_tCO2e','mean')).reset_index()
f=f[f.comparator.isin(['Mora_gas_SOFC_with_rooftop_PV','Spanish_grid_with_matched_rooftop_PV'])]
f=f.set_index('comparator').loc[['Mora_gas_SOFC_with_rooftop_PV','Spanish_grid_with_matched_rooftop_PV']].reset_index()
fig,ax=plt.subplots(figsize=(7.8,4.7));x=np.arange(2)
ax.bar(x-.16,f.reference/1000,width=.31,label='Reference: computing + other selected sectors',color='#8a969d')
ax.bar(x+.16,f.project/1000,width=.31,label='Integrated project (gross lifecycle)',color='#287e9d')
ax.set_xticks(x,labels=['DC Malpica AI: gas SOFC','Spanish grid, matched rooftop PV'])
ax.set_ylabel('Selected-sector emissions (ktCO₂e/year)');ax.set_ylim(0,350)
ax.legend(loc='upper right',fontsize=8,frameon=False);ax.grid(axis='y',alpha=.18)
for i,r in f.iterrows():ax.text(i,(r.reference/1000)+9,f'{r.avoided/r.reference:.1%} avoided',ha='center',fontsize=9,weight='medium')
fig.subplots_adjust(left=.12,right=.99,top=.96,bottom=.14);save(3)

# sensitivity carbon grid factor + baseline wind
p0=pd.read_csv(R/'community_first_unadjusted_ERA5_CARBON_COMPARATORS_AND_BOUNDARIES.csv')
p1=pd.read_csv(R/'community_first_regional_REE_2024_anchor_sensitivity_CARBON_COMPARATORS_AND_BOUNDARIES.csv')
fig,ax=plt.subplots(figsize=(8.2,4.7))
styles=[('unadjusted gas',p0,'Mora_gas_SOFC_with_rooftop_PV','#b06539','-'),('unadjusted grid',p0,'Spanish_grid_with_matched_rooftop_PV','#216899','-'),('regional proxy grid',p1,'Spanish_grid_with_matched_rooftop_PV','#216899','--')]
for label,frame,ref,c,ls in styles:
 z=frame[frame.comparator==ref].groupby('grid_factor_tCO2e_per_MWh').physically_consistent_gross_reduction_tCO2e.mean()/1000
 ax.plot(z.index,z.values,marker='o',label=label,color=c,linestyle=ls,linewidth=2)
ax.axhline(0,color='#666',linewidth=.8)
ax.set_xlabel('Assumed grid factor (tCO₂e/MWh)');ax.set_ylabel('Conditional net avoided (ktCO₂e/year)')
ax.legend(loc='center right',bbox_to_anchor=(.98,.64),frameon=False,fontsize=8);ax.grid(alpha=.18)
fig.subplots_adjust(left=.13,right=.99,top=.96,bottom=.16);save(4)

# Full counterfactual seaweed scale zero baseline
sea=pd.read_csv(ROOT/'ASPARAGOPSIS_EFFICACY_FULL_DISPATCH_SENSITIVITY.csv');no=float(sea[sea.efficacy==0].net_selected_boundary_avoided_tCO2e_per_year.iloc[0]);sea['increment']=sea.net_selected_boundary_avoided_tCO2e_per_year-no
fig,ax=plt.subplots(figsize=(7.8,4.4));xx=np.arange(len(sea))
ax.bar(xx,sea.increment/1000,color='#527b5a',width=.65)
ax.set_ylim(0,max(sea.increment/1000)*1.25)
ax.set_xticks(xx,labels=['No feed','25%','50%','75%','90%'])
ax.set_xlabel('Assumed efficacy when feed is used');ax.set_ylabel('Additional net avoided relative to no-feed (ktCO₂e/year)')
ax.grid(axis='y',alpha=.16);fig.subplots_adjust(left=.16,right=.99,top=.97,bottom=.18);save(5)

# Supplemental: heat deficit
fig,ax=plt.subplots(figsize=(7.5,4.3)); y=np.arange(2)
for i,row in summary[summary.wind_case=='unadjusted_ERA5'].iterrows():pass
values=[base.thermal_heat_served_GWh_per_year,summary[(summary.case=='commercial_greenhouse_expansion')&(summary.wind_case=='unadjusted_ERA5')].iloc[0].thermal_heat_served_GWh_per_year]
short=[base.thermal_heat_unserved_GWh_per_year,summary[(summary.case=='commercial_greenhouse_expansion')&(summary.wind_case=='unadjusted_ERA5')].iloc[0].thermal_heat_unserved_GWh_per_year]
ax.barh(y,values,color='#278397',label='Served heat');ax.barh(y,short,left=values,color='#c88a50',label='Heat shortfall')
ax.set_yticks(y,labels=['Community-first','Commercial expansion']);ax.set_xlabel('Annual heat services (GWh/year)');ax.invert_yaxis();ax.legend(loc='lower right',frameon=False)
fig.subplots_adjust(left=.26,right=.98,top=.95,bottom=.18);save(6)

print('FIGURES WRITTEN',len(list(OUT.glob('*.tiff'))))
