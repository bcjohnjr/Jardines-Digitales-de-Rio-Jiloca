#!/usr/bin/env python3
"""Create an OFFLINE experimental eco-disclosure with an explicit unverified banner."""
from pathlib import Path
import json,html
ROOT=Path(__file__).resolve().parent

def generate():
    m=json.loads((ROOT/'AI_USER_ENVIRONMENTAL_DISCLOSURE_PROTOTYPE.json').read_text(encoding='utf-8'))
    w=m['modelled_gross_farm_RAS_seaweed_water_makeup_and_irrigation_L_per_billable_GPU_hour_NOT_water_consumption']
    annual=m['conditional_partial_project_emissions_tCO2e_yr']
    imp=float(m.get('network_annual_grid_import_GWh_16year_mean',0))
    exp=float(m.get('network_annual_grid_export_GWh_16year_mean',0))
    avoided=m['conditional_multisector_comparator_avoided_tCO2e_yr']
    svg=html.escape(m['mark_file'],quote=True)
    xgs_path=ROOT/'XGS_HA_MODEL_SUMMARY.json'
    xgs=json.loads(xgs_path.read_text(encoding='utf-8')) if xgs_path.exists() else None
    t='''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Jiloca Digital Gardens — Proposed AI sustainability disclosure</title>
<style>
:root{color-scheme:light}*{box-sizing:border-box}body{font-family:system-ui,-apple-system,Segoe UI,sans-serif;background:#f3f6f7;color:#193044;margin:0;padding:24px}
main{max-width:950px;margin:auto;background:white;border-radius:20px;box-shadow:0 6px 40px #15324915;overflow:hidden}
header{background:#053556;color:white;padding:28px 36px}header h1{margin:0 0 8px}header p{margin:0;color:#d2e7ec}
.warning{background:#fff0bf;color:#553d00;padding:15px 32px;border-bottom:1px solid #e8cb6a;font-weight:800;letter-spacing:.02em}
section{padding:25px 32px}.hero{display:flex;gap:26px;align-items:center}.hero img{width:205px;height:205px;object-fit:contain;opacity:.76;flex-shrink:0}
.hero h2{margin-top:0}.hero p{line-height:1.55}.metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:13px}
.metric{background:#f5f8f8;border:1px solid #dce5e5;padding:20px;border-radius:12px}.metric small{display:block;color:#567;line-height:1.3}.metric strong{display:block;font-size:1.55rem;margin:10px 0}
section h2{font-size:1.1rem}.unknown{color:#8b3100}details{margin-top:18px;border-top:1px solid #dbe5e7;padding-top:12px}summary{cursor:pointer;font-weight:600}
footer{background:#f5f8f8;padding:22px 32px;font-size:.88rem;line-height:1.45}a{color:#146181}
@media(max-width:600px){body{padding:8px}header,.warning,section,footer{padding:18px}.hero{display:block}.hero img{width:140px;height:140px}}
</style></head>
<body><main><header><h1>Digital Gardens &amp; Farms — AI-use environmental information</h1><p>Research interface prototype · Jiloca ten-site network</p></header>
<div class="warning">PROPOSED LABEL · NOT CERTIFIED · NO INDEPENDENT AUDIT · DO NOT DISPLAY AS AN APPROVED ZERO-CARBON MARK</div>
<section class="hero"><img src="__LOGO__" alt="Unmodified Digital Gardens and Farms proposed certification artwork"><div>
<h2>Environmental disclosure, not an assurance of zero impact</h2>
<p>Below are prospective model estimates for an unbuilt ten-site network. No specific AI query has been metered. The logo is supplied by the research project and is displayed here only as an <strong>unverified concept</strong>.</p></div></section>
<section><h2>Research model — network-level indicators</h2><div class="metrics">
<div class="metric"><small>B300 GPUs in planned whole systems</small><strong>__GPUS__</strong><small>Based on 132-kW liquid-cooled GB300 NVL72 racks; 10% other-IT reserve</small></div>
<div class="metric"><small>Routine data-centre cooling water consumption — DESIGN TARGET</small><strong>0 L/year (modelled)</strong><small>Closed-loop liquid cooling, non-evaporative dryers and PVT; unbuilt, unmetered; NOT verified whole-facility WUE.</small></div>
<div class="metric"><small>Annual network grid balance — CURRENT BASE MODEL</small><strong>__IMP__ GWh imported / __EXP__ GWh exported</strong><small>Net grid importer; NOT eligible for annual “net locally powered” claim in the present baseline. Solar/wind expansion sensitivity is a hypothetical separate study.</small></div>
<div class="metric"><small>Separate community farming water input per assumed billable B300 GPU-hour</small><strong>__WATER__ L</strong><small>Indicative gross agricultural water input, NOT data-centre WUE and NOT consumptive-use measurement</small></div>
<div class="metric"><small>Partially accounted project emissions per year</small><strong>__CARBON__ tCO₂e</strong><small>Conditional model only; excludes major incomplete lifecycle categories</small></div>
<div class="metric"><small>Avoided emissions vs specified multisectional counterfactual</small><strong>__AVOIDED__ tCO₂e/yr</strong><small>NOT zero emissions or an offset against the preceding figure</small></div>
</div></section>
<section><h2>Your individual AI-use footprint</h2><div class="metrics">
<div class="metric"><small>Electricity per AI request</small><strong class="unknown">Not measured</strong></div>
<div class="metric"><small>Water attributable to AI request</small><strong class="unknown">Not measured</strong></div>
<div class="metric"><small>Location-based / market-based CO₂e</small><strong class="unknown">Not verified</strong></div>
<div class="metric"><small>Useful waste heat attributed to this compute</small><strong class="unknown">Not measured</strong></div>
</div><details><summary>What must be audited before a real label can be issued?</summary><p>Facility electricity and grid-carbon data, contractual energy attributes, GPU/AI workload energy-metering, direct and indirect water withdrawals and consumption, cooling/heat reuse meters, life-cycle emissions, waste-fuel chain of custody, third-party compliance monitoring, and a public corrective-action process.</p></details></section>
<footer>Prototype sources: <a href="https://ghgprotocol.org/scope-2-guidance">GHG Protocol Scope 2</a>, <a href="https://eur-lex.europa.eu/eli/reg_del/2024/1364/oj">EU 2024/1364 data-centre metrics</a>, <a href="https://eur-lex.europa.eu/eli/dir/2024/825">EU 2024/825 sustainability labels</a>. See <code>CERTIFICATION_PROTOCOL.md</code> for safeguards.</footer>
</main></body></html>'''
    for key,value in {'__LOGO__':svg,'__GPUS__':f'{m["B300_GPUs_assumed"]:,}',
      '__WATER__':f'{w:.2f}','__IMP__':f'{imp:.1f}','__EXP__':f'{exp:.1f}','__CARBON__':f'{annual:,.0f}','__AVOIDED__':f'{avoided:,.0f}'}.items():t=t.replace(key,value)
    if xgs:
        hot=next(x for x in xgs['conditional_uptime'] if x['active_geo_separated_replicas']==2 and x['meaning'].startswith('Multi-site'))
        xgs_block=(f'<section><h2>Geographically redundant customer VM service — hypothetical planning scenario</h2>'
          f'<div class="metrics"><div class="metric"><small>Protected GPU-equivalent serving capacity, not entire rental fleet</small>'
          f'<strong>{xgs["protected_critical_customer_GPU_equivalents"]:,}</strong><small>Pre-running copies placed in other Jiloca nodes; 15% of GPU capacity reserved as potential spare</small></div>'
          f'<div class="metric"><small>Two active geographically separate replicas — annual customer uptime SCREEN</small>'
          f'<strong>{hot["conditional_annual_uptime_percent"]:.4f}% (modelled)</strong><small>NOT MEASURED · NOT AN SLA · depends on unverified shared outages, grid backup, distinct fibre routes, state replication and traffic steering</small></div>'
          f'<div class="metric"><small>Dense all-GPU frontier-model training feasibility</small><strong class="unknown">Not demonstrated</strong>'
          f'<small>Current illustrative physical ring is bandwidth-limited; vendor test necessary</small></div></div></section>')
        t=t.replace('<section><h2>Your individual AI-use footprint',xgs_block+'\n<section><h2>Your individual AI-use footprint')
    (ROOT/'AI_USER_DISCLOSURE_PROTOTYPE.html').write_text(t,encoding='utf-8')
    print('[LABEL] Wrote offline PROPOSED / NOT CERTIFIED mock-up')
if __name__=='__main__':generate()
