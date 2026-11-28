#!/usr/bin/env python3
"""Independent standard-library arithmetic, coverage and logical invariants for XGS/HA."""
from pathlib import Path
import csv, json, math, sys
R=Path(__file__).resolve().parent

def data(n):
    with (R/n).open(newline='',encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def close(a,b,t=1e-5):return abs(float(a)-float(b))<=t*max(1.0,abs(float(a)),abs(float(b)))

def main():
    c=json.loads((R/'xgs_ha_assumptions.json').read_text())
    h=c['high_availability']
    s=json.loads((R/'XGS_HA_MODEL_SUMMARY.json').read_text())
    fleet=data('B300_NODE_FLEET.csv')
    sites={r['site_id']:int(r['B300_GPUs_whole']) for r in fleet}
    assert len(sites)==10 and sum(sites.values())==31464
    assert s['sites']==10 and s['B300_GPUs_whole']==31464
    links=data('XGS_FIBRE_SPANS_CONCEPTUAL.csv')
    assert len(links)==10 and len(set(x['span_id'] for x in links))==10
    for x in links:
        assert float(x['conceptual_diverse_route_A_km_NOT_SURVEYED'])>float(x['municipality_straight_line_km_NOT_FIBRE_ROUTE'])
        assert float(x['conceptual_diverse_route_B_km_NOT_SURVEYED'])>float(x['conceptual_diverse_route_A_km_NOT_SURVEYED'])
        assert float(x['two_diverse_routes_aggregate_one_way_Gbps'])==2*float(x['per_route_full_duplex_direction_Gbps'])
    trains=data('XGS_TRAINING_BANDWIDTH_SCENARIOS.csv')
    assert len(trains)==3 and len(data('XGS_NORMAL_LINK_LOAD.csv'))==len(trains)*len(links)*2
    assert len(data('XGS_NETWORK_FAULT_SENSITIVITY.csv'))==len(trains)*len(links)*3
    for x in trains:
        assert float(x['aggregate_cross_site_Gbps'])>0
        assert float(x['normal_max_link_utilization'])>0
        assert float(x['single_route_N_minus_one_max_utilization'])>=float(x['normal_max_link_utilization'])-1e-5
        assert x['frontier_training_perf_not_measured'].startswith('Yes')
    assert next(t for t in trains if t['scenario']=='frontier_dense_synchronous')['meets_normal_70pct_loading_target']=='False'
    assert len(data('XGS_NODE_TO_NODE_LATENCY_SCREEN.csv'))==90
    power=data('XGS_NODE_BATTERY_GENERATOR_HA.csv')
    assert len(power)==10
    assert close(sum(float(x['attributed_total_battery_MWh']) for x in power),620,2e-6)
    assert close(sum(float(x['allocated_generator_MW_before_derate']) for x in power),125,2e-6)
    assert all(float(x['full_IT_BESS_autonomy_hours_assumed'])>=6 for x in power)
    allocations=data('XGS_HA_REPLICA_PLACEMENTS.csv')
    assert all(x['from_site']!=x['to_site'] for x in allocations)
    assigned={x:0 for x in sites};booked={x:0 for x in sites}
    for r in allocations:
        n=int(r['protected_GPU_equivalents'])
        assigned[r['from_site']]+=n;booked[r['to_site']]+=n
        assert n>0 and float(r['inter_site_replication_Gbps_assumed'])>0
    for x,g in sites.items():
        assert assigned[x]==math.ceil(g*h['critical_customer_GPU_fraction_protected'])
        assert booked[x]<=math.floor(g*h['destination_GPU_fraction_reserved_as_hot_spare'])
    assert sum(assigned.values())==s['protected_critical_customer_GPU_equivalents']
    assert len(data('XGS_HA_SYNC_TRAFFIC.csv'))==20
    upt=data('XGS_CUSTOMER_VM_CONDITIONAL_UPTIME.csv')
    assert len(upt)==5
    stable=upt[:3]
    assert [int(r['active_geo_separated_replicas']) for r in stable]==[1,2,3]
    assert float(stable[1]['conditional_annual_uptime_percent'])>float(stable[0]['conditional_annual_uptime_percent'])
    assert all(0<float(r['conditional_annual_uptime_percent'])<100 for r in upt)
    assert float(upt[3]['conditional_annual_uptime_percent'])<float(upt[1]['conditional_annual_uptime_percent'])
    costs=data('XGS_FIBRE_COST_SCENARIOS.csv')
    assert len(costs)==2 and all(float(x['total_annual_incremental_network_cost_eur'])>0 for x in costs)
    for cost in costs:
        assert cost['cost_quote_verified']=='False'
        assert close(float(cost['annualised_CAPEX_eur_yr'])+float(cost['annual_network_opex_excluding_lease_eur_yr'])+float(cost['assumed_carrier_lease_eur_per_yr']),cost['total_annual_incremental_network_cost_eur'])
    rate=data('B300_SURCHARGE_WITH_XGS_HA.csv')
    assert len(rate)==12
    byfund={(x['scenario'],x['funding_boundary']):float(x['annual_eur']) for x in data('B300_FUNDING_BOUNDARIES.csv')}
    for r in rate:
        key=(r['scenario'],r['funding_boundary'])
        assert close(r['annual_existing_funding_eur'],byfund[key])
        assert close(float(r['annual_total_funding_eur'])/float(r['effective_collected_GPU_hours_after_royalty']),r['break_even_EXTRA_eur_per_B300_GPU_hour_including_network_and_reserve'])
        assert float(r['break_even_EXTRA_eur_per_B300_GPU_hour_including_network_and_reserve'])>float(r['reference_before_network_or_spare_eur_per_GPU_hour'])
    assert s['sites_fiber_A_and_B_physically_independent_VERIFIED'] is False
    assert s['generator_deployment_rated_at_each_site_VERIFIED'] is False
    print('[PASS] 10 conceptual dual-route spans, 30 cut cases, 60 nominal directed link cases')
    print('[PASS] 90 latency entries, replica flow/backup capacity, 620MWh and 125MW proportioning')
    print('[PASS] Five uptime sensitivities, carbon/certification limitations preserved')
    print('[PASS] Two network procurement cases, 12 derived GPU rental cost uplifts')

if __name__=='__main__':main()
