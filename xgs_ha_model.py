#!/usr/bin/env python3
"""Ten-node NVIDIA Spectrum-XGS conceptual network and VM availability model.

Pure standard-library, flat root, deterministic, no network requests or vendor claims.
Creates audit-friendly tabular and JSON outputs in its own directory.
"""
from __future__ import annotations
import csv, json, math, heapq, collections
from pathlib import Path
ROOT=Path(__file__).resolve().parent


def j(name):return json.loads((ROOT/name).read_text(encoding='utf-8'))
def rows(name):
    with (ROOT/name).open(newline='',encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(name,items):
    if not items:raise ValueError('Empty output: '+name)
    with (ROOT/name).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(items[0]));w.writeheader();w.writerows(items)
def rnd(x):return round(float(x),6)
def annuity(rate,n):return rate/(1-(1+rate)**(-n)) if rate else 1/n
def km(a,b):
    R=6371.0088
    la1,lo1,la2,lo2=map(math.radians,[a['latitude'],a['longitude'],b['latitude'],b['longitude']])
    h=math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 2*R*math.asin(math.sqrt(h))

def paths(nodes,spans,cfg,missing=()):
    """Dijkstra by approximate one-way propagation, per distinct corridor adjacency.
    Physical A/B paths are deliberately treated as parallel; traffic splits across
    available A/B capacity along an adjacency, not as separate geographic rings.
    """
    gone=set(missing)
    adj=collections.defaultdict(list)
    for e in spans:
        if e['id'] in gone:continue
        a,b=e['a'],e['b']
        adj[a].append((b,e));adj[b].append((a,e))
    def calc(src,dst):
        pq=[(0.0,src,())];seen=set()
        while pq:
            time,u,path=heapq.heappop(pq)
            if u==dst:return time,list(path)
            if u in seen:continue
            seen.add(u)
            for v,e in adj[u]:
                if v not in seen:
                    delay=e['min_route_km']*cfg['fiber_propagation_one_way_ms_per_km']+cfg['fabric_per_hop_one_way_ms']
                    heapq.heappush(pq,(time+delay,v,path+((e['id'],u,v),)))
        return math.inf,[]
    return calc

def allocate(nodes,critical,reserve):
    """Integer max flow: protected source GPUs -> distinct destination spare GPUs."""
    n=len(nodes);src=n*2;snk=src+1;N=snk+1
    cap=[[0]*N for _ in range(N)]
    original=[[0]*N for _ in range(N)]
    for i,node in enumerate(nodes):
        need=math.ceil(node['gpus']*critical)
        spare=math.floor(node['gpus']*reserve)
        cap[src][i]=need
        cap[n+i][snk]=spare
    for i,node in enumerate(nodes):
        for k,dest in enumerate(nodes):
            if i!=k:cap[i][n+k]=cap[src][i]
    for i in range(N):original[i]=cap[i][:]
    maxflow=0
    while True:
        parent={src:-1};q=collections.deque([src])
        while q and snk not in parent:
            v=q.popleft()
            for u,avail in enumerate(cap[v]):
                if avail>0 and u not in parent:parent[u]=v;q.append(u)
        if snk not in parent:break
        amt=10**9;u=snk
        while u!=src:amt=min(amt,cap[parent[u]][u]);u=parent[u]
        u=snk
        while u!=src:v=parent[u];cap[v][u]-=amt;cap[u][v]+=amt;u=v
        maxflow+=amt
    total_need=sum(math.ceil(x['gpus']*critical) for x in nodes)
    placements=[]
    for i in range(n):
        for k in range(n):
            if k!=i and original[i][n+k]-cap[i][n+k]>0:
                placements.append({'from_site':nodes[i]['site_id'],'to_site':nodes[k]['site_id'],
                     'protected_GPU_equivalents':original[i][n+k]-cap[i][n+k]})
    return maxflow,total_need,placements

def network_scenario(nodes,spans,cfg,sc,missing=()):
    calc=paths(nodes,spans,cfg,missing)
    link={}
    for e in spans:
        for dir in (e['a']+'>'+e['b'],e['b']+'>'+e['a']):
            link[(e['id'],dir)]=0.0
    routing={}
    total=0
    for s in nodes:
        for d in nodes:
            if s['site_id']==d['site_id']:continue
            demand=s['gpus']*sc['active_gpu_fraction']*sc['average_cross_site_Gbps_per_active_GPU']*d['gpus']/(sum(x['gpus'] for x in nodes)-s['gpus'])
            time,path=calc(s['site_id'],d['site_id'])
            if math.isinf(time):return {'unconnected':True}
            routing[(s['site_id'],d['site_id'])]=(time,path)
            total+=demand
            for edge,u,v in path:link[(edge,u+'>'+v)]+=demand
    maxu=0;worst=None;directed=[]
    for e in spans:
        if e['id'] in missing:continue
        available_routes=[r for r in ('A','B') if e['id']+':'+r not in missing]
        # Distinguish complete adjacency failure from loss of one A/B route.
        for dir in (e['a']+'>'+e['b'],e['b']+'>'+e['a']):
            if not available_routes:return {'unconnected':True}
            u=link[(e['id'],dir)]/(len(available_routes)*e['per_route_Gbps'])
            if u>maxu:maxu=u;worst=e['id']+' '+dir
            directed.append((e['id'],dir,link[(e['id'],dir)],len(available_routes)*e['per_route_Gbps'],u))
    return {'unconnected':False,'max_utilization':maxu,'worst':worst,'total_cross_site_Gbps':total,
            'directed':directed,'routing':routing}

def main():
    cfg=j('xgs_ha_assumptions.json');H=cfg['high_availability'];cost=cfg['link_cost_assumptions_unquoted']
    fleet={x['site_id']:int(x['B300_GPUs_whole']) for x in rows('B300_NODE_FLEET.csv')}
    nodes=[]
    for s in rows('sites.csv'):
        if s['role']!='jiloca_site':continue
        n=dict(s);n['latitude']=float(s['latitude']);n['longitude']=float(s['longitude']);n['it_mw']=float(s['it_mw']);n['gpus']=fleet[s['site_id']]
        nodes.append(n)
    nodes.sort(key=lambda x:x['latitude'])
    assert len(nodes)==10 and sum(n['gpus'] for n in nodes)==31464
    R=j('assumptions.json')['renewables'];batt=float(R['battery_MWh']);gen=float(R['backup_generator_MW_unapproved']);PUE=H['IT_site_PUE_for_backup']
    spans=[];spanout=[]
    for i,a in enumerate(nodes):
        b=nodes[(i+1)%len(nodes)];distance=km(a,b)
        e={'id':f'S{i+1:02d}','a':a['site_id'],'b':b['site_id'],'straight_line_km':distance,
           'A_km':distance*cfg['route_A_length_multiplier_vs_straight_line'],
           'B_km':distance*cfg['route_B_length_multiplier_vs_straight_line'],
           'per_route_Gbps':cfg['wavelength_or_port_capacity_Gbps_per_direction']*cfg['parallel_800G_interfaces_per_route_per_adjacency'],
           'min_route_km':distance*cfg['route_A_length_multiplier_vs_straight_line']}
        spans.append(e)
        spanout.append({'span_id':e['id'],'from_node':e['a'],'to_node':e['b'],'municipality_straight_line_km_NOT_FIBRE_ROUTE':rnd(distance),
              'conceptual_diverse_route_A_km_NOT_SURVEYED':rnd(e['A_km']),
              'conceptual_diverse_route_B_km_NOT_SURVEYED':rnd(e['B_km']),
              'A_one_way_min_propagation_ms':rnd(e['A_km']*cfg['fiber_propagation_one_way_ms_per_km']),
              'B_one_way_min_propagation_ms':rnd(e['B_km']*cfg['fiber_propagation_one_way_ms_per_km']),
              'per_route_full_duplex_direction_Gbps':e['per_route_Gbps'],
              'two_diverse_routes_aggregate_one_way_Gbps':2*e['per_route_Gbps'],
              'nominal_800G_interfaces_per_ROUTE':cfg['parallel_800G_interfaces_per_route_per_adjacency'],
              'caution':'These routes and route diversity are assumed; no surveyed fibre rights-of-way'})
    write('XGS_FIBRE_SPANS_CONCEPTUAL.csv',spanout)
    # Normal and N-1 route, plus whole corridor cut sensitivity on all 10 links.
    scenarioout=[];linkout=[];faultout=[]
    for sc in cfg['training_scenarios']:
        normal=network_scenario(nodes,spans,cfg,sc)
        worst_path={'u':0,'fail':''};worst_span={'u':0,'fail':''}
        for e in spans:
            for route in ('A','B'):
                fail=e['id']+':'+route
                r=network_scenario(nodes,spans,cfg,sc,missing=(fail,))
                # Exclude one route in edge capacity, not from whole graph, handled below.
                if r['max_utilization']>worst_path['u']:worst_path={'u':r['max_utilization'],'fail':fail}
                faultout.append({'scenario':sc['name'],'fault_type':'single_diverse_route_lost','failed_component':fail,
                  'network_still_connected':not r['unconnected'],'worst_link_utilization':rnd(r['max_utilization']),
                  'passes_70pct_traffic_target':r['max_utilization']<=cfg['target_max_link_load_fraction']})
            r=network_scenario(nodes,spans,cfg,sc,missing=(e['id'],))
            if r['max_utilization']>worst_span['u']:worst_span={'u':r['max_utilization'],'fail':e['id']}
            faultout.append({'scenario':sc['name'],'fault_type':'complete_2-route_corridor_lost','failed_component':e['id'],
                  'network_still_connected':not r['unconnected'],'worst_link_utilization':rnd(r['max_utilization']),
                  'passes_70pct_traffic_target':r['max_utilization']<=cfg['target_max_link_load_fraction']})
        for link,dir,load,capacity,u in normal['directed']:
            linkout.append({'scenario':sc['name'],'span_id':link,'direction':dir,'traffic_Gbps':rnd(load),
                 'two_route_capacity_Gbps':capacity,'utilization_fraction':rnd(u),
                 'exceeds_target_utilization':u>cfg['target_max_link_load_fraction']})
        # Theoretical extra per-route scaling required for <=70%.
        required=math.ceil(normal['max_utilization']/cfg['target_max_link_load_fraction']*cfg['parallel_800G_interfaces_per_route_per_adjacency'])
        scenarioout.append({'scenario':sc['name'],'active_GPU_fraction':sc['active_gpu_fraction'],
           'average_cross_site_Gbps_per_active_GPU':sc['average_cross_site_Gbps_per_active_GPU'],
           'aggregate_cross_site_Gbps':rnd(normal['total_cross_site_Gbps']),
           'normal_max_link_utilization':rnd(normal['max_utilization']),
           'single_route_N_minus_one_max_utilization':rnd(worst_path['u']),
           'whole_adjacent_corridor_cut_max_utilization':rnd(worst_span['u']),
           'meets_normal_70pct_loading_target':normal['max_utilization']<=cfg['target_max_link_load_fraction'],
           'meets_route_N_minus_one_70pct_target':worst_path['u']<=cfg['target_max_link_load_fraction'],
           'min_800Gbps_interfaces_per_route_for_normal_70pct_target_assuming_same_routing':required,
           'frontier_training_perf_not_measured':'Yes; hypothetical per-GPU WAN traffic is not an NCCL benchmark'})
    write('XGS_TRAINING_BANDWIDTH_SCENARIOS.csv',scenarioout)
    write('XGS_NORMAL_LINK_LOAD.csv',linkout)
    write('XGS_NETWORK_FAULT_SENSITIVITY.csv',faultout)
    # Vendor networking technology does not establish fibre routes, running training efficiency, VM compatibility or uptime.
    normal_route=paths(nodes,spans,cfg)
    latency=[]
    for s in nodes:
        for d in nodes:
            if s is d:continue
            ms,path=normal_route(s['site_id'],d['site_id'])
            latency.append({'from_site':s['site_id'],'to_site':d['site_id'],
                  'modelled_min_one_way_ms_unverified':rnd(ms),
                  'modelled_min_RTT_ms_unverified':rnd(ms*2),
                  'intermediate_spans':len(path),'physical_cable_and_optics_not_tested':'True'})
    write('XGS_NODE_TO_NODE_LATENCY_SCREEN.csv',latency)
    # Protect a finite, explicit subset of customer-serving GPU equivalents; NOT all 31k GPUs.
    assigned,needed,placements=allocate(nodes,H['critical_customer_GPU_fraction_protected'],H['destination_GPU_fraction_reserved_as_hot_spare'])
    assert assigned==needed, f'Replica placement infeasible {assigned}/{needed}'
    placeout=[];sync=[];sync_load=collections.defaultdict(float)
    for item in placements:
        ms,path=normal_route(item['from_site'],item['to_site'])
        rate=item['protected_GPU_equivalents']*H['critical_replica_state_sync_Gbps_per_protected_GPU_assumed']
        for e,u,v in path:sync_load[(e,u+'>'+v)]+=rate
        placeout.append({**item,'modelled_one_way_latency_ms':rnd(ms),'inter_site_replication_Gbps_assumed':rnd(rate),
           'replication_state_GiB_assumed':rnd(item['protected_GPU_equivalents']*H['replica_state_GiB_per_protected_GPU_assumed']),
           'destination_capacity_verified':'False','state_consistency_RPO_verified':'False'})
    write('XGS_HA_REPLICA_PLACEMENTS.csv',placeout)
    for e in spans:
        for dir in (e['a']+'>'+e['b'],e['b']+'>'+e['a']):
            rate=sync_load[(e['id'],dir)]
            sync.append({'span_id':e['id'],'direction':dir,'steady_replication_Gbps_assumed':rnd(rate),
             'fraction_of_nominal_two_path_capacity':rnd(rate/(2*e['per_route_Gbps'])),
             'note':'Illustrative dirty-state replication rate, not guaranteed crash-consistent VM mirroring'})
    write('XGS_HA_SYNC_TRAFFIC.csv',sync)
    # Site power envelope by local IT proportion. Applies 620MWh and 125MW assumed totals.
    totalit=sum(n['it_mw'] for n in nodes)
    power=[]
    for n in nodes:
        share=n['it_mw']/totalit
        usable_batt=batt*share*H['battery_usable_fraction_of_MWh']
        critical_mw=n['it_mw']*PUE
        gen_assigned=gen*share*H['generator_power_derate_fraction_assumed']
        hours=usable_batt/critical_mw
        power.append({'site_id':n['site_id'],'IT_MW':rnd(n['it_mw']),
          'normal_IT_plus_PUE_power_MW':rnd(critical_mw),
          'attributed_total_battery_MWh':rnd(batt*share),'usable_BESS_MWh':rnd(usable_batt),
          'full_IT_BESS_autonomy_hours_assumed':rnd(hours),'allocated_generator_MW_before_derate':rnd(gen*share),
          'allocated_generator_MW_after_20pct_derate':rnd(gen_assigned),
          'generator_power_adequate_for_IT_and_PUE_model':gen_assigned>=critical_mw,
          'site_hot_spare_GPU_slots':math.floor(n['gpus']*H['destination_GPU_fraction_reserved_as_hot_spare']),
          'protected_critical_GPU_equivalents':math.ceil(n['gpus']*H['critical_customer_GPU_fraction_protected']),
          'individual_node_backup_installation_UNVERIFIED':'True'})
    write('XGS_NODE_BATTERY_GENERATOR_HA.csv',power)
    # Expected downtime reliability block calculation. Data are hypothetical engineering rates.
    yearhours=8766
    mean_backup_hours=min(x['full_IT_BESS_autonomy_hours_assumed'] for x in power)
    grid_mean=H['mean_grid_outage_hours_assumed_exponential']
    powerfailure=(1-H['generator_start_success_fraction_assumed']*H['backup_fuel_ready_fraction_assumed'])
    if not all(x['generator_power_adequate_for_IT_and_PUE_model'] for x in power):powerfailure=1
    powerunserved=H['mean_grid_outage_events_per_site_year_assumed']*powerfailure*grid_mean*math.exp(-mean_backup_hours/grid_mean)
    faultoutage=sum(x[0]*x[1] for x in H['site_fault_modes_per_year_hours'].values())
    failrate=sum(x[0] for x in H['site_fault_modes_per_year_hours'].values())
    stationdowntime=faultoutage+powerunserved
    p=min(1.,stationdowntime/yearhours)
    shared=(H['shared_control_plane_outages_per_year']*H['shared_control_plane_mean_hours']
       +H['shared_disaster_outages_per_year']*H['shared_disaster_mean_hours']
       +H['upstream_customer_access_outages_per_year']*H['upstream_customer_access_mean_hours'])
    # Approximate independent failure rates + common cause floor + load balancer redirect delay.
    # This is not a stochastic SLA certification nor an observed failure distribution.
    reliability=[]
    for copies in (1,2,3):
        if copies==1:
            unavail=stationdowntime
            recovery=0
            protected='Single VM in one location. No replicated serving failover.'
        else:
            recovery=copies*failrate*H['active_active_lb_steering_seconds_assumed']/3600
            unavail=yearhours*(p**copies)+recovery
            protected='Multi-site HOT active replicas of protected service only; shared faults remain.'
        total=unavail+shared
        reliability.append({'active_geo_separated_replicas':copies,
           'annual_independent_site_outage_hours_per_site_assumed':rnd(stationdowntime),
           'grid_energy_outage_residual_hours_after_battery_and_generator_assumed':rnd(powerunserved),
           'single_site_unavailability_fraction_assumed':rnd(p),
           'simultaneous_independent_site_outage_hours_per_year':rnd(yearhours*p**copies),
           'interruption_from_failover_detection_hours_per_year':rnd(recovery),
           'shared_wide_area_control_plane_customer_access_hours_per_year':rnd(shared),
           'conditional_total_annual_customer_downtime_minutes':rnd(total*60),
           'conditional_annual_uptime_percent':round(100*(1-total/yearhours),8),
           'does_not_cover_all_GPU_rentals':'True',
           'meaning':protected,
           'basis':'Hypothetical event rates/MTTR and independent-site approximation; correlated events may invalidate'})
    # Explicit high-correlation/slow-failover stress case.
    stress_shared=(H['shared_control_plane_outages_per_year']*4*H['shared_control_plane_mean_hours']
                   +H['shared_disaster_outages_per_year']*10*H['shared_disaster_mean_hours']
                   +H['upstream_customer_access_outages_per_year']*3*H['upstream_customer_access_mean_hours'])
    for copies in (2,3):
        unavail=yearhours*p**copies+copies*failrate*H['warm_VM_recovery_seconds_assumed']/3600
        total=unavail+stress_shared
        reliability.append({'active_geo_separated_replicas':copies,
           'annual_independent_site_outage_hours_per_site_assumed':rnd(stationdowntime),
           'grid_energy_outage_residual_hours_after_battery_and_generator_assumed':rnd(powerunserved),
           'single_site_unavailability_fraction_assumed':rnd(p),
           'simultaneous_independent_site_outage_hours_per_year':rnd(yearhours*p**copies),
           'interruption_from_failover_detection_hours_per_year':rnd(copies*failrate*H['warm_VM_recovery_seconds_assumed']/3600),
           'shared_wide_area_control_plane_customer_access_hours_per_year':rnd(stress_shared),
           'conditional_total_annual_customer_downtime_minutes':rnd(total*60),
           'conditional_annual_uptime_percent':round(100*(1-total/yearhours),8),
           'does_not_cover_all_GPU_rentals':'True',
           'meaning':'STRESS: more frequent shared failures and warm recovery, not an observed confidence interval',
           'basis':'Assumed correlated/common causes dominate when site independent faults are reduced'})
    write('XGS_CUSTOMER_VM_CONDITIONAL_UPTIME.csv',reliability)
    # Estimated fibre / network incremental annual cost. No route survey or carrier quote.
    totalkm=sum(e['A_km']+e['B_km'] for e in spans)
    optics=len(spans)*2*cost['optical_equipment_CAPEX_eur_per_route_per_adjacency']
    routers=len(nodes)*cost['site_fabric_CAPEX_eur_per_site']
    orchestration=len(nodes)*cost['replication_orchestration_CAPEX_eur_per_site']
    upfront=optics+routers+orchestration
    annual_maintenance=(optics+routers+orchestration)*cost['fiber_equipment_annual_maintenance_fraction']
    annual_ops=len(nodes)*cost['network_operations_annual_eur_per_site']
    annual_lease=totalkm*cost['leased_fiber_eur_per_km_per_route_per_year']
    a=annuity(cost['discount_rate'],cost['project_years'])
    costout=[]
    for deployment in ('lease_existing_diverse_routes','new_build_two_physically_diverse_routes'):
        civil=totalkm*cost['new_diverse_fiber_construction_eur_per_km'] if deployment.startswith('new') else 0
        annual= a*(upfront+civil)+annual_maintenance+annual_ops+(0 if civil else annual_lease)
        costout.append({'deployment_case':deployment,'conceptual_total_dual_route_km':rnd(totalkm),
          'site_switches_and_optics_and_orchestration_CAPEX_eur':rnd(upfront),
          'new_fiber_route_construction_CAPEX_eur':rnd(civil),
          'assumed_carrier_lease_eur_per_yr':rnd(0 if civil else annual_lease),
          'annualised_CAPEX_eur_yr':rnd(a*(upfront+civil)),
          'annual_network_opex_excluding_lease_eur_yr':rnd(annual_maintenance+annual_ops),
          'total_annual_incremental_network_cost_eur':rnd(annual),
          'power_double_counting':'32kW/site attributed to existing 12% other IT reserve; no extra modeled IT MW',
          'cost_quote_verified':'False'})
    write('XGS_FIBRE_COST_SCENARIOS.csv',costout)
    funding=rows('B300_FUNDING_BOUNDARIES.csv')
    fin=j('gpu_finance_assumptions.json')
    gpucount=sum(n['gpus'] for n in nodes)
    surcharge=[]
    for fundingrow in funding:
        for c in costout:
            base=float(fundingrow['annual_eur']);newnet=c['total_annual_incremental_network_cost_eur']
            # Price both zero-spare legacy and with reserved HOT capacity. This is an upper
            # financing sensitivity, not a counted additional cost where standby is already idle.
            gross=gpucount*fin['mean_year_hours_from_2010_2025_weather']*fin['availability_fraction']
            util=H['billable_utilization_of_nonreserved_GPU_pool']
            royalty=fin['collection_royalty_fraction']
            spare=H['destination_GPU_fraction_reserved_as_hot_spare']
            retained_hours=gross*(1-spare)*util*(1-royalty)
            no_network_reference=base/(gross*util*(1-royalty))
            required=(base+newnet)/retained_hours
            surcharge.append({'scenario':fundingrow['scenario'],'funding_boundary':fundingrow['funding_boundary'],
              'fiber_deployment_case':c['deployment_case'],
              'B300_GPUs_whole':gpucount,'allocated_HOT_backup_GPU_reserve_fraction':spare,
              'billable_utilization_of_nonreserved_GPUs':util,
              'effective_billable_utilization_of_all_GPUs':rnd(util*(1-spare)),
              'annual_existing_funding_eur':rnd(base),'annual_incremental_fiber_XGS_HA_eur':rnd(newnet),
              'annual_total_funding_eur':rnd(base+newnet),
              'effective_collected_GPU_hours_after_royalty':rnd(retained_hours),
              'reference_before_network_or_spare_eur_per_GPU_hour':rnd(no_network_reference),
              'break_even_EXTRA_eur_per_B300_GPU_hour_including_network_and_reserve':rnd(required),
              'change_eur_per_GPU_hour_vs_reference':rnd(required-no_network_reference),
              'including_15pct_contingency_eur_per_GPU_hour':rnd(required*(1+fin['capital_contingency_fraction_for_surcharge'])),
              'GPU_server_purchase_and_general_IT_CAPEX_unpriced':'True',
              'supplier_quoted_network_and_SLA':'False'})
    write('B300_SURCHARGE_WITH_XGS_HA.csv',surcharge)
    # Summary with explicit interpretation guardrails.
    out={'model_status':'DESIGN SCENARIO ONLY; NOT DEPLOYED, NETWORK BENCHMARKED OR SLA-VERIFIED',
      'sites':len(nodes),'B300_GPUs_whole':gpucount,'protected_critical_customer_GPU_equivalents':needed,
      'actual_GPU_fraction_protected':rnd(needed/gpucount),'available_replica_GPU_slots_allocated':assigned,
      'nominal_P2P_Gbps_per_route_per_direction':spans[0]['per_route_Gbps'],
      'nominal_P2P_2route_Gbps_per_direction':spans[0]['per_route_Gbps']*2,
      'sites_fiber_A_and_B_physically_independent_VERIFIED':False,
      'reference_site_battery_hours':rnd(mean_backup_hours),
      'generator_deployment_rated_at_each_site_VERIFIED':False,
      'network_consumption_kW_total_inside_existing_IT_reserve':cfg['inter_site_network_power_kW_per_site_assumed']*len(nodes),
      'training_scenarios':scenarioout,'conditional_uptime':reliability,
      'annual_incremental_network_cost_cases':costout,
      'frontier_sync_training_claim':'NOT ESTABLISHED; dense case constrained by bandwidth and latency; full-scale NCCL benchmark required',
      'VM_continuity_claim':'HA restored service on pre-running replicas within assumed detection time, NOT live-transfer after hardware failure',
      'GPU_stateful_RPO_RTO':'UNKNOWN; measured storage, state consistency, vGPU licence/support and orchestrator tests required',
      'water_label_effect':'No adjustment to cooling water design assumption; network has manufacturing embodied impacts excluded',
      'carbon_label_effect':'No zero-emissions certification; fiber/optics manufacturing and construction emissions not inventoried'}
    (ROOT/'XGS_HA_MODEL_SUMMARY.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
    print('[PASS] %d nodes, %d GPU equivalents, %.3f km assumed dual-route fiber'%(len(nodes),gpucount,totalkm))
    print('[PASS] %.0f/%d critical serving GPUs accommodated as geographically distinct HOT replicas'%(assigned,needed))
    for t in scenarioout:print('[TRAINING]',t['scenario'],'max normal',t['normal_max_link_utilization'],'single route fault',t['single_route_N_minus_one_max_utilization'])
    for r in reliability:print('[UPTIME]',r['active_geo_separated_replicas'],r['meaning'][:18],r['conditional_annual_uptime_percent'],'%%',r['conditional_total_annual_customer_downtime_minutes'],'min/year')
    for c in costout:print('[FINANCE]',c['deployment_case'],c['total_annual_incremental_network_cost_eur'],'EUR/year')

if __name__=='__main__':main()
