from pathlib import Path
import numpy as np,pandas as pd,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parent;O=R/'V9_8_RESULTS';F=R/'V9_8_FIGURES';F.mkdir(exist_ok=True)
plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'font.family':'DejaVu Sans'})
def save(fig,n):
 fig.savefig(F/(n+'.png'),dpi=180,bbox_inches='tight');fig.savefig(F/(n+'.tiff'),dpi=600,bbox_inches='tight',pil_kwargs={'compression':'tiff_lzw'});plt.close(fig)
def main():
 p=pd.read_csv(O/'physical_sensitivities.csv');a=p.query('comparator=="Spanish_grid_with_matched_rooftop_PV"').set_index('case');m=(a.loc['central','avoided_tCO2e']-a.loc['no_feed','avoided_tCO2e'])/1000;eff=np.array([25,50,75,90]);vals=m-4.4982+4.4982*eff/75
 fig,ax=plt.subplots(figsize=(7.1,3.8));ax.plot(eff,vals,'o-',color='#126b76',label='Positive feeding; farm load fixed');ax.scatter([0],[0],marker='s',color='#777777',label='Fully re-dispatched no-feed case');ax.set(xlabel='Enteric methane suppression (%)',ylabel='Incremental net avoidance (ktCO₂e/year)',ylim=(0,6),xlim=(-3,100));ax.grid(axis='y',alpha=.2);ax.legend(loc='upper left',frameon=False);save(fig,'Figure_06')
 c=pd.read_csv(R/'V9_7_RESULTS/central_occupancy_sensitivity.csv').query('occupancy_case=="central" and occupancy_profile=="constant"').iloc[0].total_incremental_vs_grid_plus_community_eur_per_gpu_hour
 x=np.linspace(0,8,161);z=10*x/100*.9;g=100*np.maximum(0,(c-z)/(2+z));fixed=100*np.maximum(0,(c-z)/(2+z-c));fig,ax=plt.subplots(figsize=(7.1,4.0));ax.plot(x,g,label='Fixed annual cost (repriced or spare)',color='#126b76',lw=2);ax.plot(x,fixed,'--',label='Unchanged contractual surcharge',color='#b16830',lw=1.8);ax.axhline(100*(1/.9-1),ls=':',color='#555555',label='Same-fleet new-rental ceiling');ax.axhline(25,ls='-.',color='#999999',label='Spare service-capacity ceiling');ax.set(xlabel='End-user price uplift (%)',ylabel='Required paid-demand growth (%)',xlim=(0,8),ylim=(0,28));ax.grid(axis='y',alpha=.2);ax.legend(loc='upper center',bbox_to_anchor=(.5,-.2),ncol=2,frameon=False,fontsize=9);fig.subplots_adjust(bottom=.27);save(fig,'Figure_09')
if __name__=='__main__':main()
