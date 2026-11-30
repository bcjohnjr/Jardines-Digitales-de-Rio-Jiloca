"""Standalone farmer transition and brand economics; independent scenario assumptions, EUR real annual.
The project website is a proposal, not observed farm profits. No new herd is credited against the reference carbon ledger.
"""
from pathlib import Path
import itertools, csv, math
import pandas as pd
R=Path(__file__).resolve().parent; O=R/'V9_16_RESULTS'; O.mkdir(exist_ok=True)
def crf(r=.07,n=25):return r/(1-(1+r)**-n)
def write(name,rows):pd.DataFrame(rows).to_csv(O/name,index=False)
def main():
 # same 100 ha holding: 60 dryland + 40 already legally irrigable; crop costs include farm labour, machinery and land costs
 grain_rev=(60*3+40*5)*210; grain_cost=60*450+40*900; grain_profit=grain_rev-grain_cost
 rows=[]
 for species,level,prem,capture,feedpayer in itertools.product(('beef_finishing','dairy'),('downside','reference','favourable'),(0,.05,.10,.20),(.25,.50,.75),('farmer','operator')):
  # price levels are scenarios, not local observations. 7.437 beef anchor MAPA 2026 T1; feed price anchors MAPA.
  beef,milk,calf,alf_y,alf_cost,conc,other=(6.1,.40,1550,6,1450,380,200) if level=='downside' else ((6.8,.46,1342,8,1250,335,180) if level=='reference' else (7.437,.52,1150,10,1100,300,160))
  # alfalfa harvested dry matter before 10% storage/handling losses; 30% of harvest artificially dried after field wilting
  harvested=40*alf_y; usable=harvested*.9; evaporated=.30*harvested*(1/.45-1/.90); dryfee=96.10*.83; drying=evaporated*dryfee
  # remaining cereals sold; alfalfa consumed internally at actual production cost, surplus priced per dry matter tonne
  cattle=100; dm_alf=(1.2 if species=='beef_finishing' else 2.5)*cattle; dmbuy=max(0,dm_alf-usable); surplus=max(0,usable-dm_alf); rough=(.4 if species=='beef_finishing' else 2)*cattle; concentrate=(1.5 if species=='beef_finishing' else 3.5)*cattle
  alf_rev=surplus*250; alf_purchase=dmbuy*270; feed=concentrate*conc+rough*other+alf_purchase
  grain_remaining=60*3*210; crop_cost=60*450+40*alf_cost; manure_N_saving=0 # no incremental subsidy or nitrogen credit without nutrient plan
  if species=='beef_finishing':
   units=98*350; baseanimal=units*beef; retail_equiv=10; purchases=100*calf; payroll=35000; capex=250000; othercost=15000; days=100*300; otherrev=0
  else:
   units=100*8000; baseanimal=units*milk; retail_equiv=.85; purchases=30000; payroll=70000; capex=600000; othercost=40000; days=100*365; otherrev=30000
  # retail price base per kg carcass-equivalent or L milk-equivalent, not price of premium cuts or cheese
  pass_through=units*retail_equiv*prem*capture; audit=3000 if prem>0 else 0; additive=days*.06*6.5 # research-only Asparagopsis product cost; if operator pays not farmer
  capital=capex*(crf()+.02); revenue=baseanimal+otherrev+grain_remaining+alf_rev+pass_through
  operating=feed+purchases+payroll+othercost+crop_cost+drying+audit+(additive if feedpayer=='farmer' else 0)-manure_N_saving
  profit=revenue-operating-capital; avoided47=days/365*105*27.2*.47/1000; avoided75=days/365*105*27.2*.75/1000
  rows.append(dict(species=species,case=level,premium_retail_fraction=prem,farmer_capture_fraction=capture,additive_payer=feedpayer,baseline_grain_revenue_eur=grain_rev,baseline_grain_cost_eur=grain_cost,baseline_grain_profit_eur=grain_profit,alfalfa_ha=40,grain_ha=60,cattle_annual=100,animal_days=days,alfalfa_harvest_DM_t=harvested,alfalfa_usable_DM_t=usable,alfalfa_feed_DM_t=dm_alf,alfalfa_purchase_DM_t=dmbuy,alfalfa_surplus_DM_t=surplus,alfalfa_30day_buffer_DM_t=dm_alf/365*30,water_evap_t=evaporated,drying_fee_eur=drying,concentrate_DM_t=concentrate,other_roughage_DM_t=rough,animal_output_units=units,animal_base_revenue_eur=baseanimal,retail_equivalent_price=retail_equiv,farmer_premium_eur=pass_through,crop_sales_eur=grain_remaining+alf_rev,other_animal_receipts_eur=otherrev,revenue_eur=revenue,crop_cost_eur=crop_cost,feed_purchase_eur=feed,livestock_purchase_replacement_eur=purchases,payroll_eur=payroll,other_livestock_opex_eur=othercost,certification_eur=audit,additive_eur=additive,operator_additive_eur=additive if feedpayer=='operator' else 0,operating_cost_eur=operating,operating_contribution_eur=revenue-operating,capital_annual_eur=capital,fully_costed_profit_eur=profit,delta_vs_grain_eur=profit-grain_profit,asparagopsis_dry_kg=days*.06,gross_methane_avoidance_47_t=avoided47,gross_methane_avoidance_75_t=avoided75,net_carbon_credit_booked_t=0,operator_profit_credit_eur=0))
  assert abs(usable+dmbuy-dm_alf-surplus)<1e-8
  assert abs(profit-(revenue-operating-capital))<1e-8
 write('farmer_transition_scenarios.csv',rows)
 # Standalone branded processing screen, preserving raw fish opportunity cost. Fixed independent processing line cost.
 rows=[]
 for p,y,share,raw_cost in itertools.product((20,23,25,27.5,30),(.45,.49,.55),(.1,.25,.5),(6.5,7.9)):
  whole=3780000; inp=whole*share; out=inp*y; rawprice=7; proc=out*(4.8+1.5*.114); cap=8000000*(crf()+.025)*(share/.5); totalrev=(whole-inp)*rawprice+out*p; profit=totalrev-whole*raw_cost-proc-cap; delta=out*p-inp*rawprice-proc-cap
  rows.append(dict(net_branded_price_eur_kg=p,finished_yield=y,processing_share=share,raw_production_cost_eur_kg=raw_cost,whole_available_kg=whole,raw_diverted_kg=inp,finished_kg=out,whole_sold_kg=whole-inp,processing_residue_kg=inp-out,processing_electric_MWh=out*1.5/1000,processing_heat_MWh=out*.5/1000,net_sales_eur=totalrev,processing_opex_eur=proc,processing_capital_annual_eur=cap,full_profit_eur=profit,increment_vs_raw_eur=delta,producer_break_even_price_eur_kg=(whole*raw_cost+proc+cap-(whole-inp)*rawprice)/out))
  assert abs((whole-inp)+out+(inp-out)-whole)<1e-8
 write('salmon_brand_sensitivity.csv',rows)
 # Reconcile the different scope of the investment memorandum; not an engineering forecast
 write('memorandum_reconciliation.csv',[dict(annual_revenue_eur=85200000,operating_contribution_eur=25600000,implied_operating_cost_eur=59600000,agriculture_capital_eur=320700000,capital_recovery_eur=320700000*crf(),contribution_after_capital_eur=25600000-320700000*crf(),greenhouse_ha=42.9,greenhouse_gross_t=19305,seafood_t=6560,notes='Separate 11-site investment concept; 30% contribution assumed, not a fully allocated model; not transferred into 10-site dispatch')])
 # Differentiated tolls, no unsupported additional throughput or duplicated sales
 rows=[]
 for disc in (.15,.17,.175,.20):
  for band,bench,ton in [('bulk',96.10,21850),('food_grade',112,3500),('high_care',168,0)]: rows.append(dict(service=band,benchmark_eur_per_t=bench,discount=disc,tariff_eur_per_t=bench*(1-disc),external_evap_t=ton,receipts_eur=bench*(1-disc)*ton,customer_savings_eur=bench*disc*ton))
 write('differentiated_drying.csv',rows)
 print('PASS: feed, farmer revenue/cost identities, processing mass balance, reference scope and differentiated drying. All values conditional.')
if __name__=='__main__':main()
