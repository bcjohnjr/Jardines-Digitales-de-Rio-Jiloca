# Draft third-party verification protocol — proposed Digital Gardens & Farms mark

**Status: concept for academic discussion. NOT CERTIFIED.** The accompanying user-provided artwork is unmodified. It contains the strings 'Zero Carbon', 'Fossil Fuel Free', 'Locally Powered'; these strings MUST NOT be offered as verified guarantees before substantiation.

## Why study Dolphin-Safe?

Dolphin-Safe offers evidence that a relatively simple consumer label can affect demand: Teisl, Roe and Hicks (2002), *Can Eco-Labels Tune a Market? Evidence from Dolphin-Safe Labeling*, found a positive market response to dolphin-safe labeling. But its credibility rests in part on concrete controls: under the U.S. Dolphin Protection Consumer Information Act, NOAA's Tuna Tracking and Verification Program monitors imports, domestic canneries, spot checks and audits. Decreased dolphin mortality reflects fishing-practice changes, regulatory action and observer/enforcement systems as well as consumer pressure; it must not be attributed wholly to one logo.

Transferable design lesson: publicly comprehensible claim + explicit metric definitions + chain of custody + independent checks + right to revoke claims + documented non-compliance and corrective actions.

## Proposed certificate assessment dimensions (not yet independently implemented)

1. **Electricity and carbon**: facility metered IT and total electricity (hourly), grid import/export, renewable production, contractual attributes, location-based and market-based Scope 2, backup fuel lifecycle, Scope 1 fugitive CH4, Scope 3 equipment and agriculture. No averaging of avoided GHG against emitted GHG to invent zero direct emissions.
2. **Water**: distinct meters and environmental baselines for data-centre cooling, greenhouses, RAS, Asparagopsis saline scrubbers, domestic supply, drying, and wastewater. Report source, consumptive vs withdrawn water, reuse, seasonal water stress, discharge quality, and water-use effectiveness under EU Reg. 2024/1364. 'Zero routine cooling evaporation' does not mean 'zero water use for the community project'.
3. **Heat**: measured waste heat recovered at data-centre outlet, actual heat delivered at greenhouse/hot-water/dryer/RAS customer, rejection to dry-air/PVT nighttime, storage losses, parasitic fans/pumps. Reuse fractions must be metered; no counting electricity-to-heat twice.
4. **Circular food/farm benefits**: metered annual free kilograms actually delivered per enrolled resident, crop loss, RAS feed and salinity, fertiliser N/P lab results, digestate contamination, paid UCO transfer receipts and dispatch fuel traceability. Avoid assuming that free food creates additional CO2e savings absent a displaced incumbent comparator.
5. **Transport**: registration/ownership of EVs/PHEVs, actual electricity/fuel and VKT, manufacturing burdens, grid charging emissions and avoided petrol against matched counterfactual.
6. **Biogas and Asparagopsis**: actual manure/plant collection, biogas methane fraction, leak-detection and offgas measurements, gas/Liquid dual-fuel engine manufacturer acceptance, and animal enrollment, ration, feed efficacy, residue/safety/regulatory compliance. Permitted and 75% enteric suppression are *research assumptions*, not certification criteria.
7. **Third party**: independent scheme operator and independent auditor, conflicts register, public versioned assessment procedures, minimum sample size and uncertainty bounds, periodic recertification and suspension/revocation mechanism. Claims scaled by data availability and verification grade.
8. **Consumer-facing per-AI-job metrics**: cryptographically traceable job/batch ID, metered GPU energy attribution, overhead/PUE allocation, thermal recovery allocation, water use by proper boundary, direct + location- and market-based CO2e, date/time region, provenance, uncertainty, certification ID/status, disclosure of missing information. Per-job share of whole-community emissions benefits must not be used to cancel job electricity emissions.

## Market and legal safeguards

Directive (EU) 2024/825 (applicable from 27 September 2026) restricts ungrounded sustainability labels; qualifying schemes must have available terms and independent verification. An unverified self-awarded 'zero carbon' or 'fossil fuel free' stamp could mislead users. This prototype prominently overlays **PROPOSED / NOT CERTIFIED** rather than silently issuing a certificate. See also Directive (EU) 2023/1791 and Delegated Regulation (EU) 2024/1364 on data centre water and energy metrics.

## Status matrix

| Claim | Current status | Needed evidence |
|---|---|---|
| IT=4.6kW/resident | Model formula verified | Confirm census and installed power |
| 146kg+46kg free food | Conditional land/yield allocation | Production/delivery receipts, water approvals |
| Heat is fully reused | Not verified | Boundary heat meters, service contracts |
| Zero fossil fuel | Cannot claim: PHEV petrol + grid and upstream | Full fuel lifecycle and 24/7 energy records |
| Zero carbon | Cannot claim: model includes positive emissions | Accredited full GHG inventory and standards |
| No water use | Cannot claim: agricultural makeup/irrigation >0 | Site and basin water budgets |
| Per-AI job zero footprint | Cannot claim: no job measurement | Real compute-energy and environmental telemetry |
| Independently certified | NOT certified | External scheme and accredited conformity decision |

### Network and availability evidence (required before any customer assurance)
Ten-node resilience and Spectrum-XGS training are prospective planning models, not measured network availability. Any public guaranteed uptime or "seamlessly migrated identical VM" claim must disclose the protected GPU capacity class, tested guest/host/gpu compatibility, RPO/RTO, independent facility/fibre/common cause evidence, contracted power backup duration, monitoring period, and third-party audit. The 99.995% simulation is explicitly **NOT AN SLA**. Report hardware embodied emissions for new fibre and optical equipment in any audited carbon-footprint label.
