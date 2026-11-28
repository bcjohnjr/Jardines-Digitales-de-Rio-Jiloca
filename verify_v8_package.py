#!/usr/bin/env python3
"""V8 root-only quantitative audit; uses only standard library."""
from pathlib import Path
import csv,json,math,sys
R=Path(__file__).resolve().parent

def rows(name):
 with (R/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def main():
 expected_scripts=['orbital_heat_cascade_v8.py','hollow_core_fibre_v8.py','build_v8_journal_documents.py','verify_v8_package.py']
 expected_data=['HEAT_CASCADE_TEN_NODE_EXPANSION.csv','HEAT_CASCADE_HIGH_UTILISATION_SENSITIVITY.csv','HEAT_CASCADE_YEARLY_GRID_DELTA.csv',
 'ORBITAL_THERMAL_SOLAR_LAUNCH_CARBON.csv','ORBITAL_LASER_TRAINING_SENSITIVITY.csv','ORBITAL_COLLISION_REENTRY_SENSITIVITY.csv',
 'HOLLOW_CORE_JILOCA_SPAN_LATENCY_SENSITIVITY.csv','HOLLOW_CORE_TRAINING_STEP_SENSITIVITY.csv',
 'JARDINES_DIGITALES_V8_EN_ANONYMOUS_JOURNAL.docx','JARDINES_DIGITALES_V8_ES_ANONIMO_REVISTA.docx',
 'JARDINES_DIGITALES_V8_AUTHOR_TITLE_PAGE_EN.docx','JARDINES_DIGITALES_V8_PAGINA_AUTORES_ES.docx']
 for name in expected_scripts+expected_data:assert (R/name).is_file(),f'Missing required flat-root file: {name}'
 a=json.loads((R/'V8_INTEGRATED_SUMMARY.json').read_text());h=a['heat_cascade']
 assert len(rows('HEAT_CASCADE_TEN_NODE_EXPANSION.csv'))==10
 assert len(rows('HEAT_CASCADE_YEARLY_GRID_DELTA.csv'))==16
 assert len(rows('ORBITAL_THERMAL_SOLAR_LAUNCH_CARBON.csv'))==3
 assert len(rows('ORBITAL_COLLISION_REENTRY_SENSITIVITY.csv'))>=9
 assert len(rows('ORBITAL_LASER_TRAINING_SENSITIVITY.csv'))>=9
 assert len(rows('HOLLOW_CORE_JILOCA_SPAN_LATENCY_SENSITIVITY.csv'))==20
 assert len(rows('HOLLOW_CORE_TRAINING_STEP_SENSITIVITY.csv'))==90
 assert h['additional_freshwater_input_m3_yr']>1e5 and h['incremental_useful_heat_MWh_per_yr']>0
 assert abs(h['additional_gh_m2']/1e4-8.8649678756)<1e-3
 z=json.loads((R/'HOLLOW_CORE_TECHNOLOGY_AUDIT.json').read_text())
 assert z['measured_model_training_speedup'] is None
 assert z['Jiloca_fibre_routes_surveyed'] is False
 assert 25<z['propagation_delay_reduction_pct']<34
 assert all(r['hollow_deployed']=='NO' for r in rows('HOLLOW_CORE_JILOCA_SPAN_LATENCY_SENSITIVITY.csv'))
 assert all(r['NCCL_profile_tested']=='NO' for r in rows('HOLLOW_CORE_TRAINING_STEP_SENSITIVITY.csv'))
 import zipfile,xml.etree.ElementTree as ET
 ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
 wn='{'+ns['w']+'}'
 for name in ['JARDINES_DIGITALES_V8_EN_ANONYMOUS_JOURNAL.docx','JARDINES_DIGITALES_V8_ES_ANONIMO_REVISTA.docx']:
  with zipfile.ZipFile(R/name) as arc:
   assert arc.testzip() is None
   doc=ET.fromstring(arc.read('word/document.xml'))
   text=' '.join((n.text or '') for n in doc.findall('.//w:t',ns))
   style=ET.fromstring(arc.read('word/styles.xml'))
   norm=next(x for x in style.findall('.//w:style',ns) if x.get(wn+'styleId')=='Normal')
   size=norm.find('.//w:sz',ns);spacing=norm.find('.//w:spacing',ns)
   assert size.get(wn+'val')=='24' and spacing.get(wn+'line')=='480'
   assert '3.43' in text or '3,43' in text
   assert 'hollow-core' in text or 'núcleo hueco' in text
   assert 'Jonathan Karl Bily' not in text
   assert 'Abstract' in text and 'Resumen' in text
 for p in R.iterdir():
  if p.is_dir() and p.name!='__pycache__':raise AssertionError('Flat-root constraint violated: '+str(p))
 print('[PASS] V8: ten-site hourly cascade, three orbital physical scenarios, laser sensitivity, collision/reentry risks')
 print('[PASS] Hollow-core route and training-step sensitivity: propagation-only, no claimed NCCL speedup')
 print('[PASS] Double-spaced 12pt anonymized English/Spanish journal manuscripts; centered separate author pages')
 print('[PASS] All deliverables located at one flat root')
if __name__=='__main__':main()
