# Withers et al. (1987) — Especificación técnica de Anthropos

Anthropos implementa dos regresiones de densidad corporal que utilizan exclusivamente pliegues cutáneos. Ambas se cotejaron con las variantes reproducidas por el Consejo Superior de Deportes (CSD) y la compilación que cita *Anthropometrica*.

| Variante | Identificador | Densidad corporal (g/cm³) | Pliegues en mm |
|---|---|---|---|
| Atletas masculinos | `withM` | `D = 1.0988 − 0.0004 × S7` | Tríceps (`tri`), subescapular (`sub`), bíceps (`bic`), supraespinal (`supra`), abdominal (`abd`), muslo anterior (`mus_p`), pantorrilla medial (`pan_p`) |
| Atletas femeninas | `withF` | `D = 1.17484 − 0.07229 × log10(S4)` | Tríceps (`tri`), subescapular (`sub`), supraespinal (`supra`), pantorrilla medial (`pan_p`) |

S7 y S4 son las sumas de los pliegues respectivos. Usar el sitio supraespinal. La cresta ilíaca es otro sitio en el catálogo de Anthropos. Aplicar el logaritmo decimal a la suma de los cuatro pliegues en la variante femenina.

La conversión a porcentaje de grasa es posterior a la regresión. Los originales informan el resultado por Siri (`495/D − 450`). Anthropos también ofrece Brožek como alternativa seleccionable. El informe debe identificar la conversión seleccionada.

## Población y método de referencia

- **Atletas masculinos.** 207 integrantes de selecciones regionales de Australia Meridional, 18 deportes, edad media 24,2 ± 4,7 años.
- **Atletas femeninas.** 182 integrantes de selecciones regionales de Australia Meridional, 14 deportes. El 27 % había representado a Australia.
- **Método de referencia.** Pesaje hidrostático con volumen pulmonar residual determinado por dilución de helio. Los dos estudios describen ecuaciones específicas de sus poblaciones. Los intervalos de edad que usa el catálogo de Anthropos (15–39 y 11–41 años) también figuran en una revisión secundaria. Queda pendiente contrastarlos con las tablas de los originales.

## Regresiones multivariables del resumen original

Los resúmenes editoriales publican otros modelos. Se registran aquí para poder distinguirlos de las variantes con solo pliegues que ejecuta el software.

- **Masculina**: `D = 1.078865 − 0.000419 × (abdominal + pantorrilla medial + muslo anterior + yuxtamamilar) + 0.000948 × perímetro de cuello − 0.000266 × edad − 0.000564 × perímetro de tobillo`.
- **Femenina**: `D = 1.14075 − 0.04959 × log10(S4) + 0.00044 × edad − 0.000612 × cintura + 0.000284 × talla − 0.000505 × perímetro glúteo + 0.000331 × perímetro mamario`.

Los pliegues están en mm, la edad en años decimales y la talla y los perímetros en cm. El modelo masculino del resumen se ajustó en 185 atletas y se contrastó en otros 22 de la misma población (error estándar de estimación de 0,00537 g/cm³). El modelo femenino del resumen informa 0,00597 g/cm³. Esas cifras corresponden a estas regresiones multivariables. La compilación secundaria informa 0,0058 y 0,00643 g/cm³ para las variantes de solo pliegues, respectivamente, cifras por cotejar en los textos completos.

## Cotejo con el código

Las constantes, sitios y operaciones coinciden en [Python](../pfk/engine.py) y [JavaScript](../web_src/engine.js). Con 10 mm en cada uno de los sitios requeridos, ambos motores devuelven:

| Variante | Suma (mm) | D (g/cm³) | Grasa por Siri (%) |
|---|---:|---:|---:|
| Masculina | 70 | 1,070800 | 12,271199 |
| Femenina | 40 | 1,059027 | 17,410143 |

Son casos sintéticos para comprobación numérica.

## Fuentes

- Withers RT, Craig NP, Bourdon PC, Norton KI. *Relative body fat and anthropometric prediction of body density of male athletes*. 1987;56(2):191–200. [Original y resumen](https://doi.org/10.1007/BF00640643).
- Withers RT, Whittingham NO, Norton KI, La Forgia J, Ellis MW, Crockett A. *Relative body fat and anthropometric prediction of body density of female athletes*. 1987;56(2):169–180. [Original y resumen](https://doi.org/10.1007/BF00640641) · [Fe de erratas editorial](https://doi.org/10.1007/BF00635378).
- [Consejo Superior de Deportes, *Variables antropométricas*, p. 138](https://estaticos.csd.gob.es/csd/publicaciones/60_Variables_antropometricas.pdf#page=70). Incluye ambas fórmulas simplificadas con sus sitios.
- [Compilación de ecuaciones que cita *Anthropometrica*](https://professorricardopace.wordpress.com/wp-content/uploads/2015/02/equac3a7c3b5es-de-predic3a7c3a3o.pdf#page=5). Fuente secundaria para las variantes simplificadas y sus errores publicados.
- [Revisión secundaria con los intervalos de edad](https://www.cdefis-revista-cientifica.cdefis.edu.mx/index.php/revista1/article/download/55/134?inline=1).

El texto completo de ambos originales requiere acceso editorial. Se verificaron los modelos multivariables en los resúmenes originales y los modelos de solo pliegues en las fuentes secundarias indicadas. Queda pendiente identificar sus tablas exactas en los originales.