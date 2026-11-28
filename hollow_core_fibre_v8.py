#!/usr/bin/env python3
"""Technology sensitivity for prospective hollow-core optical fibre.

Physical propagation only; demonstration capacity NOT assumed to be installed in Jiloca.
Assumes conceptual routes already in XGS_FIBRE_SPANS_CONCEPTUAL.csv.
No external dependencies. Does not imply measured training-speed gains.
"""
from pathlib import Path
import csv, json
BASE=Path(__file__).resolve().parent
# Reference propagation velocities; reported real trial was 1007.48 km in 3.43 ms.
SOLID_KM_S=200000.0
HOLLOW_KM_S=1007.48/(3.43/1000)
# Throughput in this scenario deliberately identical for both media (same contracted equipment).
# Dense all-reduce scenarios may exceed link bandwidth; none of those are 'made feasible' by propagation alone.
BANDWIDTH_GBPS=3200.0

def write(name,items):
 if not items:return
 with open(BASE/name,'w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(items[0]));w.writeheader();w.writerows(items)
 print('[HOLLOW-CORE]',name,len(items))

def run():
 src=list(csv.DictReader(open(BASE/'XGS_FIBRE_SPANS_CONCEPTUAL.csv',encoding='utf-8',newline='')))
 rows=[]
 for row in src:
  for route,field in [('A','conceptual_diverse_route_A_km_NOT_SURVEYED'),('B','conceptual_diverse_route_B_km_NOT_SURVEYED')]:
   km=float(row[field]);solid=1000*km/SOLID_KM_S;hollow=1000*km/HOLLOW_KM_S
   rows.append({'span':row['span_id'],'from_node':row['from_node'],'to_node':row['to_node'],
      'route':route,'UNSURVEYED_conceptual_km':round(km,4),
      'solid_oneway_ms':round(solid,6),'hollow_oneway_ms_scenario':round(hollow,6),
      'oneway_saved_microseconds':round((solid-hollow)*1000,3),
      'RTT_saved_microseconds':round(2*(solid-hollow)*1000,3),
      'hollow_deployed':'NO','contracted_capacity_increased':'NO'})
 write('HOLLOW_CORE_JILOCA_SPAN_LATENCY_SENSITIVITY.csv',rows)
 # Training step illustration: compute time + serialization + N RTT + fixed switching overhead;
 # intentionally not a throughput or congestion or actual NCCL benchmark.
 case=[]
 for km in [10,25,50,100,1007.48]:
  for rounds in [1,8,64]:
   for compute_ms in [10,100,1000]:
    for payload_gigabits in [1,32]:
     transit_s=2*km/SOLID_KM_S*1000;transit_h=2*km/HOLLOW_KM_S*1000
     serialization=payload_gigabits/BANDWIDTH_GBPS*1000
     other=0.15*rounds
     old=compute_ms+serialization+other+rounds*transit_s
     new=compute_ms+serialization+other+rounds*transit_h
     case.append({'UNSURVEYED_path_km':km,'serial_communication_rounds':rounds,'compute_ms_per_step_assumed':compute_ms,
       'total_payload_Gb':payload_gigabits,'contracted_link_Gbps_per_route_same':BANDWIDTH_GBPS,
       'solid_iteration_ms':round(old,5),'hollow_iteration_ms':round(new,5),
       'hypothetical_iteration_time_saving_pct':round(100*(old-new)/old,4),
       'NCCL_profile_tested':'NO','wide_area_congestion_modelled':'NO',
       'dense_training_guaranteed':'NO'})
 write('HOLLOW_CORE_TRAINING_STEP_SENSITIVITY.csv',case)
 audit={'solid_fibre_speed_km_s_screen':SOLID_KM_S,'hollow_trial_equivalent_speed_km_s':HOLLOW_KM_S,
  'reported_trial_distance_km':1007.48,'reported_trial_oneway_ms':3.43,
  'reported_trial_bidirectional_terabits_per_second_each_direction':64,
  'reported_trial_gross_both_directions_Tbps':128,
  'theoretical_solid_delay_over_trial_ms':1000*1007.48/SOLID_KM_S,
  'propagation_speed_increase_pct':100*(HOLLOW_KM_S/SOLID_KM_S-1),
  'propagation_delay_reduction_pct':100*(1-SOLID_KM_S/HOLLOW_KM_S),
  'mean_conceptual_A_span_km':sum(float(r['conceptual_diverse_route_A_km_NOT_SURVEYED']) for r in src)/len(src),
  'tested_proof_of_product_in_Jiloca':False,'Jiloca_fibre_routes_surveyed':False,
  'capacity_change_from_fibre_alone':False,'measured_model_training_speedup':None,
  'source_urls':['https://en.ncsti.gov.cn/Latest/news/202611/t20261111_262697.html','https://www.cctvplus.com/news/20261108/8507396.shtml','https://www.zte.com.cn/global/about/magazine/zte-technologies/2026/special-topic--full-band-otn-/special-topic--full-band-otn/application-outlook-for-terabit-hollow-core-fiber-optical-transp.html']}
 (BASE/'HOLLOW_CORE_TECHNOLOGY_AUDIT.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 assert len(rows)==2*len(src)
 assert 25 < audit['propagation_delay_reduction_pct'] < 34
 print('[PASS] Technical propagation comparison only; no training performance asserted')
if __name__=='__main__':run()
