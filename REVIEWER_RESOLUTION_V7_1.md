# V7.1 referee finding dispositions (engineering working release)

| Report item | V7.1 action | Status |
|---|---|---|
| Air-cooled DGX B300 inconsistent with water loop | Replaced model with 72-GPU liquid-cooled GB300 NVL72 racks; primary inlet 45°C, calculated return 54.84°C at OEM 177 L/min; separated HX to secondary heat loads | Corrected in assumptions; supplier integration still unverified |
| Central heat pump | Removed from main electricity dispatch and cooling model. No central compressor assumed. Users may choose separate domestic boosters if needed | Model corrected; domestic hot-water hygiene cost unpriced |
| 60°C GPU-return assumption | 60°C **not** treated as validated; nominal 55°C inferred from water energy balance | OEM approval required for changes |
| Technical coolant quality | Only approved liquid coolant/biocide permitted. Chloramine belongs to separately engineered potable loop, not automatically GPU loop | Added explicit restriction |
| Local-time cooling restrictions | Cooling hourly runs use `Europe/Madrid`, including DST, not UTC | Corrected in run code |
| Thermal and electric accounting | Recomputed community and greenhouse scenarios with direct heat transfer and no central heat-pump electric load. 60-ha commercial greenhouse still has ~37.8 GWh/y unmet heat | Partially corrected; load temperature grades unresolved |
| Population | Caminreal updated from 617 to 606, total 14,097 residents and 64.8462 MW IT | Partial: remaining INE and local catchments need independent audit |
| Natural gas mega | Added 300 MW nominal gas SOFC campus matched to 64.8462 MW IT service, plus Spain grid mega comparator | Conditional comparison; full facility CAPEX/permitting/carbon LCA incomplete |
| SpaceX Starmind | Added conditional FCC-authorisation context and optimistic/central/adverse orbital modules, cost, latency, cooling, 4-year replacement | Entire physical/economic scenario speculative, no working deployed system |
| Community reduction | Annual ledger shows ~249,991 tCO2e/year (82.5%) versus selected gas-computing-and-community counterfactual | Not a total municipality emissions inventory or measured abatement |
| Household costs | Calculated €7,700/household/year hypothetical in-kind benefits, including amortized access to €50k non-profit-owned vehicle | Not €50k property ownership, cash, or proven Spanish tax exemption |
| Farmer product premiums | 0/5/10/20/29.5% willingness-to-pay screens, excluding free entitlement food from sales; ham, jerky, commercial seafood are market hypotheses | Conditional; farm sales/consumer local WTP not observed |
| HA: 3 replicas unfunded | Main recommended protection still 2 replicas, 3-replica case is not financed | Remaining HA high-stress reliability, replica synchronization and link loss quantitative integration unverified |
| N-1 battery and generator | Previously modeled as network totals; emergency SOC/inverter/fuel and common cause not fully integrated | Still unresolved; no formal SLA claim |
| PVT/dryer rejection | 16-year simplified heat rejection screen recomputed at secondary HX temperature, no compressor | Not vendor certified; capacity, thermal losses, water-quality testing required |
| Net locally powered | Renewables increased to 660MW solar/555MW wind, 200MW hypothetical interconnect; export exceeds import in mean case | Grid permit & all-year annual/net criteria not audited at real metered boundaries |
| Certification & Dolphin Safe | Proposed conditional mark, transparent disclosed boundary; consumer eco-label literature references | NOT certified; no job-level environmental measurements |
| Academic submission | English working draft and short Spanish working draft included | NOT a full peer-reviewed journal submission, all declarations and final figures still required |
| Flat code | Every script, archive and data file in one root; clean-directory execution + SHA checks | Computational reproduction only; physical validity conditional |

**Important remaining issues:** Life-cycle materials/manufacturing and full carbon uncertainty; municipal census verification; agricultural water rights; measured water temperatures; greenhouse/dryer/seafood process temperature limitations; thermal storage stratification; vendor-qualified CDUs and cooling coolant; electrical contingencies and formal HA SLA; realistic fibre/transceiver quotes and land rights; launch debris/collision/reentry LCA for satellites; financial comparability/financing, and actual market validation.
