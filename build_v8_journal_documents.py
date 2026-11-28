#!/usr/bin/env python3
"""Rebuild bilingual, anonymous double-spaced research drafts plus separate centered author pages.
Pure formatting + additions; source V7 paragraphs remain present (with source data).
Journal: Investigaciones Regionales / Journal of Regional Research (accessed Nov 2026).
"""
from pathlib import Path
from docx import Document
from docx.shared import Cm, Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import json, csv, re
R=Path(__file__).resolve().parent
CAS=json.loads((R/'HEAT_CASCADE_SUMMARY.json').read_text(encoding='utf-8'))
ORB=json.loads((R/'V8_INTEGRATED_SUMMARY.json').read_text(encoding='utf-8'))['orbital']
AUD=json.loads((R/'HOLLOW_CORE_TECHNOLOGY_AUDIT.json').read_text(encoding='utf-8'))

def fmt_doc(d):
 sec=d.sections[0];sec.top_margin=Cm(2.5);sec.bottom_margin=Cm(2.5);sec.left_margin=Cm(2.5);sec.right_margin=Cm(2.5)
 normal=d.styles['Normal'];normal.font.name='Times New Roman';normal.font.size=Pt(12)
 normal.paragraph_format.line_spacing=2
 normal.paragraph_format.space_before=Pt(0);normal.paragraph_format.space_after=Pt(0)
 normal.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
 for sty,size in [('Title',15),('Heading 1',13),('Heading 2',12)]:
  st=d.styles[sty];st.font.name='Times New Roman';st.font.size=Pt(size);st.font.bold=True
  st.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.CENTER
  st.paragraph_format.line_spacing=2
  st.paragraph_format.space_before=Pt(10);st.paragraph_format.space_after=Pt(5)
 # Page number only; no author identifying information in anonymized copy
 p=sec.footer.paragraphs[0];p.alignment=WD_ALIGN_PARAGRAPH.RIGHT
 p.add_run('Jardines Digitales — research draft  |  ')
 field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');p._p.append(field)

def para(d,text,style=None,align=None):
 p=d.add_paragraph(style=style)
 p.add_run(text)
 p.alignment=align or WD_ALIGN_PARAGRAPH.JUSTIFY
 return p

def h(d,text,level=1):return d.add_heading(text,level)

def figure(d,num,stem,caption,source):
 p=d.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER
 p.paragraph_format.keep_together=True
 p.add_run().add_picture(str(R/(stem+'.jpg')),width=Cm(14.5))
 p=d.add_paragraph(style='Caption');p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
 p.paragraph_format.line_spacing=1.3
 x=p.add_run(f'Figure {num}. {caption} Source: {source}')
 x.italic=True;x.font.size=Pt(10)

def abstract(d,title,body):
 h(d,title,1);p=para(d,body);p.paragraph_format.keep_together=True

def main(lang):
 eng=lang=='en'
 base=R/('WORKING_MANUSCRIPT_JARDINES_VS_SPANISH_MEGA_VS_SPACEXAI_EN.docx' if eng else 'BORRADOR_JARDINES_FRENTE_A_MEGA_GAS_Y_SPACEXAI_ES.docx')
 src=Document(base);orig=src.paragraphs
 d=Document();fmt_doc(d)
 if eng:
  title='Jardines Digitales versus a Spanish Gas-Powered Mega Data Center and SpaceXAI Starmind: Cooling, Community Benefits and Orbital AI'
  abstract_en=('A ten-site distributed AI and agricultural system in Spain’s Jiloca corridor is compared with gas-fired and grid-connected mega data centers and prospective SpaceX orbital computing. The scenario assigns 4.6 kW of liquid-cooled IT capacity per resident. Sixteen years of meteorological inputs support coupled electricity, heat-cascade and community-benefit screening. Conditional selected-sector emissions reductions, household service values and commercial farm output are reported with explicit boundaries. Orbital launch, solar-array, radiator, collision and laser-network assumptions are treated as unverified. A new hollow-core fibre trial motivates latency sensitivity, not a measured improvement in AI training. These results remain prospective and require field verification.')
  abstract_es=('Se comparan diez centros de IA integrados con agricultura en el corredor del Jiloca con megacentros españoles de gas y red eléctrica y con computación orbital hipotética. El diseño asigna 4,6 kW informáticos por residente mediante refrigeración líquida directa. Se analizan dieciséis años de meteorología, intercambios eléctricos y una cascada de calor para ampliar invernaderos y acuicultura. Las reducciones de emisiones y los beneficios domésticos son condicionales y se limitan a sectores definidos. Las hipótesis orbitales y las mejoras de latencia por fibra de núcleo hueco no representan prestaciones comerciales demostradas. Se requieren permisos, mediciones y auditorías independientes antes de certificar el proyecto.')
 else:
  title='Jardines Digitales frente a un megacentro de datos de gas en España y SpaceXAI Starmind: refrigeración, beneficios rurales e IA orbital'
  abstract_en=('A ten-site distributed AI and agricultural system in Spain’s Jiloca corridor is compared with gas-fired and grid-connected mega data centers and prospective SpaceX orbital computing. The model allocates 4.6 kW of liquid-cooled IT capacity per resident and uses sixteen years of meteorological inputs to evaluate energy balances, heat cascades and community benefits. Carbon reductions and household savings are conditional, with explicit boundaries. The orbital scenario examines hypothetical laser networking, launch emissions, radiators, solar arrays and collision risks. Hollow-core optical fibre is evaluated for potential latency reductions, without assuming faster training. Field measurements, supplier validation and independent audits remain necessary.')
  abstract_es=('Se comparan diez centros de IA integrados con agricultura en el corredor del Jiloca con megacentros españoles alimentados con gas o electricidad de red y con computación orbital hipotética. Se asignan 4,6 kW informáticos por residente mediante refrigeración líquida directa. Dieciséis años de meteorología permiten evaluar energía, beneficios comunitarios y ampliaciones agrícolas por cascada térmica. Las reducciones de emisiones y el ahorro doméstico son condicionales. La comparación orbital incluye láseres, lanzamientos, refrigeración, paneles solares y riesgos de colisión. Se evalúa la posible disminución de latencia mediante fibra de núcleo hueco, sin asumir mejoras de entrenamiento verificadas. Siguen pendientes mediciones, permisos y auditorías.')
 d.add_heading(title,0)
 abstract(d,'Abstract',abstract_en)
 abstract(d,'Resumen',abstract_es)
 para(d,'Keywords: distributed AI; regional development; heat recovery; rural agriculture; orbital computing' if eng else 'Palabras clave: IA distribuida; desarrollo regional; recuperación de calor; agricultura rural; computación orbital')
 para(d,'JEL classification: O33; Q56; R11; L86' if eng else 'Clasificación JEL: O33; Q56; R11; L86')
 para(d,'Research draft — physically unverified projections; not a certification or deployment permit.' if eng else 'Borrador científico — proyecciones pendientes de validación física; no constituye certificación ni permiso.')
 # Existing body from first substantive research heading to (but excluding) references, editorial/declarations.
 en_stop='References and primary data';es_stop='Referencias principales'
 start=5
 for i in range(start,len(orig)):
  p=orig[i]
  if p.text in [en_stop,es_stop,'Declarations and outstanding validations','Estado editorial']:
   break
  if p.style.name.startswith('Heading'):
   h(d,p.text,1)
   if eng and p.text.startswith('Table 1.') and src.tables:
    st=src.tables[0]
    nt=d.add_table(rows=len(st.rows),cols=len(st.columns));nt.style='Table Grid';nt.alignment=WD_TABLE_ALIGNMENT.CENTER
    for i,ro in enumerate(st.rows):
     for j,cell in enumerate(ro.cells):
      nt.cell(i,j).text=cell.text
      for q in nt.cell(i,j).paragraphs:
       q.alignment=WD_ALIGN_PARAGRAPH.LEFT;q.paragraph_format.line_spacing=1.0
       for rr in q.runs:rr.font.name='Times New Roman';rr.font.size=Pt(9)
    ca=para(d,'Source: conditional Jiloca matched-computing and orbital scenario outputs.');ca.paragraph_format.line_spacing=1.2
   continue
  if not p.text.strip():
   # Existing comparison table is handled explicitly below.
   continue
  para(d,p.text)
  if (eng and i==13) or (not eng and i==9):
   h(d,'Heat cascading and additional farm output' if eng else 'Cascada térmica y producción agrícola adicional',2)
   if eng:
    para(d,f'After household water, core greenhouses, recirculating aquaculture, digestate handling and agricultural drying are served, the hourly surplus-heat screen permits an additional {CAS["additional_gh_m2"]/10000:.2f} ha of greenhouses and {CAS["additional_RAS_m2"]/10000:.2f} ha of aquaculture. Gross production is approximately {CAS["additional_gh_gross_t_yr"]:,.0f} t/y of produce and {CAS["additional_RAS_gross_t_yr"]:,.0f} t/y of seafood, subject to yield assumptions. This would recover another {CAS["incremental_useful_heat_MWh_per_yr"]/1000:.1f} GWh/y, but would require approximately {CAS["additional_freshwater_input_m3_yr"]:,.0f} m³/y of additional water inputs, unverified local supplies, added electricity and €{CAS["added_capex_eur"]/1e6:.1f} million illustrative capital expenditure. The thermal grade sequence 55→52→40→30→22°C is conceptual, not a detailed heat-exchanger specification. A year-round heating test, not annual waste-heat totals alone, determines the viable area. Extra food produced for sale is distinct from the free annual resident allocations.')
   else:
    para(d,f'Tras atender el agua caliente, los invernaderos y la acuicultura iniciales, el secado agrícola y el digestato, el modelo horario permite ampliar aproximadamente {CAS["additional_gh_m2"]/10000:.2f} ha de invernaderos y {CAS["additional_RAS_m2"]/10000:.2f} ha de acuicultura. La producción bruta potencial asciende a {CAS["additional_gh_gross_t_yr"]:,.0f} t/año de hortalizas y {CAS["additional_RAS_gross_t_yr"]:,.0f} t/año de productos acuáticos; son rendimientos supuestos. La expansión aprovecha otros {CAS["incremental_useful_heat_MWh_per_yr"]/1000:.1f} GWh/año, pero requiere aproximadamente {CAS["additional_freshwater_input_m3_yr"]:,.0f} m³/año de nuevas aportaciones de agua y una inversión ilustrativa de {CAS["added_capex_eur"]/1e6:.1f} millones de euros. La cascada 55→52→40→30→22 °C es conceptual; el suministro real depende de los intercambiadores y de la calefacción invernal. La producción comercial adicional no debe confundirse con los alimentos gratuitos comprometidos.')
  if (eng and i==22) or (not eng and i==18):
   h(d,'Orbital solar, radiators, lasers and collision sensitivity' if eng else 'Escenarios orbitales: paneles, radiadores, láseres y colisiones',2)
   central=next(s for s in ORB if s['scenario']=='central_unverified')
   if eng:
    para(d,f'The central unverified SpaceXAI sensitivity matches {central["matched_IT_MW"]:.2f} MW of terrestrial IT power through {central["satellites_required"]} hypothetical compute spacecraft. It requires roughly {central["solar_array_area_m2_per_satellite"]:,.0f} m² of photovoltaics and {central["radiator_area_m2_per_satellite"]:,.0f} m² of thermal radiators per satellite, with assumptions about sunlight/eclipse duration, electrical efficiency and radiator temperature. Full orbital replacement every four years implies around {central["annualized_launches_for_full_replacement_screen"]:.1f} annualized launches in the central payload assumption, and approximately {central["rocket_CO2_t_per_year_screen"]:,.0f} tonnes/y of direct rocket CO₂; non-CO₂ atmospheric effects remain unquantified. Optical inter-satellite bandwidth, routing and topology are modelled as ranges, not deployed specifications. Collision, loss of control and re-entry probabilities are risk sensitivities, not reliable forecasts of actual debris casualties.')
   else:
    para(d,f'El caso orbital central —no verificado— iguala {central["matched_IT_MW"]:.2f} MW informáticos terrestres mediante {central["satellites_required"]} módulos hipotéticos. Cada uno necesitaría aproximadamente {central["solar_array_area_m2_per_satellite"]:,.0f} m² fotovoltaicos y {central["radiator_area_m2_per_satellite"]:,.0f} m² de radiadores, según hipótesis de eclipses, eficiencia, temperatura y orientación. Una renovación íntegra cada cuatro años requeriría unos {central["annualized_launches_for_full_replacement_screen"]:.1f} lanzamientos anuales equivalentes y emitiría unas {central["rocket_CO2_t_per_year_screen"]:,.0f} t de CO₂/año directamente de cohetes; se excluyen otros forzamientos atmosféricos. La capacidad de enlaces ópticos entre satélites y los riesgos de colisión y reentrada son escenarios, no características operativas demostradas.')
   h(d,'Prospective hollow-core fibre for terrestrial training links' if eng else 'Fibra óptica de núcleo hueco para enlaces terrestres de entrenamiento',2)
   if eng:
    para(d,'A November 2026 China Telecom–YOFC–ZTE demonstration transmitted 64 Tb/s simultaneously in each direction across 1,007.48 km of hollow-core optical fibre, with 3.43 ms measured one-way propagation (CCTV, 2026; Xinhua, 2026). Carrying light mainly through air increases propagation velocity by roughly 46% relative to a 200,000 km/s solid-core assumption, cutting propagation delay about 31%; neither percentage represents an observed AI-training speed-up. On Jiloca’s unsurveyed 10–100 km routes the implied one-way saving is only approximately 0.016–0.157 ms. Faster propagation could benefit latency-bound collective operations, but cannot resolve insufficient link bandwidth, GPU computation time, or network synchronisation. A shorter commercial Guangdong–Hong Kong link has been reported, but the 1,007 km demonstration remains a trial. We therefore model hollow-core fibre as an unpriced sensitivity alongside Spectrum-XGS, not a currently procured backbone or guaranteed frontier-training capability (ZTE, 2026).')
   else:
    para(d,'En noviembre de 2026 China Telecom, YOFC y ZTE comunicaron una demostración de fibra de núcleo hueco de 1.007,48 km con 64 Tb/s simultáneos en cada sentido y 3,43 ms de propagación unidireccional (CCTV, 2026; Xinhua, 2026). La propagación óptica por aire aumenta la velocidad aproximadamente un 46 % respecto a la hipótesis convencional de 200.000 km/s y reduce el retardo alrededor del 31 %; esto no supone una mejora demostrada del 46 % en el entrenamiento de IA. En las rutas conceptuales de 10–100 km del Jiloca, el ahorro sería de unos 0,016–0,157 ms por trayecto. Podría favorecer operaciones distribuidas limitadas por latencia, pero no resuelve la falta de ancho de banda, el tiempo de cálculo ni la sincronización. También se ha comunicado una línea comercial más corta entre Guangdong y Hong Kong; la demostración de 1.007 km sigue siendo una prueba. Se incluye como sensibilidad sin precio comercial, no como despliegue confirmado de Spectrum-XGS (ZTE, 2026).')
 # Ensure figures appear in text with descriptive sources, as required by journal.
 h(d,'Figures' if eng else 'Figuras',1)
 captions_en=[('FIG_01_SELECTED_SECTOR_CO2_600dpi','Conditional selected-sector carbon accounting (not a territorial inventory).','Jiloca model, 2010–2025 scenario.'),('FIG_02_THREE_WAY_COSTS_600dpi','Three-way matched-compute cost comparison with unverified orbital assumptions.','Jiloca economic and orbital scenario outputs.'),('FIG_03_HOUSEHOLD_IN_KIND_VALUE_600dpi','Household in-kind services valued at assumed retail prices.','Jiloca household-benefit scenario.'),('FIG_04_HEAT_CASCADE_EXPANSION_600dpi','Residual heat and the additional firm-heating constraint.','V8 hourly heat-cascade calculation.'),('FIG_05_ORBITAL_SOLAR_RADIATORS_600dpi','Orbital PV and radiator area under three assumed spacecraft scenarios.','V8 physical orbital sensitivity.')]
 captions_es=[('FIG_01_SELECTED_SECTOR_CO2_600dpi','Emisiones condicionales en sectores seleccionados, no un inventario territorial.','Modelo del Jiloca, escenario 2010–2025.'),('FIG_02_THREE_WAY_COSTS_600dpi','Costes de tres alternativas, con hipótesis orbitales no verificadas.','Modelos económicos y orbitales del Jiloca.'),('FIG_03_HOUSEHOLD_IN_KIND_VALUE_600dpi','Valor anual de servicios domésticos en especie según precios supuestos.','Modelo de beneficios familiares del Jiloca.'),('FIG_04_HEAT_CASCADE_EXPANSION_600dpi','Calor residual y necesidad adicional de calefacción firme.','Cálculo horario de cascada térmica V8.'),('FIG_05_ORBITAL_SOLAR_RADIATORS_600dpi','Superficies solares y de radiadores para tres hipótesis orbitales.','Análisis físico orbital V8.')]
 for n,(stem,cap,source) in enumerate(captions_en if eng else captions_es,1):figure(d,n,stem,cap,source)
 h(d,'Bibliographical references' if eng else 'Referencias bibliográficas',1)
 refs=[p.text for p in orig if p.text.startswith(('Lenovo','ASHRAE','Gobierno de España','U.S. Federal','Reuters','Li,','Bastounis','Piracci','Teisl','Jiloca Digital Gardens','BOE.','FCC (','Li y'))]
 refs+= ['China Central Television (CCTV). (2026, November 8). China completes world’s first 1,000-km hollow-core optical fiber bidirectional real-time transmission test. https://www.cctvplus.com/news/20261108/8507396.shtml',
 'Xinhua. (2026, November 11). China completes 1,000-km hollow-core fiber transmission verification. https://en.ncsti.gov.cn/Latest/news/202611/t20261111_262697.html',
 'ZTE Corporation. (2026). Application outlook for terabit hollow-core fiber optical transport systems. https://www.zte.com.cn/global/about/magazine/zte-technologies/2026/special-topic--full-band-otn-/special-topic--full-band-otn/application-outlook-for-terabit-hollow-core-fiber-optical-transp.html']
 for x in sorted(set(refs),key=lambda x:x.casefold()):
  p=para(d,x);p.paragraph_format.left_indent=Cm(.7);p.paragraph_format.first_line_indent=Cm(-.7)
 h(d,'Remaining checks before journal submission' if eng else 'Comprobaciones pendientes antes del envío',1)
 para(d,'Although the layout follows the journal’s anonymous, double-spaced requirements, supplier qualification, official village populations, hydrological permissions, mass-balanced carbon inventory, real GPU compute matching, and independent orbital cost/collision data remain unresolved. The experimental hollow-core demonstration does not guarantee training acceleration.' if eng else 'Aunque la presentación respeta el anonimato y el interlineado doble, quedan pendientes la validación del fabricante, la población oficial desglosada, los permisos de agua, el inventario completo de emisiones, la comparación de capacidad informática real y datos orbitales independientes. La prueba de fibra de núcleo hueco no garantiza mayor rendimiento de entrenamiento.')
 dest=R/('JARDINES_DIGITALES_V8_EN_ANONYMOUS_JOURNAL.docx' if eng else 'JARDINES_DIGITALES_V8_ES_ANONIMO_REVISTA.docx')
 d.save(dest)
 print('[DOC]',dest, 'paragraphs',len(d.paragraphs));return dest

def titlepage(lang):
 eng=lang=='en';d=Document();fmt_doc(d)
 title='Jardines Digitales versus a Spanish Gas-Powered Mega Data Center and SpaceXAI Starmind: Cooling, Community Benefits and Orbital AI' if eng else 'Jardines Digitales frente a un megacentro de datos de gas en España y SpaceXAI Starmind: refrigeración, beneficios rurales e IA orbital'
 d.add_heading(title,0)
 for x in (['Separate author information — do not include in anonymous review manuscript','Jonathan Karl Bily','Independent Researcher','ORCID: 0009-0004-3526-7271','Corresponding author: jonathan@cloudwashlaundry.com','Author list and final affiliations must be verified before submission.'] if eng else ['Página de autoría independiente — no incluir en el manuscrito anonimizado','Jonathan Karl Bily','Investigador independiente','ORCID: 0009-0004-3526-7271','Autor de correspondencia: jonathan@cloudwashlaundry.com','Verificar autoría y filiaciones antes del envío.']):
  p=para(d,x,align=WD_ALIGN_PARAGRAPH.CENTER);p.paragraph_format.space_after=Pt(14)
 dest=R/('JARDINES_DIGITALES_V8_AUTHOR_TITLE_PAGE_EN.docx' if eng else 'JARDINES_DIGITALES_V8_PAGINA_AUTORES_ES.docx');d.save(dest)
 print('[AUTHOR PAGE]',dest)

if __name__=='__main__':
 for lang in ['en','es']:
  main(lang);titlepage(lang)
