#!/usr/bin/env python3
"""V9.3 finance figures from generated CSVs; no hand-entered headline results."""
from pathlib import Path
import pandas as pd, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent
E=ROOT/'V9_3_ECONOMICS';DEST=ROOT/'V9_3_FINANCE_FIGURES';DEST.mkdir(exist_ok=True)
plt.rcParams.update({'font.size':10,'font.family':'DejaVu Sans','axes.titlesize':13,'figure.titlesize':14})
L=pd.read_csv(E/'RENEWABLE_LIFETIME_LCOE_25Y.csv'); P=pd.read_csv(E/'COMMUNITY_GPU_PREMIUM_SENSITIVITY_25Y.csv');R=pd.read_csv(E/'EXPORT_REVENUE_25YEAR_PRICE_SCENARIOS.csv')

def save(n,fig):
    fig.savefig(DEST/(f'{n}.png'),dpi=190,bbox_inches='tight',pad_inches=.16)
    fig.savefig(DEST/(f'{n}.tiff'),dpi=600,bbox_inches='tight',pad_inches=.16)
    plt.close(fig)

fig,ax=plt.subplots(figsize=(8.5,4.6))
data=L[L.technology.str.startswith(('wind_','solar_PV_','PVT_electricity_ALTERNATIVE_plus_20pct'))].copy()
order=['wind_unadjusted_ERA5','wind_regional_REE_2024_anchor_sensitivity','solar_PV_unadjusted_ERA5','PVT_electricity_ALTERNATIVE_plus_20pct_unadjusted_ERA5']
data=data.set_index('technology').loc[order]
labels=['Wind: ERA5','Wind: Aragón CF proxy','Solar PV','PVT option (+20% CAPEX)']
b=ax.barh(labels,data.LCOE_eur_per_MWh.values,color=['#395f81','#8eafbe','#d2a54e','#6ca78e'])
ax.invert_yaxis();ax.set_xlim(0,320);ax.set_xlabel('Lifetime electricity cost (2026 € / MWh, discounted)')
for br,val in zip(b,data.LCOE_eur_per_MWh.values):ax.text(val+3,br.get_y()+br.get_height()/2,f'€{val:,.0f}',va='center')
ax.axvline(59,ls='--',c='#7d5050',lw=1,label='Illustrative €59/MWh reference export price')
ax.legend(frameon=False,loc='lower right',fontsize=8)
ax.set_title('Wind resource uncertainty dominates generation economics')
fig.text(.1,.015,'PVT shown as an alternative to PV; no unverified heat credit. Assumed 9% real discount rate, 25-year life.',fontsize=8)
fig.subplots_adjust(left=.30,bottom=.18,right=.93,top=.88)
save('Figure_07_Renewable_LCOE',fig)

fig,ax=plt.subplots(figsize=(8.5,4.5))
for wc,lab,color in [('unadjusted_ERA5','ERA5 original','#385e83'),('regional_REE_2024_anchor_sensitivity','Aragón proxy (unverified)','#ac8c51')]:
 sub=P[(P.scenario=='community_first')&(P.wind_case==wc)&(P.export_allocation=='pro_rata')&(P.assumed_flat_price_mean_eur_per_MWh==59)&(P.real_export_price_escalation==0)].sort_values('utilization')
 ax.plot(sub.utilization*100,sub.required_community_GPU_premium_eur_per_GPUh,marker='o',label=lab,color=color,linewidth=2)
ax.set_ylim(0,0.8);ax.set_xlim(30,80);ax.set_xticks([35,55,75]);ax.set_ylabel('Required community surcharge (2026 € / billed GPU-hour)');ax.set_xlabel('Realized GPU utilization (%)')
ax.legend(frameon=False);ax.grid(axis='y',alpha=.25);ax.set_title('Conditional GPU premium to fund the community programme')
fig.text(.11,.02,'Pro-rata export-revenue allocation; excludes unpriced community items and base GPU capital/operations.',fontsize=8)
fig.subplots_adjust(left=.12,bottom=.20,right=.97,top=.88)
save('Figure_08_GPU_Community_Surcharge',fig)

fig,ax=plt.subplots(figsize=(8.4,4.4))
for wc,lab,color in [('unadjusted_ERA5','ERA5 original','#385e83'),('regional_REE_2024_anchor_sensitivity','Aragón proxy','#ac8c51')]:
 sub=R[(R.scenario=='community_first')&(R.wind_case==wc)&(R.real_price_change_per_year==0)].sort_values('base_market_price_eur_MWh')
 ax.plot(sub.base_market_price_eur_MWh,sub.twentyfive_year_discounted_revenue_eur/1e6,marker='s',linewidth=2,color=color,label=lab)
ax.set_xlabel('Illustrative average wholesale export price (2026 €/MWh)');ax.set_ylabel('25-year present value of grid export receipts (€ million)')
ax.set_ylim(bottom=0);ax.grid(alpha=.22);ax.legend(frameon=False);ax.set_title('Selling excess electricity: price and wind sensitivities')
fig.text(.11,.02,'25-year discounted sum; hourly capture profile and 9% real discount. Not contracted revenue.',fontsize=8)
fig.subplots_adjust(left=.12,bottom=.20,right=.97,top=.88)
save('Figure_09_Lifetime_Export_Revenue',fig)
print('Created',len(list(DEST.glob('*.tiff'))),'600-dpi figures in',DEST)
