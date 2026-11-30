from pathlib import Path
import numpy as np,pandas as pd,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parent; F=R/'V9_9_FIGURES';F.mkdir(exist_ok=True)
plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False})
def save(fig,n):
 for ext,dpi in [('png',180),('tiff',600)]:fig.savefig(F/f'Figure_{n:02d}.{ext}',dpi=dpi,bbox_inches='tight',**({'pil_kwargs':{'compression':'tiff_lzw'}} if ext=='tiff' else {}))
 plt.close(fig)
a=pd.read_csv(R/'V9_7_RESULTS/finance_occupancy_scenarios.csv');a=a.query('design=="regionalproxy_200MW" and discount_rate_real==.07 and occupancy_profile=="constant" and price_case.str.startswith("flat")',engine='python')
fig,ax=plt.subplots(figsize=(7.1,3.8))
for o,c in zip([.55,.7,.8,.9],['#555555','#ac7434','#4c8b69','#225d75']):
 b=a[np.isclose(a.stabilized_rental_occupancy,o)].sort_values('capture_price_gross_eur_MWh');ax.plot(b.capture_price_gross_eur_MWh,b.total_incremental_vs_grid_plus_community_eur_per_gpu_hour,'o-',label=f'{o:.0%} paid occupancy',color=c)
ax.set(xlabel='Assumed export price (€/MWh)',ylabel='Incremental cost (€/paid GPU-hour)',ylim=(0,.6));ax.set_xticks([25,30,40,59]);ax.grid(axis='y',alpha=.2);ax.legend(loc='lower center',bbox_to_anchor=(.5,1.02),ncol=2,frameon=False);fig.tight_layout();save(fig,8)
# Preserve both formula cases and distinguish the conditional service headroom ceiling.
a=pd.read_csv(R/'V9_9_RESULTS/occupancy_and_capacity_thresholds.csv');c=a.query('paid_occupancy==.9').surcharge_eur_hour.iloc[0];x=np.linspace(0,8,161);z=10*x/100*.9;g=100*np.maximum(0,(c-z)/(2+z));fixed=100*np.maximum(0,(c-z)/(2+z-c));fig,ax=plt.subplots(figsize=(7.1,4.0));ax.plot(x,g,label='Fixed annual cost (repriced or spare)',color='#126b76',lw=2);ax.plot(x,fixed,'--',label='Unchanged contractual surcharge',color='#b16830',lw=1.8);ax.axhline(100*(1/.9-1),ls=':',color='#555555',label='New-rental ceiling at 90% occupancy');ax.axhline(25,ls='-.',color='#999999',label='Spare service ceiling if 80% used');ax.set(xlabel='End-user price uplift (%)',ylabel='Required paid-demand growth (%)',xlim=(0,8),ylim=(0,28));ax.grid(axis='y',alpha=.2);ax.legend(loc='upper center',bbox_to_anchor=(.5,-.2),ncol=2,frameon=False,fontsize=9);fig.subplots_adjust(bottom=.27);save(fig,9)
