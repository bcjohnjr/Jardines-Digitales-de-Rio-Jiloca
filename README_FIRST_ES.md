# NUEVO: ANÁLISIS ORBITAL, CASCADA TÉRMICA Y FIBRA DE NÚCLEO HUECO

La versión integrada incluye los efectos del calor recuperable en diez nodos, ampliación de invernaderos/acuicultura, radiadores y paneles solares para módulos orbitales hipotéticos SpaceXAI, enlaces láser, renovación de equipos cada cuatro años y riesgos de colisión, reentrada y lanzamiento. **No se han verificado equipos operativos SpaceXAI.**

Una prueba de China Telecom, YOFC y ZTE (noviembre de 2026) alcanzó 64 Tb/s por sentido en 1.007,48 km con 3,43 ms de latencia unidireccional. La luz se propaga casi un 46 % más rápido que en la fibra de vidrio convencional, pero esto no implica un entrenamiento de IA un 46 % más veloz. El análisis de enlaces del Jiloca representa escenarios de latencia, no prestaciones comerciales ni rutas verificadas.

La refrigeración GPU es **líquida directa**, entrada de 45 °C, retorno nominal de unos 55 °C, sin bomba de calor central. Los programas agrícolas adicionales requieren agua y permisos.

Lanzadores: `01_RUN_COMPLETE_MODEL.bat` (modelo completo), `07_RUN_ORBITAL_HEAT_CASCADE_AND_HOLLOW_CORE.bat` (nuevos módulos), `08_BUILD_JOURNAL_DRAFTS.bat` (documentos anónimos en inglés y español, con página de autores separada), `09_VERIFY_V8_FLAT.bat` (auditoría). Todos los archivos se encuentran en la raíz plana del ZIP.

La revista *Investigaciones Regionales* requiere interlineado doble, resúmenes en los dos idiomas, códigos JEL, anonimato y figuras numeradas en JPG de al menos 300 ppp. Los nuevos borradores usan Times New Roman 12, párrafos justificados y títulos centrados, pero todavía necesitan validación científica y autorización de los datos y proveedores.

---

# AMPLIACIÓN: NVIDIA Spectrum-XGS y alta disponibilidad entre diez nodos (27 noviembre 2026)

Ejecute `04_RUN_SPECTRUM_XGS_AND_HA.bat` desde la carpeta plana (Python 3, sin paquetes adicionales), o `python xgs_ha_model.py` y `python verify_xgs_ha.py`. El código estima la fibra interconectada, ancho de banda, cortes N-1, latencia, copias activas de máquinas virtuales en otros nodos, autonomía de baterías y generadores, disponibilidad condicional del servicio y recargo por hora de GPU B300.

**Una disponibilidad calculada del 99,995 % NO constituye garantía contractual.** Solo se protege una fracción asumida del 10 % de las GPU para servicios críticos, reservando el 15 % de la flota como capacidad de respaldo. La separación física de las rutas aún no está demostrada. El supuesto escenario de entrenamiento intensivo simultáneo de toda la flota excede la capacidad prevista del enlace. Todos los ficheros están en la raíz y el logotipo no representa una certificación concedida.

Para recalcular todo el modelo, utilice `01_RUN_COMPLETE_MODEL.bat`; para una auditoría rápida, `03_VERIFY_FLAT.bat`. Consulte `SPECTRUM_XGS_MULTI_VM_ENGINEERING_NOTES.md`.

---

# Jardines Digitales del Río Jiloca — paquete científico de diez emplazamientos

**MODELO CONDICIONAL, NO DATOS OPERATIVOS CERTIFICADOS.** Todos los archivos están en la RAÍZ del ZIP, sin carpetas internas. Repositorio: https://github.com/bcjohnjr/Jardines-Digitales-de-Rio-Jiloca

## Ejecutar en Windows

1. Extraiga todos los archivos del ZIP directamente en una carpeta o en la raíz del repositorio.
2. Ejecute `03_VERIFY_FLAT.bat` para comprobar los datos y resultados guardados, sin instalaciones adicionales.
3. Ejecute `02_RECALCULATE_GPU_SURCHARGE.bat` para recalcular inmediatamente el recargo por GPU-hora con las salidas existentes.
4. Ejecute `01_RUN_COMPLETE_MODEL.bat` para repetir todo el análisis horario 2010–2025 de los diez emplazamientos y los dos escenarios agrícolas. Instala NumPy y pandas si faltan.
5. Abra `AI_USER_DISCLOSURE_PROTOTYPE.html` para ver el concepto de información ambiental para el usuario final; **no es una certificación real**.

## Principales hipótesis

- 14.097 habitantes **estimados, pendientes de contrastar** y exactamente 4,6 kW IT por habitante: 64,8462 MW IT.
- Por cada persona: 146 kg/año de frutas y hortalizas de invernadero y 46 kg/año de productos acuícolas, ajustando la superficie para pérdidas del 15%.
- Vehículos EV/PHEV gratuitos, recarga y agua caliente, secado agrícola y de digestato con calor residual, fertilizantes a menor coste, compra de aceite de cocina usado, biogás, biodiésel, baterías, renovables y compraventa con la red.
- Se **supone**, sin afirmarlo como hecho observado, que se autoriza el uso de Asparagopsis y que las vacas reciben las dosis diarias necesarias para una reducción del metano del 75%.
- Rechazo térmico mediante secaderos agrícolas vacíos y paneles PVT nocturnos; la capacidad a 55 °C y el funcionamiento de los motores con mezcla de biogás aún necesitan aprobación industrial.

## Recargo B300

La referencia exclusivamente refrigerada por líquido es Lenovo GB300 NVL72: 72 GPU B300 y ~135 kW por rack. Se reserva el 12% de la potencia IT para otras funciones: **437 racks completos y 31.464 GPU B300**, con 45 °C de entrada y retorno aproximado de 54,84 °C (cálculo térmico con 177 L/min, no aprobación del fabricante para 60 °C). No se emplean DGX B300 refrigerados por aire. Los recargos se calculan para ocupaciones del 50%, 65%, 75%, 85% y 95%; disponibilidad del 99,5%; descuento por regalías/cobro del 10%; y contingencia optativa del 15%. Se distinguen los costes comunitarios directos, los costes compartidos asignados hipotéticamente y todos los costes modelizados de la red.

**Advertencia:** el modelo no incluye el precio de adquisición de los servidores/GPU, todos los costes de mano de obra, alimentación acuícola, permisos ni auditorías. La marca facilitada no acredita emisiones cero, consumo de agua cero ni ausencia de combustibles fósiles. El ejemplo incorpora de forma visible «PROPUESTA / NO CERTIFICADA». Véanse los documentos en inglés para límites y fuentes científicas.

## Corrección de enfriamiento directo (sin bombas de calor centrales)

El sistema líquido GB300 NVL72 acepta una entrada de 45 grados C y, con el caudal publicado de 177 L/min por rack, se estima un retorno de unos 55 grados C. El retorno a 60 grados C no está homologado como punto de funcionamiento. Los circuitos técnico, térmico y de agua potable están separados por intercambiadores; no se debe añadir cloramina al circuito de GPU sin aprobación escrita del proveedor. El sistema central no usa bombas de calor. Para la desinfección obligatoria de ACS deben estudiarse acumuladores, controles y calentamiento auxiliar. Ejecute `06_RUN_DIRECT_WATER_TRIPLE_COMPARISON.bat` para reproducir todos los modelos.

## Corrección de refrigeración directa V7.1

No se instala ni se presupone una bomba de calor central para enfriar los racks ni para aprovechar el calor a temperaturas compatibles. Circuito primario a 45 °C de entrada y ~55 °C de retorno; el intercambio indirecto y la normativa de ACS requieren diseño específico. Los modelos hidro-térmicos son hipótesis, no homologación OEM. La cloramina no debe introducirse en el circuito técnico sin autorización del fabricante. Véanse `DIRECT_WARM_WATER_ENGINEERING_NOTE.md` y `REVIEWER_RESOLUTION_V7_1.md`.
