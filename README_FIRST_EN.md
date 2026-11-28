# ADDITIONAL RESEARCH MATERIAL: ORBITAL SPACE COMPUTING, HEAT CASCADE AND HOLLOW-CORE FIBRE

The newest integrated release includes 16-year Jiloca farm-heat extension scenarios, hypothetical SpaceXAI Starmind solar-array and radiator sizing, laser training throughput, latency, four-year orbital hardware renewal, direct rocket CO₂ and orbital collision/reentry sensitivity. These parameters are **prospective, not measured SpaceXAI hardware performance**. Uncertainties are explicit, and the model does not treat the advertised 1 million satellites as deployed spacecraft.

The 10-site *liquid-cooled GB300 NVL72* design stays at **45°C coolant inlet**, about **55°C nominal return**, and **zero central cooling heat pumps**. The baseline 4.6 kW IT per working-estimate resident is unchanged. The additional heat cascade is sized AFTER the primary promised community uses and still requires its own water rights, farm licences and supply resilience checks.

**China Telecom–YOFC–ZTE hollow-core fibre:** A 1,007.48 km trial reported 64 Tb/s **per direction** and 3.43 ms one-way latency. Faster optical propagation (~46% using the measured trial) reduces pure fibre propagation delay (~31%), *not* GPU computation or overall model-training time by 46%. The code calculates **unsurveyed** ten-site link latency savings and explicit synthetic training-step sensitivities without assuming procurement or extra bandwidth. A shorter Guangdong–Hong Kong commercial line does not establish a commercial 1,007 km network.

## Flat-root Windows procedure

- `01_RUN_COMPLETE_MODEL.bat` recalculates the complete existing hourly community/energy/finance/XGS comparison PLUS the V8 orbital+heat and hollow-core scenarios.
- `07_RUN_ORBITAL_HEAT_CASCADE_AND_HOLLOW_CORE.bat` recalculates only the new heat/orbital/hollow modules, which use NumPy and pandas from `requirements.txt`.
- `08_BUILD_JOURNAL_DRAFTS.bat` regenerates bilingual anonymous Word manuscripts and the separate author-title pages (requires optional `requirements.documents.txt`).
- `09_VERIFY_V8_FLAT.bat` audits the old and new flat-root outputs, with no external API.

## Journals and presentation

`Investigaciones Regionales – Journal of Regional Research` requires anonymous reviews, approximately 8,000-word maximum inclusive of contents, **double-spaced** text, an English and Spanish abstract approximately 100 words each, maximum five keywords, two-digit JEL classifications and numbered figures with separate >=300 dpi JPG files and source captions. The revised DOCX drafts use 12 pt Times New Roman, double-spacing, centered title/headings, justified main body and a **separate centered author page**. Figure files are supplied separately at 600 dpi. This meets primary *presentation* instructions, but the scientific work is NOT independently validated or ready to claim regulatory approval.

Research gaps include verified Spanish site populations, supplier thermal testing, agriculture water permits and biology, grid-connection approval, matched delivered training performance, true SpaceXAI payload data and complete lifecycle inventory. A comparison is not proof of commercial feasibility.

References for the optical test: CCTV (2026-11-08) https://www.cctvplus.com/news/20261108/8507396.shtml ; Xinhua (2026-11-11) https://en.ncsti.gov.cn/Latest/news/202611/t20261111_262697.html ; ZTE (2026) https://www.zte.com.cn/global/about/magazine/zte-technologies/2026/special-topic--full-band-otn-/special-topic--full-band-otn/application-outlook-for-terabit-hollow-core-fiber-optical-transp.html

---

# Direct warm-water GB300 engineering correction

This version uses ONLY liquid-cooled GB300 NVL72 for GPU/CPU/NVSwitch: 45 C nominal IT coolant INLET, approximately 55 C IT coolant RETURN. Manufacturer rack flow at 45 C is 177 L/min. The return is a heat-balance estimate from 90% of 135 kW TDP, not an OEM-certified return rating. 60 C is NOT validated. Neither the central GPU cooling loop nor the centralized farm/district heat baseline includes a heat pump. The model uses a separate heat exchanger with an illustrative 3 K approach; food safety, Legionella control and outlet temperatures require an independently engineered potable loop and possible backup booster. Some ancillary components still need supplemental air cooling. Use approved coolant/biocide only; chloramine in the GPU technical loop is not approved by evidence currently available.

# IMPORTANT ADDITION: Spectrum-XGS and multi-VM customer resilience (27 November 2026)

**Run from the flat root:** `04_RUN_SPECTRUM_XGS_AND_HA.bat` (Python 3 standard library only) or `python xgs_ha_model.py` followed by `python verify_xgs_ha.py`. This recalculates the complete ten-site conceptual fibre fabric, three frontier-training traffic screens, 30 link-failure cases, geographically separated HOT VM replica placement, battery/generator autonomy, estimated customer-service uptime, and incremental GPU-hour funding cost. Every source, input, and output remains at the *same directory root*, with no external API or credentials.

The program is already pre-run. Its **99.995% illustrative 2-replica uptime is NOT an SLA**. It protects only an assumed 10% of critical customer GPU-equivalents, requires a reserved 15% backup pool and assumes diversified carrier paths and hardware failover; an adverse correlated-failure case is much lower. Dense synchronous 31,464-GPU frontier model training is *NOT* supported by the proposed fibre quantities. See `SPECTRUM_XGS_MULTI_VM_ENGINEERING_NOTES.md`, `XGS_HA_MODEL_SUMMARY.json`, `XGS_TRAINING_BANDWIDTH_SCENARIOS.csv`, `XGS_CUSTOMER_VM_CONDITIONAL_UPTIME.csv`, and `B300_SURCHARGE_WITH_XGS_HA.csv`.

For **the complete weather + food + energy + emissions + community + GPU + XGS** run, use `01_RUN_COMPLETE_MODEL.bat` (requires NumPy/pandas per original requirements). For fast XGS-only recalc, use batch 04. For root/audit verification, batch 03. To compare the untouched release files with the SHA-256 inventory, use batch 05 (it will correctly report a mismatch after you deliberately edit assumptions or regenerate modified results). All model outputs are conditional; original logo remains unchanged and uncertified.

---

# Jiloca Digital Gardens — ten-site integrated community, B300 rentals and certification concept

**RESEARCH SCREEN — not metered operating data, an investment prospectus, an engineering permit, or an accredited environmental certificate.** Prepared 27 November 2026.

Repository: https://github.com/bcjohnjr/Jardines-Digitales-de-Rio-Jiloca

## FLAT deployment: no directory structure required

Every file in this distribution, including the 44.3 MB compressed historical weather input and the original project certification artwork, belongs in the **repository ROOT**. Do not copy a wrapper folder. The scripts locate data using `Path(__file__).resolve().parent`, never Windows drive letters or the current working directory. Recomputed outputs are written into the same flat root. The archive itself has **no internal directories**.

### Windows 11 / Python 3.11–3.14

1. Extract the ZIP **contents** to a single folder (or place the contents in the root of your GitHub clone).
2. Double-click `03_VERIFY_FLAT.bat` to verify the included archived results (no additional packages needed).
3. Double-click `02_RECALCULATE_GPU_SURCHARGE.bat` to instantly update GPU finance outputs from the last calculated model run.
4. Double-click **`01_RUN_COMPLETE_MODEL.bat`** to recompute 2010–2025 hourly energy/heat/cooling dispatch, two farm land-use scenarios, full year-by-year carbon and cost ledgers, then the B300 surcharge outputs. This installs the listed NumPy and pandas requirements if needed. The full run is compute-intensive, not the same as the fast surcharge audit.
5. Open `AI_USER_DISCLOSURE_PROTOTYPE.html` in any browser to see the proposed AI end-user footprint display. It uses the supplied image file and makes NO zero-impact or official-certification claim.

You can alternatively run from Command Prompt/PowerShell in the root:

```
python -m pip install -r requirements.txt
python -u jiloca_circular_model.py
python -u b300_surcharge_certification.py
python -u verify_flat_package.py
```

## What the model includes

- Ten population-weighted nodes, exact 4.6 kW IT per working-estimate resident (14,097 working-estimate people; 64.8462 MW IT). **Population is not a verified official census**.
- At every node, free annual delivery of 146 kg greenhouse produce and 46 kg seafood per person, after 15% crop/processing-loss allowances. Community-first greenhouse area ~100,890 m²; recirculating aquaculture area ~95,362 m² across the network. The optional 600,000 m² commercial greenhouse case is separately modelled and can lack enough process heat (~37.84 GWh/y direct-temperature/heat demand shortfall in current scenario).
- Free EV/PHEV vehicle provision, public charging and domestic hot water; discounted alfalfa/hay/grain and segregated food-safe product drying, digestate drying and lower-cost organic fertilizer, UCO payments to residents/restaurants, biogas and plant-waste collection, backup engine with 33% minimum liquid pilot when blending biogas (UNVERIFIED hardware assumption), PV/wind/batteries, grid imports/exports, and a conditional multi-sector CO₂e ledger.
- Permitted and fully dosed Asparagopsis assumed for a 2,100-head enrolled herd; separately saline scrubber with nutrient-transfer assumption. 75% enteric methane suppression is **scenario-specific**, not a farm measurement or proven for all cattle/feed regimes. Biogas/pilot engine + optional bottoming cycle is **not** an established combined-cycle turbine system.
- Resized agricultural dryer / night PVT thermal sink model at 55 °C, with 3 °C hot-weather penalty, one of four dryer air banks unavailable and quiet overnight fans. **Hardware and temperature grade require supplier approval, and generator/grid capacities need connection studies.** No direct Jiloca river thermal discharge is assumed; actual freshwater use includes food and feed facilities.

## B300 GPU-hour financing — see `gpu_finance_assumptions.json`

Reference: Lenovo liquid-cooled NVIDIA GB300 NVL72 racks with **72 B300 GPUs per 135-kW rack**. A **12% non-GPU IT power reserve** is assumed. The 10 sites yield **437 complete liquid-cooled racks and 31,464 B300 GPUs**. 45°C rack liquid inlet, ~54.84°C inferred return at 177 L/min and ~121.5kW rack liquid heat; 60°C return is NOT OEM-validated. The ~10% residual air heat still requires an appropriate air-side management path. No air-cooled DGX B300 units are included.

Default billable utilisation 75%, availability 99.5%, collection/royalty deduction 10%, mean historical year 8,766 hours (four leap years from 2010–2025). The base *incremental rental price* is:

`Annual programme cost / (whole B300 GPUs × 8766 × uptime × billable utilisation × (1 − royalty deduction))`

Outputs: `B300_NODE_FLEET.csv`, `B300_FUNDING_BOUNDARIES.csv`, `B300_SURCHARGE_SENSITIVITY.csv`, and individual modelled disclosure JSON files. Costs exclude GPU and ordinary IT facility CAPEX, land/permits, some labor/fish feed/inputs, environmental audit and any unverified baseline cost savings; all prices are assumptions, not bids.

Three cost boundaries are reported and **must not be conflated**:

1. `community_programme_direct`: annualized identifiable community capital items + associated OPEX – paid agricultural and fertilizer sales. Does not include compute hardware, and does not credit shared grid-export revenue.
2. `community_plus_25pct_shared_energy`: the above plus an **illustrative, discretionary 25%** of separately identified shared-energy capital and ongoing energy OPEX. This is NOT a causal allocation or measured cost attribution. Adjust fractions in `gpu_finance_assumptions.json`.
3. `all_known_network_cost`: the complete original model's conditional annual net network cost (energy infrastructure, some fuel and farms), including its own grid-export and agricultural revenues; still omits important expenses.

Surcharge sensitivity includes 50%, 65%, 75%, 85%, and 95% utilisation, plus a separate 15% contingency column. Taxes, provider margins, payment risks and GPU price depreciation are **not included**.

## Carbon/water accounting and certification integrity

- The baseline reductions are **conditional, system-wide counterfactual avoided CO₂e**. They **do not imply actual zero emissions**. All grid-import, battery embodied, renewable LCA, biofuel, methane and vehicle categories in the original model retain their limitations.
- The draft water measure is **gross aquaculture makeup + greenhouse irrigation + saline seaweed makeup**, scaled per B300 billable hour solely to illustrate resource burden. It is NOT actual water consumption, not the legally-defined data-centre WUE, and not a verified AI-request footprint.
- The supplied certification mark is copied **unchanged** and shown with a large **PROPOSED / NOT CERTIFIED** banner in the demo. No organization has accredited it and it must not be used in real marketing as a zero-carbon or fossil-free assurance without evidence and a qualifying independent certification scheme.
- No AI job-level energy, water or location/market Scope 2 measurements have been collected; the prototype shows these values as **NOT MEASURED** rather than 0.

See `CERTIFICATION_PROTOCOL.md`, `RESEARCH_REFERENCES.md`, `LIMITATIONS_AND_DATA_GAPS.md` and `GITHUB_UPLOAD.txt`.

## V7.1 extra three-way comparison and household value

Run `06_RUN_DIRECT_WATER_TRIPLE_COMPARISON.bat` to regenerate the corrected model, 4-year hardware refresh, matched Spanish gas and grid mega data center comparators, SpaceX Starmind sensitivity and household and commercial premium tables. `triple_comparison_households.py` and `triple_comparison_assumptions.json` are flat root files and use Python standard library. The gas comparator represents **matched 64.8462 MW IT services**, not full deployment of a 300MW gas campus. SpaceX has only conditional FCC radio authority: no existing million-satellite operating fleet or verified per-module costs. The space per-module GPU-equivalent and power assumptions are hypothetical.

The approximately 55C rack return supports DIRECT secondary heat transfer where a load tolerates ~52C after heat exchanger approach. The main thermal model accounts heat ENERGY, not end-use minimum temperature. On-site heat boosters for regulated domestic hot water or specialized meat drying, if necessary, are unpriced and NOT assigned to the GPU cooling system. The model **must not** claim that chloramine is vendor-approved for technical rack coolant.

## Optional manuscript drafts and 600-dpi figures

`WORKING_MANUSCRIPT_JARDINES_VS_SPANISH_MEGA_VS_SPACEXAI_EN.docx` and `BORRADOR_JARDINES_FRENTE_A_MEGA_GAS_Y_SPACEXAI_ES.docx` are not final journal manuscripts. To regenerate after running the model: `python -m pip install -r requirements.documents.txt && python generate_jiloca_draft.py`. Optional charts: `python -m pip install -r requirements.figures.txt && python make_manuscript_figures.py`. Figures are at the root and are annotated as conditional model estimates.
