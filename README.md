# Anthropos · Cineantropometría

**Versión web (tablet/iPad, sin instalación):** https://eduardobaez-ux.github.io/anthropos/
· **Código fuente:** https://github.com/eduardobaez-ux/anthropos-src · Licencia GPL-3.0.
© 2026 Eduardo Báez San Martín · Laboratorio de Fisiología del Ejercicio, Universidad de Playa Ancha.

Aplicación local para procesar la **Planilla de Fraccionamiento Kineantropométrico (PFK)**:
fraccionamiento en 5 componentes (Kerr, 1988), somatotipo de Heath-Carter, proporcionalidad
Phantom, ecuaciones de % de grasa, error técnico de medición (ETM) y **seguimiento longitudinal**
con cambio mínimo detectable.

El motor de cálculo es una traducción fiel del motor de la «Calculadora cineantropométrica»
(HTML). `tests/test_engine_vs_js.py` lo compara con el JS original en 404 casos.

## Instalación rápida (cualquier computador)

Arma el paquete una vez:

```bash
.venv/bin/python tools/empaquetar.py          # → dist/Anthropos-1.0.0.zip (0,6 MB)
```

Copia el ZIP al otro computador, descomprímelo y:

| Sistema | Paso único |
|---|---|
| Windows 10/11 | doble clic en **Instalar en Windows.bat** |
| macOS | clic derecho en **Instalar en Mac.command** → Abrir |
| Linux | `bash "Instalar en Linux.sh"` |

No necesita Python ni permisos de administrador: el instalador usa [uv](https://docs.astral.sh/uv/),
que descarga Python 3.12 y las bibliotecas (≈ 5 min la primera vez, con internet). Crea el ícono
**Anthropos** en el Escritorio y en el menú. Al abrirlo, `lanzador.py` inicia el servidor
local (puerto 8510) y abre el navegador; si ya estaba corriendo, solo abre el navegador. El menú del
ícono tiene «Detener el servidor local».

Al actualizar, el instalador reemplaza el programa y conserva `datos/` (evaluaciones y protocolos).
Para usar la carpeta actual sin copiarla: `bash instalar/instalar_linux_mac.sh --aqui`.

## Identidad visual

`tools/marca.py` genera todo en `marca/`: logotipo (SVG/PNG), ícono (PNG 16–1024, `.ico`, `.icns`),
9 fondos de pantalla 4K en `marca/fondos_escritorio/` y piezas para redes en `marca/redes/`.
La marca es un anillo de 5 segmentos proporcionales al fraccionamiento de Kerr (la masa muscular en
color de acento) con un punto central, en la misma familia visual que Somatotipo Heath-Carter.

En la app:

1. **Barra lateral → Cargar**: arrastra una o varias PFK (`.xlsx`) o evaluaciones `.json`.
   Puedes cargar todas las evaluaciones de un atleta de una vez.
2. **💾 Guardar**: guarda las evaluaciones en `datos/evaluaciones/`, que queda disponible al reabrir la app.
3. **📈 Seguimiento**: informe comparativo (≥ 2 evaluaciones del mismo evaluado).
4. **🧍 Evaluación individual**: resultados, medidas M1–M3 editables y ETM de la sesión.
5. **🎯 Evaluadores · fiabilidad**: ficha de cada antropometrista y su estudio test-retest (error típico de Hopkins);
   certificado de fiabilidad en PDF. El CMD se puede desactivar por evaluador.

## Protocolos a medida (pestaña «🧩 Protocolo · nueva evaluación»)

No siempre hace falta el perfil completo. Arma el protocolo según el tiempo y el evaluado:

1. **Protocolo base**: perfil completo, restringido ISAK, tamizaje (% grasa, IMC, cintura y somatotipo),
   somatotipo, Kerr, seguimiento de deportista, o uno propio.
2. **¿Qué quieres obtener?**: elige análisis (somatotipo, % grasa Yuhasz-Carter, cintura/estatura…) y se
   agregan las variables mínimas que necesitan.
3. **Variables**: también puedes marcar y desmarcar variables directamente. La tabla muestra al instante
   qué análisis quedan ✅ disponibles, ◐ parciales (con lo que falta) o ✖ no disponibles, y el tiempo estimado.
4. **Informe tipo**: elige qué secciones llevan el informe individual y el comparativo; solo se ofrecen las
   que tus variables permiten (p. ej. sin Phantom para evaluados alejados de la referencia).
5. **Guardar** el protocolo (`datos/protocolos.json`) y descargar la **planilla de registro (.xlsx)**
   para imprimir o llenar en terreno. La planilla llena se carga en la barra lateral como cualquier PFK.
6. **Nueva evaluación**: formulario con solo las variables del protocolo.

Cada evaluación recuerda su protocolo: los avisos de control de calidad y las secciones del informe se
ajustan a él (una evaluación de tamizaje no avisa «Kerr incompleto»). En `plantillas/` hay planillas
de ejemplo.

El catálogo de análisis (`pfk/protocols.py`) toma los requisitos del propio motor, así que siempre
coincide con lo que se puede calcular. El tiempo estimado es orientativo (preparación + marcaje +
réplicas) y se ajusta en `SEC_MEASURE` / `SEC_MARK`.

## Otras funciones

- **Tabla de medidas en vivo**: al escribir M1–M3 (Enter baja por la columna) se ven el valor final, la diferencia
  M1–M2, el ETM y el aviso «⚠ tomar 3.ª medida» cuando la diferencia supera la tolerancia ISAK.
- **Somatotipos de referencia** (pestaña «Evaluación individual»): media de un equipo, de un deporte o una
  evaluación anterior; se dibujan en la somatocarta y se calcula SDD y SAD respecto del evaluado. Se guardan en
  `datos/referencias_somatotipo.json` y aparecen también en los informes.
- **Clasificación de los sujetos** (para armar grupos de referencia): disciplina o actividad, posición o modalidad,
  nivel competitivo, categoría y los campos propios que agregues (p. ej., «Categoría de peso», «Club»). No hay
  listas fijas: se escribe libremente y el campo sugiere los valores ya usados. Mayúsculas, tildes y guiones no
  separan grupos («Jiu-Jitsu» = «jiu jitsu»), pero sí el signo de una categoría de peso («−76 kg» ≠ «76 kg»). En
  «Base de evaluaciones» → «Clasificación de los sujetos» se ven los valores con su número de sujetos y se pueden
  fusionar, renombrar o dejar vacíos, y agregar, renombrar o quitar campos; el cambio se aplica a todas las
  evaluaciones. Sin disciplina, el sujeto cuenta como población general. Los campos propios se guardan en
  `datos/clasificacion.json` (web: en el navegador, y viajan con el respaldo de la base).
- **Grupos de referencia (normas)** (pestaña «📊 Grupos de referencia»; web: sección «Grupos de referencia»): un
  grupo reúne a los sujetos de la base que cumplen un filtro (sexo, edad cumplida mínima y máxima, y uno o más valores
  de cada campo de clasificación; «(sin valor)» en la disciplina = población general). Cada sujeto aporta un solo
  dato (su evaluación más reciente o la primera), así los controles repetidos no inflan n. Por variable (medidas
  directas, sumatorias, Kerr, somatotipo, IMC e índices) entrega n, media, DE muestral, mínimo, máximo, asimetría
  (G1) y percentiles P5–P95 por interpolación lineal (tipo 7, como PERCENTIL.INC de Excel). Con n < 10 no hay
  percentiles; con n < 20 el grupo se marca como referencia preliminar. El grupo se recalcula solo al agregar
  evaluaciones; los filtros se guardan en `datos/grupos_referencia.json`.
  - **Normas de la literatura**: se descarga una planilla (.xlsx), se transcriben n, media, DE y, si existen,
    percentiles, con la cita completa, y se carga. Se rechazan DE ausentes o no positivas y percentiles desordenados.
  - **Llevar las normas a otro equipo**: «Exportar normas (.json)» guarda solo estadísticos agregados (sin datos
    individuales, mínimos ni máximos); los grupos propios con menos de 10 sujetos no se exportan. En el otro equipo
    quedan como grupos importados, congelados en la fecha de exportación.
- **Comparación con un grupo de referencia** (pestaña «Evaluación individual»; web: «Grupos de referencia» →
  «Evaluación actual frente a este grupo»): por variable muestra el valor del evaluado, media ± DE del grupo,
  puntaje z = (valor − media) / DE, percentil y una lectura con flecha y texto (▼▼ < P5, ▼ P5–P25,
  ● P25–P75, ▲ P75–P95, ▲▲ > P95). El percentil se obtiene, en este orden: posición en la muestra si el grupo es
  propio y n ≥ 30; interpolación entre los percentiles del grupo; o curva normal a partir de z (con aviso si la
  variable es asimétrica). Si el evaluado pertenece al grupo se excluye del cálculo. Se avisa cuando el evaluado no
  corresponde al grupo (sexo, edad o clasificación). Las variables elegidas se guardan en el grupo y la comparación
  puede ir al informe individual.
- **Deportograma**: gráfico radar del evaluado frente a su grupo con las variables elegidas para la comparación.
  Escala en puntaje z (−3 a +3, banda gris ±1 DE, línea discontinua en la media) o en percentil (0–100, banda
  P25–P75, línea en P50). Cada eje muestra el nombre, el valor y su z o percentil; los valores fuera de escala se
  dibujan en el borde y se avisa. Opcionalmente se invierte el eje de algunas variables (⇄) para que hacia afuera
  sea lo favorable en ese deporte (p. ej., pliegues). Puede mostrar la evaluación anterior (línea punteada). La
  escala y los ejes invertidos se guardan en el grupo; el gráfico va al informe junto con la comparación.
- **Logotipo institucional** (barra lateral → Institución): aparece en el encabezado de los informes.
- **Opciones de informe**: líneas para escribir a mano bajo los comentarios; incluir o no las ecuaciones no aplicables.
- **Modo oscuro**: ⋮ → Settings → Theme (por defecto sigue al sistema). Los gráficos se adaptan; los informes se
  generan siempre en claro para imprimir.

## Anthropos web (tablet Android, iPad y cualquier navegador)

Versión de un solo archivo HTML, sin instalación ni internet, heredera de la «Calculadora cineantropométrica».
Incluye las mejoras de la versión de escritorio: lectura de la PFK por etiquetas, control de calidad,
protocolos a medida con informe tipo, planilla de registro (.xlsx), seguimiento con un panel por variable
y CMD95 propagado por Monte Carlo, composición apilada, pliegues sitio por sitio e informe de seguimiento en PDF.

```bash
npm install                          # una vez (instala esbuild)
.venv/bin/python tools/build_web.py  # → web/ y dist/Anthropos-web-1.0.0.zip
```

- **Computador o Android**: abrir `web/anthropos.html` (doble clic, o con Chrome en Android).
- **iPad**: Safari no ejecuta páginas abiertas desde «Archivos». Publica la carpeta `web/` (GitHub Pages,
  servidor del laboratorio) y en el iPad: Safari → dirección → Compartir → «Agregar a pantalla de inicio».
  Desde ese ícono abre a pantalla completa y funciona sin internet (iOS 12 o superior).
- El código se traduce con esbuild para Safari 12 / Chrome 64 y lleva complementos para lo que falta en
  esos navegadores. `tests/test_web_engine.py` comprueba que el motor web da lo mismo que Python.
- Los respaldos `.json` se mueven entre versiones: la de escritorio importa la base exportada desde la web
  y la web importa evaluaciones `.json` de escritorio.

Fuentes en `web_src/` (no editar `web/`, que se genera).

## Línea de comandos

```bash
.venv/bin/python -m pfk.cli importar "ATLETA SEGUIMIENTO"                        # a la base local
.venv/bin/python -m pfk.cli informe "ATLETA SEGUIMIENTO" -o informes --pdf --graficos
```

`informe` genera, por evaluado, el informe comparativo (HTML + PDF), un informe individual por
evaluación y cada gráfico en SVG, PNG (×3) y PDF.

## Informe comparativo: cómo leerlo

- **Un panel por variable, cada uno con su propia escala** (Σ6 pliegues en mm, % adiposo, masa
  muscular en kg, etc.). Ninguna variable se aplana por compartir eje con otra.
- **Banda gris** = 1.ª evaluación ± **CMD95** (cambio mínimo detectable al 95 %).
  Un punto fuera de la banda se aleja de la línea base más de lo que explica el error de medida.
- **Punto relleno** = el cambio respecto de la evaluación anterior supera el CMD95.
- **Tabla de cambios**: Δ total, Δ %, CMD95 y la interpretación («cambio real» / «dentro del error»).

### Cómo se calcula el CMD95

`CMD95 = 1,96 · √2 · error de medida`. Lo ideal es que cada antropometrista tenga su propio
**estudio test-retest**: mide a ≥ 5 sujetos (idealmente 10–20 o más) en **dos días distintos**
y Anthropos calcula su **error típico** (Hopkins, 2000, *Sports Med* 30(1):1-15):

- TE = DE residual del ANOVA sujeto × día; con 2 días, `TE = DE(día 2 − día 1) / √2`.
  A diferencia del ETM de ISAK, `√(Σd²/2n)`, **no incluye el sesgo entre días**, que se informa aparte
  (con su IC 95 %) y se marca si es relevante.
- En pliegues y sumatorias el TE se expresa como coeficiente de variación (cálculo sobre logaritmos),
  porque el error crece con el espesor.
- IC 90 % del TE (χ²), CCI(3,1) y CMD95 por variable; también el TE **directo** de Σ6, masas de Kerr,
  somatotipo e índices cuando el estudio tiene sexo y edad de los sujetos.

El estudio se arma con la **planilla maestra test-retest** (descargable desde «Evaluadores · fiabilidad»
con las variables que elijas, 2 o 3 días y 1 a 3 medidas por variable y día; al subirla, cada día toma
el valor final ISAK de sus réplicas), detectando pares en la base (mismo evaluado medido dos veces con
1–14 días de diferencia) o pegando los datos. La planilla es la misma en escritorio y en la web. En el seguimiento se elige el evaluador
(por defecto, el de las evaluaciones) y se puede **desactivar el CMD**: los cambios se muestran
entonces sin juzgar si superan el error.

El error de cada medida bruta sale, en este orden, de:

1. el error típico del estudio test-retest del evaluador;
2. un ETM manual de réplicas intrasesión (control de calidad ISAK);
3. las réplicas M1–M3 de las evaluaciones cargadas (DE intrasujeto agrupada, Perini et al., 2005);
4. masa corporal, estatura, talla sentado y envergadura: 0,2–0,3 % por defecto;
5. el resto: la tolerancia ISAK (pliegues 5 %, otras 1 %), un valor conservador.

Para las variables derivadas se usa su error típico directo si el estudio lo tiene; si no, el error
se **propaga por Monte Carlo** (cada medida se perturba con N(0, error) y se recalcula todo).

### Mapa corporal de pliegues y perímetros

En el informe comparativo (sección «Mapa corporal»), cada pliegue aparece como un punto en la vista
anterior o posterior y cada perímetro como un arco (la cabeza no se incluye). Cada sitio muestra el valor
anterior, el actual y el cambio con signo; debajo va una tabla equivalente (en el móvil, una tarjeta por
sitio). Con el CMD95 activado y un umbral aplicable (estudio test-retest del evaluador, ETM manual o
réplicas de estas evaluaciones), el estado es «Aumento que supera el CMD95», «Disminución que supera el
CMD95» o «No supera el CMD95»; si el error solo viene de la tolerancia ISAK, «CMD95 no disponible».
Con el CMD95 desactivado se muestran solo los valores y su diferencia. Los estados llevan símbolo y texto,
además del color. El cálculo es `tracking.site_changes` (y `siteChanges` en la web): mapa, tabla y PDF
usan las mismas filas.

- Figuras: `pfk/assets/figuras/` con fondo transparente, recortadas de `imagenes/` con `tools/figuras.py`:
  lámina de piel para los pliegues y lámina muscular para los perímetros (hombre/mujer × anterior/posterior).
- Posiciones: `pfk/assets/mapa_corporal.json`, normalizadas (0–1) por figura, vista y lado de medición.
  Se pueden ajustar a mano sin editar las imágenes; `tools/mapa_sitios.py --revisar` valida ubicación
  (sobre la silueta, arcos de borde a borde) y lateralidad, y dibuja una lámina de control.
- El lado de medición (derecho ISAK o izquierdo) se elige en el protocolo.
- Con el CMD95 activado, el mapa solo rotula los sitios cuyo cambio lo supera; los demás quedan como
  marca gris sin valor (su detalle está en la tabla). Sin CMD95 se rotulan todos.

### Perfiles por edad: niños y jóvenes, adulto mayor

Protocolos integrados «Niños y jóvenes» y «Adulto mayor» (o perfil automático según la edad: 5–17 años
y desde los 60). La sección «Perfil por edad» del informe individual muestra cada indicador con su
interpretación (símbolo y texto), su cita y una alerta si la edad está fuera del rango de validación.

- **Niños y jóvenes**: offset de madurez y edad estimada del PHV (Mirwald et al., 2002; Moore et al.,
  2015), estado madurativo (pre-, circa- y post-PHV), índice córmico, % grasa de Slaughter (1988) y
  cintura/estatura ≥ 0,5. Necesita fecha de nacimiento y talla sentado.
- **Adulto mayor**: IMC con cortes del adulto mayor (MINSAL; Lipschitz), perímetro de pantorrilla
  (AWGS 2019 < 34/33 cm; MNA < 31 cm), cintura (FID Sudamérica 90/80; OMS 102/88), cintura/estatura,
  área muscular del brazo corregida (Heymsfield) y masa muscular esquelética de Lee con su índice
  (cortes de Janssen, orientativos).
- Los indicadores viven en `pfk/perfiles.py` (y en `web_src/engine.js`, con prueba de paridad): para
  sumar una ecuación basta con agregar un `Indicador` con su cita, población, rango de edad y cortes.
- **Crecimiento (niños y jóvenes)**: IMC para la edad con la referencia OMS 2007 (5–19 años, 61–228
  meses): puntaje z por LMS (restringido de la OMS más allá de ±3 DE), percentil y categoría OMS
  (> +2 obesidad, > +1 sobrepeso, < −2 delgadez, < −3 delgadez severa). La categoría MINSAL queda
  pendiente porque usa el estadio de Tanner. Menores de 61 meses: corresponde el estándar OMS 2006 (no
  incorporado). Gráfico con las líneas oficiales y las visitas, y tabla en el informe comparativo.
  Las tablas vienen de `CURVAS IMC/` (planillas oficiales de la OMS) y `tools/oms_tablas.py` las
  convierte en `pfk/assets/oms2007_imc.json`; las pruebas reproducen todas sus líneas z.
- **Talla adulta predicha (Khamis–Roche, tablas corregidas de 1995)** con la talla de los padres
  biológicos (medida o informada) y el % de talla adulta alcanzado. Los coeficientes se leen de
  `pfk/assets/khamis_roche_1995.csv` (plantilla: `khamis_roche_1995.plantilla.csv`); mientras no se
  transcriba la tabla de la fe de erratas, el resultado es «No calculable con Khamis–Roche».
- Pendiente: ecuaciones de masa muscular apendicular.

## Control de calidad al leer la PFK

- Las filas se leen **por etiqueta**, no por número de fila. Así funcionan versiones de la PFK
  con filas extra (p. ej. «Puño»). El HTML original leía filas fijas.
- Los `0` y `#DIV/0!` se tratan como datos faltantes.
- Si la fecha de la planilla no coincide con la del nombre del archivo, se usa la del nombre
  y se muestra una alerta.
- Los valores con |z Phantom| > 4 (fuera de pliegues) se marcan como poco plausibles.

## Diferencias con la calculadora HTML

- Los índices que necesitan una medida ausente **no se calculan**. En el HTML, un valor vacío
  contaba como 0 y aparecían índices falsos (p. ej. «envergadura relativa = 0 %»).
- Todo lo demás da resultados idénticos (pruebas automáticas contra el JS original).

## Estructura

```
app.py              aplicación Streamlit
lanzador.py         abre/detiene el servidor local (lo usan los íconos)
instalar/           instaladores Windows, macOS y Linux
tools/marca.py      genera logotipo, íconos y fondos
tools/empaquetar.py arma el ZIP de distribución
pfk/variables.py    variables ISAK, Phantom, tolerancias
pfk/engine.py       motor de cálculo (Kerr, Heath-Carter, Phantom, ecuaciones, ETM, índices)
pfk/io_pfk.py       lectura de PFK .xlsx y JSON
pfk/model.py        evaluación y control de calidad
pfk/tracking.py     seguimiento, ETM propagado y CMD95
pfk/reliability.py  estudio test-retest: error típico de Hopkins, IC, sesgo, CCI
pfk/bodymap.py      mapa corporal: sitios, posiciones, validación y dibujo SVG
pfk/perfiles.py     perfiles por edad: indicadores con cita, población, rango y puntos de corte
pfk/oms.py          IMC para la edad, OMS 2007 (LMS, z, percentil, categoría)
pfk/khamis_roche.py talla adulta predicha (Khamis–Roche 1995)
pfk/charts.py       gráficos Plotly y exportación
pfk/report.py       informes HTML/PDF
pfk/store.py        base local (datos/evaluaciones/*.json)
pfk/protocols.py    catálogo de análisis, protocolos y coincidencias
pfk/template.py     planilla de registro por protocolo
ui_protocol.py      pestaña de protocolos de la app
ui_common.py        tabla de medidas en vivo (compartida)
pfk/cli.py          línea de comandos
tests/              pruebas (motor vs JS original, lectura de PFK, seguimiento)
```

Pruebas: `.venv/bin/python -m pytest -q` (las públicas usan un evaluado ficticio; las que usan planillas
reales van en `tests/local/`, que no se publica).

Referencias: Kerr (1988); Ross y Kerr (1991); Ross y Wilson (1974); Ross y Marfell-Jones (1991);
Carter y Heath (1990); Perini et al. (2005). PFK: E. Báez San Martín (2008).
