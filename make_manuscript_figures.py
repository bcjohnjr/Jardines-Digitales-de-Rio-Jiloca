#!/usr/bin/env python3
"""Optional 600-dpi draft figures. No model results are changed. Depends on matplotlib.
All files are root-relative, just like the main model. Source status is annotated.
"""
from pathlib import Path
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent

def load(name):
 with (ROOT/name).open(newline='',encoding='utf-8-sig') as f:return list(csv.DictReader(f))

c=load('COMMUNITY_CO2e_HEADLINE_16YEARS.csv')
years=[int(x['year']) for x in c]
red=[float(x['avoided_tCO2e'])/1000 for x in c]
fig,ax=plt.subplots(figsize=(11.7,6.3))
fig.subplots_adjust(left=.11,right=.97,bottom=.23,top=.88)
ax.bar(years,red)
ax.set_xlabel('Weather year')
ax.set_ylabel('Modelled avoided kt CO₂e/year')
ax.set_title('Jardines Digitales: conditional avoided emissions for selected comparator sectors')
ax.set_xticks(years)
ax.tick_params(axis='x',rotation=45)
ax.set_ylim(0,320)
fig.text(.1,.013,'Selected gas-computing + household/agricultural counterfactual only; NOT a total municipal inventory. 2010–2025 model assumptions.',fontsize=9)
fig.savefig(ROOT/'FIG_01_SELECTED_SECTOR_CO2_600dpi.png',dpi=600)
plt.close(fig)

c=load('THREE_WAY_SPANISH_GAS_GRID_SPACEXAI_COMPARISON.csv')
labels=['Jardines Digitales\n(10 liquid-cooled sites)','Spanish gas mega\n(matched IT)','Spanish grid mega\n(matched IT)','Starmind: optimistic\nUNVERIFIED','Starmind: central\nUNVERIFIED','Starmind: adverse\nUNVERIFIED']
v=[float(x['annualized_total_model_eur'])/1e9 for x in c]
fig,ax=plt.subplots(figsize=(13,7.3))
fig.subplots_adjust(left=.23,right=.97,bottom=.19,top=.88)
ax.barh(labels[::-1],v[::-1])
for j,x in enumerate(v[::-1]):ax.text(x+0.12,j,f'€{x:.2f}bn/y',va='center',fontsize=10)
ax.set_xlim(0,max(v)*1.2)
ax.set_xlabel('Modelled annualized cost, € billions/year')
ax.set_title('Computing architectures: illustrative 4-year hardware-replacement economics')
fig.text(.12,.015,'Not procurement quotes; SpaceX payload costs/compute equivalence are speculative. Ground comparison excludes some life-cycle costs.',fontsize=8)
fig.savefig(ROOT/'FIG_02_THREE_WAY_COSTS_600dpi.png',dpi=600)
plt.close(fig)

c=load('HOUSEHOLD_ANNUAL_BENEFIT.csv')
parts=[x for x in c if not x['component'].startswith('TOTAL_')]
labels={'vehicle_annual_equivalent_eur':'Vehicle access (not ownership)','vehicle_charging_eur':'Free charging','free_vegetables_eur':'Produce','free_seafood_eur':'Seafood','space_heat_eur':'Space heating','hot_water_eur':'Hot water'}
fig,ax=plt.subplots(figsize=(11.8,6.8))
fig.subplots_adjust(left=.23,right=.97,bottom=.19,top=.88)
xs=[labels[x['component']] for x in parts]
ys=[float(x['annual_eur_per_household']) for x in parts]
ax.barh(xs[::-1],ys[::-1]);ax.set_xlabel('Hypothetical annual in-kind value per qualifying household (€)')
ax.set_title('Jardines Digitales: assumed per-household community benefit')
for j,v in enumerate(ys[::-1]):ax.text(v+45,j,f'€{v:,.0f}',va='center')
ax.set_xlim(0,max(ys)*1.24)
fig.text(.1,.015,'Vehicle remains nonprofit-owned. Not cash savings, guaranteed tax treatment or market-measured avoided household bills.',fontsize=8)
fig.savefig(ROOT/'FIG_03_HOUSEHOLD_IN_KIND_VALUE_600dpi.png',dpi=600)
plt.close(fig)
print('[FIGURES] 3 optional draft figures saved at 600dpi')
