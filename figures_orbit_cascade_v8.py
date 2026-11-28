#!/usr/bin/env python3
"""Publication diagrams. PNG + 600 DPI JPG in flat root, from CSV source tables."""
from pathlib import Path
import pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
R=Path(__file__).resolve().parent
plt.rcParams.update({'font.size':12,'axes.titlesize':15,'figure.dpi':110,'savefig.dpi':600})

def save(fig,stem):
 fig.savefig(R/(stem+'.png'),dpi=600,bbox_inches='tight',pad_inches=.24)
 fig.savefig(R/(stem+'.jpg'),dpi=600,bbox_inches='tight',pad_inches=.24)
 plt.close(fig)

c=pd.read_csv(R/'HEAT_CASCADE_HIGH_UTILISATION_SENSITIVITY.csv');fig,ax=plt.subplots(figsize=(9.0,5.6))
x=[str(int(v))+'×' for v in c.expansion_multiple_base_conservative]
y=c.recoverable_heat_delivered_MWh_yr/1000;need=c.missing_firm_thermal_backup_MWh_yr/1000
ax.bar(x,y,label='Heat delivered from IT (GWh/year)')
ax.bar(x,need,bottom=y,label='Additional firm heat needed (GWh/year)')
ax.set_ylabel('Annual farm heat (GWh)');ax.set_xlabel('Agricultural expansion relative to conservative case')
ax.set_title('Jiloca: residual IT heat supports limited firm farm expansion',pad=18)
ax.legend(loc='upper left',fontsize=10)
for i,t in enumerate(c.itertuples()):
 ax.text(i,float((y+need).iloc[i])+3,f'{need.iloc[i]:.1f} GWh gap',ha='center',fontsize=10)
ax.set_ylim(0,float((y+need).max())*1.17)
fig.text(.1,.017,'Conditional hourly weather screening; excess heat is not equivalent to year-round firm heating.',fontsize=9)
fig.tight_layout(rect=(0,.06,1,1));save(fig,'FIG_04_HEAT_CASCADE_EXPANSION_600dpi')

s=pd.read_csv(R/'ORBITAL_THERMAL_SOLAR_LAUNCH_CARBON.csv');fig,ax=plt.subplots(figsize=(9.3,5.8));labels=['Optimistic','Central','Adverse'];x=range(3)
ax.bar([z-.2 for z in x],s.solar_array_area_m2_per_satellite/1000,width=.4,label='Solar array')
ax.bar([z+.2 for z in x],s.radiator_area_m2_per_satellite/1000,width=.4,label='Thermal radiators')
ax.set_xticks(list(x),labels);ax.set_ylabel('Area per hypothetical 175 kW module (thousand m²)')
ax.set_title('SpaceXAI Starmind: physically required solar and radiator area',pad=18)
ax.legend(loc='upper left',fontsize=11)
for v,lab in zip(x,s.rocket_CO2_t_per_year_screen):
 ax.text(v,max(s.solar_array_area_m2_per_satellite.iloc[v],s.radiator_area_m2_per_satellite.iloc[v])/1000+.1,
         f'{lab/1000:.1f} kt CO₂/y\nlaunch screen',ha='center',fontsize=10)
ax.set_ylim(0,max(s.solar_array_area_m2_per_satellite.max(),s.radiator_area_m2_per_satellite.max())/1000*1.32)
fig.text(.1,.016,'Areas, launch emissions and costs are assumptions; no operating Starmind modules have been verified.',fontsize=9)
fig.tight_layout(rect=(0,.07,1,1));save(fig,'FIG_05_ORBITAL_SOLAR_RADIATORS_600dpi')
print('Figures generated, PNG+JPG at 600 dpi')
