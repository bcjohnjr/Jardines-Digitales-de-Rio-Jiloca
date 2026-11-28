#!/usr/bin/env python3
"""Reproducible, source-labelled journal figures based only on shipped files."""
from pathlib import Path
import pandas as pd,numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent
OUT=ROOT  # all researcher deliverables at the flat repository root
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':13,'axes.labelsize':10,'xtick.labelsize':9,'ytick.labelsize':9,'savefig.dpi':600})
DARK='#183550';RED='#B55243';TEAL='#177C83';GOLD='#D19423';GREY='#5E6A72'
def save(fig,num):
 fig.savefig(OUT/f'Figure_{num:02d}.png',dpi=600,bbox_inches='tight',pad_inches=.19)
 fig.savefig(OUT/f'Figure_{num:02d}.tiff',dpi=600,bbox_inches='tight',pad_inches=.19,pil_kwargs={'compression':'tiff_lzw'})
 plt.close(fig)
# Fig1
s=pd.read_csv(ROOT/'sites.csv');s=s[s.role=='jiloca_site'].sort_values('it_mw')
fig,ax=plt.subplots(figsize=(8,4.7))
names=s.site_name.replace({'Torremocha-Torrelacarcel-Alba shared node':'Torremocha / Torrelacárcel / Alba'})
b=ax.barh(names,s.it_mw,color=TEAL)
ax.bar_label(b,fmt='%.2f MW',padding=3,fontsize=8)
ax.set_xlim(0,25);ax.set_xlabel('Allocated IT capacity (MW), 4.6 kW per assumed resident')
ax.set_title('Ten planning nodes: 14,097 provisional residents, 64.85 MW IT')
ax.grid(axis='x',alpha=.15);ax.set_axisbelow(True)
fig.text(.01,.01,'Source: recovered model sites.csv; population figures are working estimates, not verified census.',fontsize=8,color=GREY)
fig.subplots_adjust(left=.3,right=.91,bottom=.15)
save(fig,1)
# Fig2 observed distribution
z=pd.read_csv(ROOT/'CHE_JILOCA_WATER_TEMPERATURES_411.csv')
labels=[];groups=[]
for name,d in z.groupby(['monitoring_type','station_code'],sort=True):
 labels.append(name[1]);groups.append(d.water_temperature_c.dropna().values)
fig,ax=plt.subplots(figsize=(8,4.5));positions=np.arange(len(groups))
parts=ax.boxplot(groups,positions=positions,patch_artist=True,showfliers=True,whis=(0,100),widths=.52)
for i,p in enumerate(parts['boxes']):p.set_facecolor(TEAL if labels[i].endswith(('FQ','BIO')) else GOLD);p.set_alpha(.75)
for p in parts['medians']:p.set_color('#212121')
ax.set_xticks(positions,labels,rotation=35,ha='right')
ax.set_ylabel('Individual sampling water temperature (°C)')
ax.set_title('CHE sampled temperatures by monitoring code (2010–2025)')
ax.grid(axis='y',alpha=.19);ax.set_axisbelow(True)
fig.text(.01,.01,'n = 411 samples; sparse, unevenly timed observations, NOT daily minima/maxima or continuous monitoring.',fontsize=8,color=GREY)
fig.tight_layout(rect=(0,.06,1,1));save(fig,2)
# Fig3 annual electricity
cases={'Community-first':'COMMUNITY_FIRST','Commercial greenhouse':'COMMERCIAL_GREENHOUSE_EXPANSION'}
fig,ax=plt.subplots(figsize=(8,4.4))
for label,stem in cases.items():
 q=pd.read_csv(ROOT/(stem+'_ANNUAL_GRID_BACKUP.csv'))
 ax.plot(q.year,q.grid_import/1000,linewidth=2,marker='o',ms=2.5,label=label+' imports')
 ax.plot(q.year,q.grid_export/1000,linewidth=2,linestyle='--',label=label+' exports')
ax.set_title('Weather-driven hourly dispatch, summarized by year')
ax.set_xlabel('Year');ax.set_ylabel('Annual grid energy (GWh)')
ax.set_xticks([2010,2013,2016,2019,2022,2025]);ax.grid(alpha=.2)
ax.legend(ncol=2,loc='upper center',fontsize=8)
fig.text(.01,.01,'Source: weather_hourly_ALL_sites.csv.gz and integrated model; planned 200 MW interconnection is unapproved.',fontsize=8,color=GREY)
fig.tight_layout(rect=(0,.06,1,1));save(fig,3)
# Fig4 seaweed sensitivity
x=pd.read_csv(ROOT/'ASPARAGOPSIS_EFFICACY_FULL_DISPATCH_SENSITIVITY.csv')
fig,ax=plt.subplots(figsize=(8,4.3))
c=[GREY if v==0 else TEAL for v in x.efficacy]
bar=ax.bar(range(len(x)),x.net_selected_boundary_avoided_tCO2e_per_year/1000,color=c,width=.58)
ax.bar_label(bar,labels=[f'{v/1000:.1f}' for v in x.net_selected_boundary_avoided_tCO2e_per_year],padding=4,fontsize=9)
ax.set_ylim(243,252);ax.set_xticks(range(len(x)),['No seaweed' if v==0 else f'{int(v*100)}% efficacy' for v in x.efficacy]);ax.set_ylabel('Selected-sector net avoided (ktCO₂e/year)')
ax.set_title('Asparagopsis cattle-feed sensitivity: with/without cultivation')
ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
fig.text(.01,.01,'Axis truncated at 243 kt; 2,100 assumed cattle, 105 kg CH₄/head/yr; no-feed case fully redispatched.',fontsize=8,color=GREY)
fig.tight_layout(rect=(0,.055,1,1));save(fig,4)
# Fig5 thermal
u=pd.read_json(ROOT/'SUMMARY_16YEAR_CONDITIONAL.json');t=[]
for item in u.to_dict(orient='records'):
 n=item['scenario'];src=pd.read_json(ROOT/(n+'_THERMAL_HEAT_BALANCE.json'),typ='series')
 t.append({'case':'Community' if n=='COMMUNITY_FIRST' else 'Commercial',
           'served':item['annual_heat_MWh_served']/1000,
           'unserved':item['annual_heat_MWh_unserved']/1000,
           'booster':src['potable_booster_electricity_MWh_per_year']/1000})
w=pd.DataFrame(t)
fig,ax=plt.subplots(figsize=(8,4.5));idx=np.arange(2)
ax.bar(idx-.16,w.served,width=.32,label='Direct heat delivered (GWh/year)',color=TEAL)
ax.bar(idx+.16,w.unserved,width=.32,label='Heat deficit (GWh/year)',color=RED)
for i,xrow in enumerate(w.itertuples()):ax.text(i-.16,xrow.served+3,f'{xrow.served:.1f}',ha='center',fontsize=9);ax.text(i+.16,xrow.unserved+3,f'{xrow.unserved:.1f}',ha='center',fontsize=9)
ax.set_xticks(idx,w.case);ax.set_ylim(0,270);ax.set_ylabel('Thermal energy (GWh/year)')
ax.set_title('Recovered direct heat cannot cover every agricultural expansion')
ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True);ax.legend(fontsize=8,loc='upper left')
fig.text(.01,.01,'Both cases add 4.12 GWh/year customer-side sanitary-water booster electricity; no central heat pump.',fontsize=8,color=GREY)
fig.tight_layout(rect=(0,.06,1,1));save(fig,5)
print('Created five figures and 600 dpi TIFFs:',OUT)
