# Spectrum-XGS scale-across networking and geographically redundant VM service — research design

**Status (27 November 2026): prospective screening / cost assumptions only. Neither a surveyed fibre plan, vendor design, performance benchmark, verified resilience test nor customer-facing SLA.**

## Engineering design

- Ten Jiloca nodes in south-to-north order by municipality coordinates, including the shared Torremocha node. The tenth geographic edge connects the northern and southern endpoints to form a **logical ring**. This ring is a *proposed geometry*, not an existing fibre route. The straight-line distances are lengthened by hypothetical 1.30 and 1.65 route factors for two *physically diverse* conduits A and B. These conduits have **not** been surveyed and should not be advertised as diverse until proved.
- Proposed equipment supports NVIDIA Spectrum-XGS Ethernet topology-aware scale-across between NVIDIA Spectrum-X switch fabric and B300-class GPU nodes. Spectrum-XGS is a networking technology, **not** a fibre-owning telecom service or an automatic VM-migration product. An optical/DWDM transport layer, transponders, fibre pair and interconnection contract are also required.
- Per adjacent node link, each of **two assumed routes** supports **4×800 Gb/s full-duplex logical interfaces** = 3.2 Tb/s in each direction per route; both routes together = 6.4 Tb/s in each direction when operational, **not** 6.4 Tb/s for every source-destination pair. This is a proposed provisioned capacity, not a quoted actual Spectrum-XGS model/optic configuration.
- Fibre propagation is 0.005 ms/km one-way, plus a hypothetical 0.075 ms per network hop. Queueing, congestion, encryption, NIC/switch serialization, storage transport and optical regeneration are not included. RTT outputs are optimistic floor estimates rather than measured end-to-end RTT.
- A single **route** loss halves capacity of that adjacency; loss of both routes in an adjacent pair sends traffic around the long side of the logical ring, potentially exceeding link capacity. Shared bridges, ducts, switches, substations and local disasters can invalidate independent-path assumptions.

## Frontier training: why physical bandwidth matters

The `XGS_TRAINING_BANDWIDTH_SCENARIOS.csv` test allocates assumed outbound cross-site traffic from each GPU proportional to the other sites' GPU counts; it routes paths by optimistic propagation delay and checks links under normal operation, a single route loss, and an entire corridor cut. The three synthetic demand cases are **not measurements of B300 or NCCL**.

| Scenario | Participating fleet | Average cross-site output per participating GPU | Interpretation |
| --- | ---: | ---: | --- |
| checkpoint_sparse | 10% | 0.25 Gb/s | sparse checkpoint / partition movement |
| federated_moderate | 50% | 1.0 Gb/s | moderate distributed training and synchronization |
| frontier_dense_synchronous | 100% | 5.0 Gb/s | demanding inter-site training stress, **not feasible with the proposed four 800G links per route** |

A fibre link reaching 100% utilization is not proof of full training performance; NCCL collective latency, all-reduce scaling, GPU compute-to-communication ratio, congestion and run-to-run variance must be tested with actual B300 hardware and the final routing system. The model uses a deliberately conservative link-loading target of 70%, not a claim that the hardware cannot exceed it.

The 100%-active dense case is a **standalone upper-load sensitivity**, and conflicts with a simultaneous 15%-GPU hot-standby reservation. It cannot be offered alongside fully reserved HA capacity without more GPUs or time-sharing the resources. The current model does **not** justify claiming that all 31,464 GPUs can efficiently participate in one synchronous frontier training job.

## What the 'identical VM' promise really requires

1. **Planned live VM migration** requires a healthy running source, compatible GPU virtualization/live-migration support and licensing, matching hypervisors and GPU type, accessible persistent storage, suitable network policies, sufficient bandwidth and verified RTT. Network fabric alone is not enough. See Broadcom's vMotion technical prerequisites (URL in `RESEARCH_REFERENCES.md`).
2. **After a failed host or site**, the dead VM cannot be *live migrated*. A running **hot replica** in another site can accept new requests through a service mesh, load balancer or global traffic steering. User-visible interruption still depends on detection, reconnection, DNS/cache policies and application state. Identical images do not mean identical in-memory state.
3. **Stateful applications / training jobs** require synchronous or asynchronous persistent replication, consistency fencing, explicit recovery-point objective (RPO), and verified RTO. Synthetic replication traffic (0.04 Gb/s per protected GPU equivalent) does not establish zero lost transactions or checkpoint restart. Backup infrastructure needs isolation and administrative security controls to avoid correlated compromise.
4. **Not all users are protected**: the model protects an illustrative 10% of the GPU-equivalents as critical service, placing one remote replica for each protected GPU-equivalent and reserving 15% of GPU capacity at potential destinations. It does *not* guarantee live GPU VM migration or protect every rentable B300. A larger insured or front-end high availability tier would require incremental hardware, reserved GPU capacity and a different pricing model.

## Battery and generators

Shared **620 MWh** battery and **125 MW** generator baselines are divided across nodes in proportion to IT load. With 20% unavailable battery reserve and a 1.12 IT PUE proxy, the simplified per-node full-load battery autonomy is **~6.82 hours**, assuming 100% of the attributed BESS is available and no farm/EV/high-heatpump load is backed up. Batteries and generators at actual nodes must be designed, installed and metered separately. Hardware startup, engine fuel, switchgear, load transfer, N-1 generation, battery chemistry and maintenance are currently unverified. Generator **capacity alone does not establish fuel endurance or 99.99% uptime**.

## Uptime modelling and caveats

`XGS_CUSTOMER_VM_CONDITIONAL_UPTIME.csv` uses a reliability-block **illustrative** calculation: expected local fault outage = sum(event-frequency × mean-repair-time) plus residual grid outage after assumed battery/generator readiness, then a multi-replica approximation `8766 × p_site^replica_count`; modeled warm/hot steering delay is added separately. Crucially, a **shared common-cause floor** (control plane, disaster, upstream customer access) is added and is never removed by multiplying independent site availabilities. All event rates, RTO and shared-disaster frequencies are unverified assumptions. Monte Carlo confidence intervals and real SLA measurements are **not** included.

Multi-site protected service can have much higher modelled availability than a single VM, but 99.99%+ cannot be promised commercially without evidence that replicated applications, independent facilities, connectivity and reserved capacity satisfy the assumed failure rates. Running training and serving customer VM workloads must have distinct resilience policies.

## Annual incremental cost and GPU rental charge

`XGS_FIBRE_COST_SCENARIOS.csv` calculates both a lease-existing-dual-route and new-fibre-construction comparison using *unquoted* civil, carrier, optical fabric and operations unit costs. Network power of 32 kW/site is attributed to the existing **12% non-server IT reserve** inside each 4.6 kW/resident node; it is not added as extra IT kW to avoid double counting. This reserve attribution must be checked against actual site NIC/network power. Network manufacturing, trenching and optics embodied emissions are **missing from the earlier GHG ledger**.

`B300_SURCHARGE_WITH_XGS_HA.csv` adds annual network cost to each pre-existing 3 funding scopes (direct community, +25% shared energy, all known network costs), and subtracts a 15% reserved hot-spare pool before applying 75% billable utilisation and 10% collection/royalty deduction. Therefore **75% utilisation of rentable, non-reserved GPUs** becomes **63.75% of the gross installed fleet**. A reserve that was already included in a customer contract or baseline should *not* be deducted again; this table is an explicit incremental cost / opportunity-cost sensitivity.

**Exclusions:** B300 hardware purchases; general buildings; cross-connect and dark-fibre offers; proprietary switch/controller licensing; GPU virtualization, orchestration, security, SRE staffing, storage replicas, persistent data egress, WAN DDoS protection; validated power/cooling N-1; proper road/canal/rail fibre rights-of-way; measured field reliability; depreciation differences; audits; incremental construction embodied CO₂e. Numbers cannot be procurement or certified uptime quotes.

## Sources for implementation verification

- NVIDIA, *How to Connect Distributed Data Centers Into Large AI Factories with Scale-Across Networking*, 9 September 2025, https://developer.nvidia.com/blog/how-to-connect-distributed-data-centers-into-large-ai-factories-with-scale-across-networking/
- NVIDIA, *Spectrum-X Ethernet Platform*, https://www.nvidia.com/en-us/networking/spectrumx/
- NVIDIA, *Spectrum-XGS announcement*, https://nvidianews.nvidia.com/news/nvidia-introduces-spectrum-xgs-ethernet-to-connect-distributed-data-centers-into-giga-scale-ai-super-factories
- Broadcom, *Understand vMotion Networking Requirements for Long Distance vMotion*, https://knowledge.broadcom.com/external/article/342209/understand-vmotion-networking-requiremen.html
- Broadcom, *vMotion Is Slow and Hosts Take Long to Migrate VMs*, https://knowledge.broadcom.com/external/article/443813/vmotion-is-slow-and-esxi-hosts-take-a-lo.html

These sources establish technical concepts and practical caveats, **not** this ten-node design's actual performance or cost.
