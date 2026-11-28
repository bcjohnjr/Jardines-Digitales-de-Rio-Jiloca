# V7.1 direct-liquid-cooling correction (no central heat pumps)

## Vendor reference
The liquid-cooled Lenovo NVIDIA GB300 NVL72 rack has 72 B300 GPUs and approximately 135 kW nominal rack TDP (vendor basis). OEM says ~90% of heat is transferred to liquid, ~10% to air. The manufacturer publishes 177 L/min required rack liquid flow at 45°C rack inlet, with 18.4 psi rack pressure drop. Basic heat capacity yields 121.5 kW/(177 L/min / 60 * 4.186 kJ/kg/K) ~9.84 K temperature rise, hence ~54.8°C outlet. The model assumes a 55°C rack return and 3 K secondary exchanger approach; actual capacity depends on load, fluid properties, flow, CDU temperatures and OEM sign-off. 60°C return is NOT an approved set point. A 45°C facility-side header is not guaranteed to deliver 45°C to chips through a CDU: account for exchanger approach.

## Cascades
Use heat directly where an end use accepts the available secondary temperature (nominally <=52°C after 3 K approach): greenhouses, appropriately designed lower-temperature dryers, low-temperature hydronic heating, RAS. Do not equate thermal energy sufficiency with temperature suitability. Some drying products (especially meat) need validated sanitary temperature/process controls. Domestic hot water must comply with Spain's Legionella regulation (RD 487/2022 as amended); warm GPU-return coolant is isolated and does not directly circulate as potable water. Supplementary independent hot-water disinfection/booster energy and cost remain an unpriced feasibility item. Optional customer-owned heat pumps are *not* Jiloca equipment.

## Chemistry
Use OEM-approved technical-loop coolant/biocide/corrosion inhibitors, monitoring and filtration. Chloramine is not supported as a blanket GPU-loop treatment option by this manufacturer document and must NOT be injected in the GPU loop without written vendor approval; potable loops have independent treatment.

## Effect of correction
All central heat-pump electricity demand and compressor heat are removed. Thermal-source use equals direct useful heat, not heat-pumped useful heat. Every electricity, thermal, carbon and cost CSV must be regenerated from a clean run. Heat rejection at dryer/PVT receives a 3 K exchanger approach penalty. Safety and resilience remain conditional until supplier-certified plant design and full water commissioning.
