#!/usr/bin/env python3
"""Rebuild Figure 4 (IT/community component decomposition) from V9.2 CSV."""
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent
P=ROOT/'V9_RESULTS'/'V9_2_IT_COMMUNITY_CARBON_SUMMARY.csv'
q=pd.read_csv(P)
q=q[(q.case=='community_first')&(q.wind_case=='unadjusted_ERA5')]
g=q[q.comparator=='Mora_gas_SOFC_with_rooftop_PV'].iloc[0]
r=q[q.comparator=='Spanish_grid_with_matched_rooftop_PV'].iloc[0]
out=ROOT/'FIGURES';out.mkdir(exist_ok=True)
fig,ax=plt.subplots(figsize=(9,5.3));fig.patch.set_facecolor('white')
xx=np.arange(2)
it=np.array([g.IT_net_avoided_tCO2e_yr,r.IT_net_avoided_tCO2e_yr])/1000
community=np.array([g.rural_net_avoided_tCO2e_yr,r.rural_net_avoided_tCO2e_yr])/1000
ax.bar(xx,it,width=.55,color='#315C77',label='IT — net avoided (allocated)',zorder=3)
ax.bar(xx,community,bottom=it,width=.55,color='#5C9B72',label='Community & agriculture — net avoided (allocated)',zorder=3)
for i in range(2):
 total=it[i]+community[i]
 ax.text(i,total+7,f'{total:.1f} ktCO₂e/year total',ha='center',va='bottom',fontsize=11,fontweight='bold',color='#233746')
 ax.text(i,it[i]/2,f'{it[i]:.1f}',ha='center',va='center',fontsize=11,fontweight='bold',color='white')
 ax.text(i,it[i]+community[i]/2,f'{community[i]:.1f}',ha='center',va='center',fontsize=11,fontweight='bold',color='white')
ax.set_xticks(xx,labels=['Matched gas-SOFC IT\n+ incumbent rural services','Matched Spanish grid IT\n+ incumbent rural services'])
ax.set_ylim(0,285);ax.set_ylabel('Net avoided emissions, ktCO₂e per year')
ax.spines[['top','right']].set_visible(False);ax.yaxis.grid(True,alpha=.16);ax.set_axisbelow(True)
ax.legend(loc='upper right',frameon=False,fontsize=9)
fig.text(.1,.03,'2010–2025 mean • 0.139 tCO₂e/MWh grid scenario • proportional electrical-load attribution\nThese are components of the same combined benefit, not additional credits.',fontsize=9,color='#4A5D67')
fig.subplots_adjust(left=.12,right=.96,top=.92,bottom=.22)
fig.savefig(out/'Figure_04_IT_Community_Attribution.png',dpi=180,facecolor='white')
fig.savefig(out/'Figure_04_IT_Community_Attribution.tiff',dpi=600,facecolor='white',pil_kwargs={'compression':'tiff_lzw'})
plt.close(fig)
print('PASS: V9.2 Figure 4 from source CSV')
