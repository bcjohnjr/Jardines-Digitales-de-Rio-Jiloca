from pathlib import Path
import pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parent; O=R/'V9_7_RESULTS'; F=R/'V9_7_FIGURES';F.mkdir(exist_ok=True)
plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'savefig.dpi':600})
def save(fig,n):
    fig.savefig(F/f'Figure_{n:02d}.tiff',dpi=600,bbox_inches='tight',pil_kwargs={'compression':'tiff_lzw'});fig.savefig(F/f'Figure_{n:02d}.png',dpi=180,bbox_inches='tight');plt.close(fig)
f=pd.read_csv(O/'finance_occupancy_scenarios.csv'); b=f.query('design=="regionalproxy_200MW" and discount_rate_real==.07 and occupancy_case=="central" and occupancy_profile=="constant" and price_case.str.startswith("flat")',engine='python').sort_values('capture_price_gross_eur_MWh'); fig,ax=plt.subplots(figsize=(7,3.8)); x=b.capture_price_gross_eur_MWh.round().astype(int).astype(str); ax.bar(x,b.nonpower_community_eur_per_gpu_hour,color='#568e69',label='Non-power community');ax.bar(x,b.self_build_minus_grid_power_eur_per_gpu_hour,bottom=b.nonpower_community_eur_per_gpu_hour,color='#225d75',label='Power cost difference'); ax.set_xlabel('Assumed export price (€/MWh)');ax.set_ylabel('Incremental cost (€/paid GPU-hour)');ax.set_ylim(0,.4);ax.legend(loc='lower center',bbox_to_anchor=(.5,1.02),ncol=2,frameon=False);fig.tight_layout();save(fig,8)
h=pd.read_csv(O/'provider_end_user_demand_thresholds.csv'); fig,ax=plt.subplots(figsize=(7,4.0));
for mode,color,label in [('reserved_spare','#225d75','Spare reserved capacity'),('additional_rental','#ad8a43','Additional paid rentals')]:
 a=h.query('mode==@mode and assumed_service_capacity_use==.8 and end_user_revenue_per_baseline_paid_GPUh==10 and new_service_equivalent_margin_before_incremental_surcharge==2 and net_price_capture==.9');ax.plot(a.end_user_price_uplift_pct,a.required_paid_demand_growth_pct,'o-',label=label,color=color)
ax.axhline(100*(1/.9-1),color='#ad8a43',linestyle='--',linewidth=1,label='Additional-rental capacity ceiling');ax.set_xlabel('End-user service price uplift (%)');ax.set_ylabel('Required paid-demand growth (%)');ax.set_ylim(0,20);ax.legend(loc='lower center',bbox_to_anchor=(.5,1.02),ncol=2,frameon=False,fontsize=9);fig.tight_layout();save(fig,9)
b=pd.read_csv(O/'central_occupancy_sensitivity.csv');fig,ax=plt.subplots(figsize=(7,3.8));
for mode,c,l in [('constant','#225d75','Stabilized occupancy'),('ramp_refresh_credit','#568e69','Commissioning and refresh credits')]:
 a=b[b.occupancy_profile.eq(mode)].sort_values('stabilized_rental_occupancy');ax.plot(100*a.stabilized_rental_occupancy,a.total_incremental_vs_grid_plus_community_eur_per_gpu_hour,'o-',color=c,label=l)
ax.set_xlabel('Stabilized commercial rental occupancy (%)');ax.set_ylabel('Incremental cost (€/paid GPU-hour)');ax.set_ylim(0,.55);ax.legend(loc='lower center',bbox_to_anchor=(.5,1.02),ncol=2,frameon=False,fontsize=9);fig.tight_layout();save(fig,10)
