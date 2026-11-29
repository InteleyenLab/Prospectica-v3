# PROSPÉCTICA V3 — AUDITORÍA DEL REPOSITORIO Y PLAN DE REPARACIÓN
## Código real vs. Documento Maestro V3: hallazgos, reparaciones exactas y trabajo pendiente

> **Repositorio auditado:** `InteleyenLab/prospectica-v3` (rama `main`, commit `30cc296`, 27-nov-2026)
> **Fecha de la auditoría:** 29 de noviembre de 2026
> **Documento de referencia:** `PROSPECTICA_V3_Documento_Maestro.md`
> **Método:** lectura del código, ejecución de pruebas, y dos experimentos propios (ablación de la simulación y prueba del validador contra tu reporte COFRE real). Todo hallazgo cita archivo/función y, cuando fue posible, la línea.

---

## 0. VEREDICTO EJECUTIVO

**El repositorio tiene la estructura del Documento Maestro, pero casi ninguna de sus garantías.** Los 18 capítulos, los 45 validadores, la calibración, el *backtesting*, la investigación secundaria y el Persona Engine **existen como módulos**, pero la mayoría genera resultados con **datos escritos a mano en el código**, **banderas que siempre dan «aprobado»** o **etiquetas de evidencia que no corresponden a nada verificado**. Si hoy se vendiera con el lenguaje del Documento Maestro, el producto incumpliría su propia promesa de transparencia.

### Las 8 conclusiones que más importan

| # | Conclusión | Evidencia |
|---|---|---|
| 1 | **La «simulación» no simula.** Las encuestas se calculan con fórmulas sobre unos porcentajes de actitud fijos en el código. **La idea evaluada no entra en ninguna fórmula.** | Experimento A/B/C (§2): COFRE, una app de paseo de perros y un SaaS de nómina producen resultados **idénticos al decimal** |
| 2 | **El «precio óptimo» no se descubre: es el escalón central de la lista de precios que el usuario escribe.** | Experimento F: al multiplicar la lista por 10, el «óptimo» pasa de COP 25.000 a 250.000 con la misma curva |
| 3 | **La calibración, el *backtesting* y la investigación secundaria están fabricados**: anclas sin fuente verificada, 15 casos históricos inventados y 12 «fuentes» con cifras fijas etiquetadas `[VERIFICADO]`. | `calibration.py`, `backtesting.py`, `secondary_research.py` |
| 4 | **Tus reportes recientes de COFRE no salieron de este código.** El texto («Ficha Técnica ESOMAR / ISO 20252», «Hablando claro», «Ajá compa») no existe en el repositorio, y este código los habría **bloqueado**. | Prueba del validador (§2.2) + `docker-compose.yml` descarga la imagen de **otro proyecto** (`ghcr.io/666ghj/mirofish`) |
| 5 | **Licencia: el repositorio es AGPL-3.0 (heredado de MiroFish) y el README dice «todos los derechos reservados».** Ofrecer el software como servicio (SaaS) activa obligaciones de entregar el código fuente. | `LICENSE`, `pyproject.toml`, `README.md` |
| 6 | **Seguridad: no hay autenticación**, CORS abierto a cualquier origen, y existe un endpoint que borra datos de proyectos sin credenciales. | `app/__init__.py:43`, `api/v3.py` |
| 7 | **El validador pasa por defecto**: ≥11 reglas valen `True` fijo; sin calibración ejecutada o sin firma de analista, **igual aprueba** (V-26 a V-29, V-45). | `validators.py` |
| 8 | **La sensibilidad financiera es inventada**: usa constantes sumadas a la caja base, y «conversión −30%» *mejora* la caja. | `funnel_finance.py:193-205` |

### Lo que sí funciona (se conserva)
- Las **suites V3 del README pasan** (28/28) con la clave de Zep configurada.
- El **cálculo de precios** (Van Westendorp, Gabor-Granger, ajuste isotónico) está bien implementado.
- La **arquitectura modular** (servicios separados, API V3, capítulos, exportadores) es una buena base.
- La **etiqueta de evidencia y el semáforo** como idea están correctos; falta que sean verdad.

---

## 1. ALCANCE, MÉTODO Y LÍMITES DE ESTA AUDITORÍA

### 1.1 Qué hice
1. Clonar el repositorio completo y leer los módulos V3 y la ruta de simulación → informe.
2. Ejecutar las pruebas (suite del README y suite completa).
3. **Experimento de ablación:** variar la idea, la semilla, la lista de precios y el segmento, y medir si los resultados cambian (Anexo B).
4. **Prueba del validador:** pasar tu reporte COFRE real por las 45 reglas.
5. Generar un informe V3 de prueba y revisar capítulo por capítulo.
6. Revisar configuración, Docker, licencias, seguridad y frontend.

### 1.2 Qué NO pude hacer (límites honestos)
| Límite | Consecuencia |
|---|---|
| Sin claves reales de LLM ni de Zep Cloud | No ejecuté la ruta «con LLM»; la analicé por lectura |
| `camel-oasis 0.2.5` no se instala en Python 3.12 | Sustituí `camel`/`oasis` por módulos vacíos para importar; **la simulación social de OASIS no fue ejercitada** |
| No levanté el frontend | El análisis del frontend es por lectura estática |
| No audité dependencias línea por línea (heredado de MiroFish: ~44 archivos con marca residual) | Foco en lo que el Documento Maestro exige |
| El repo tiene **un solo commit** con 194 archivos y ~29.000 líneas | No hay historial para ver qué cambió entre versiones |

> Las líneas citadas corresponden al commit `30cc296`. Si el código cambia, reconfirmar.

---

## 2. POR QUÉ TUS REPORTES «NO CAMBIAN» (DIAGNÓSTICO)

Tres causas independientes, de la más superficial a la más profunda.

### 2.1 Causa 1 — Lo que ejecutas no es este código
Hechos verificables:

| Prueba | Resultado |
|---|---|
| Buscar en el repo el texto de tus reportes | **«Ficha Técnica ESOMAR / ISO 20252»**, **«Hablando claro»** y **«Ajá compa»** **no existen** en el código. El repo usa «Ficha de Transparencia Sintética» |
| `docker-compose.yml` línea 3 | `image: ghcr.io/666ghj/mirofish:latest` → **descarga la imagen de MiroFish (otro proyecto)**, no construye tu código |
| Mi corrida de la misma generación demográfica | NPS ≈ **−44,6** (detractores ≈ 61%), frente al **−64,9** (81,5%) de tus reportes |
| `locales/es.json` (`step04Desc`) | Todavía menciona ESOMAR/ISO 20252 en la interfaz |

**Conclusión:** tus reportes vienen de una instancia desactualizada (imagen Docker externa, servidor viejo o carpeta anterior). Las «actualizaciones» del repo **no estaban corriendo**.

### 2.2 Causa 2 — Este código habría bloqueado tus reportes… en parte
Pasé tu `cofre_report_b19af10de376.md` por las 45 reglas con un *bundle* equivalente:

| Resultado | Reglas |
|---|---|
| **BLOQUEADO (4 reglas)** | V-03 («NPS medio»), V-07 (CAC > margen), V-12 (embudo al 100%), V-40 (lenguaje prohibido: ESOMAR/ISO) |
| **No detectadas (debían bloquear)** | **V-20** (12 citas con «Hablando claro» / «Ajá compa» → pasa), **V-21** (fricción 50%/60% en 13 canales → pasa), **V-45** (sin firma → pasa), **V-26 a V-29** (sin calibración → pasan) |

El validador sirve como **primera línea**, pero hoy tiene huecos graves (§R-08).

### 2.3 Causa 3 — Aunque corriera este código, daría casi lo mismo (la causa raíz)
Experimento de ablación (312 agentes, misma configuración salvo lo indicado; salida completa en el Anexo B):

| Caso | NPS | Aceptación por escalón de precio (%) | Precio «óptimo» |
|---|---:|---|---:|
| **A.** Idea: escrow COFRE | −44,6 | 74,2 / 60,9 / 35,2 / 10,3 / 2,9 | 25.000 |
| **B.** Idea: app de paseo de perros | −44,6 | 74,2 / 60,9 / 35,2 / 10,3 / 2,9 | 25.000 |
| **C.** Idea: SaaS de nómina | −44,6 | 74,2 / 60,9 / 35,2 / 10,3 / 2,9 | 25.000 |
| D. Misma idea, otra semilla (99) | −41,3 | 74,7 / 62,2 / 37,6 / 11,5 / 3,0 | 25.000 |
| E. Misma idea, otra semilla (777) | −44,2 | 74,3 / 61,6 / 36,6 / 10,9 / 2,9 | 25.000 |
| **F.** Lista de precios ×10 | −44,6 | **igual que A** | **250.000** |
| G. Solo Cartagena, estrato 3 | −37,8 | 76,3 / 65,4 / 42,3 / 11,1 / 2,0 | 25.000 |
| H. Solo Bogotá, estrato 6 | −23,4 | 83,9 / 77,8 / 66,0 / 44,9 / 12,3 | 45.000 |

**Lectura:**
- **A = B = C:** el resultado **no depende de qué se evalúa**. Un escrow de pagos, un servicio de paseo de perros y un SaaS de nómina reciben el mismo NPS y la misma curva de demanda.
- **F:** el «precio óptimo» **sigue a la lista de precios**, es decir, es un artefacto del instrumento.
- **D/E:** las semillas apenas mueven las métricas porque el NPS sale de **porcentajes de actitud fijos** (promotor ≈ 17%, escéptico 25%, crítico 20%, etc., en `demographic_sampler.py:28`).
- **G/H:** lo único que mueve las cifras es la **composición demográfica** (ciudad y estrato).

> **Esto explica que el NPS, el libro de códigos (OBJ_DESCONFIANZA_PAGO 43,5% ≈ 25%+20% de escépticos+críticos) y los verbatims sean idénticos entre reportes de COFRE.** No es mala suerte: es el diseño actual.

---

## 3. ÍNDICE DE HALLAZGOS Y SEVERIDAD

**Severidad:** **S0** = invalida el producto o crea riesgo legal; **S1** = invalida un módulo del Documento Maestro; **S2** = deuda técnica o de calidad que bloquea la escala.

| ID | Sev. | Hallazgo | Archivo(s) principal(es) | Sección |
|---|:-:|---|---|---|
| R-01 | S0 | La encuesta no simula: fórmulas, ignora la idea, precio óptimo = escalón central | `survey_engine.py`, `demographic_sampler.py` | §5 |
| R-02 | S0 | Calibración falsa; anclas sin fuente; el *gate* aprueba por defecto | `calibration.py` | §6 |
| R-03 | S0 | *Backtesting* fabricado (casos y resultados inventados) | `backtesting.py` | §7 |
| R-04 | S0 | Investigación secundaria no investiga; etiqueta `[VERIFICADO]` sin verificar | `secondary_research.py` | §8 |
| R-05 | S0 | Despliegue: `docker-compose` descarga imagen de otro proyecto; servidores de desarrollo | `docker-compose.yml`, `Dockerfile` | §9 |
| R-06 | S0 | Licencia AGPL-3.0 y origen MiroFish vs. «derechos reservados» | `LICENSE`, `pyproject.toml`, `README.md` | §10 |
| R-07 | S0 | Sin autenticación; CORS `*`; borrado sin credenciales; datos del cliente salen a Zep/DashScope | `__init__.py`, `api/v3.py`, `.env.example` | §11 |
| R-08 | S1 | Validador permisivo (reglas fijas en `True`, defaults que aprueban, umbrales distintos al Maestro) | `validators.py` | §12 |
| R-09 | S1 | Persona Engine V2 desconectado y sin microdatos (azar + diccionarios) | `persona_engine_v2.py`, `api/v3.py` | §13 |
| R-10 | S1 | Canales = 3 plantillas fijas; objeciones de COFRE incrustadas; fricción por *hash* | `channels/adapters/*` | §14 |
| R-11 | S1 | Embudo tautológico (100/100/100) | `analytics/funnel_and_cdj.py` | §15 |
| R-12 | S1 | Finanzas: sensibilidad inventada, *bug* del mes 1–24, Monte Carlo de 3 variables con semilla 42 | `analytics/funnel_finance.py` | §16 |
| R-13 | S1 | Informe V3 esquelético y con *bugs* de render (tablas con «-») | `report_builder_v3.py` | §17 |
| R-14 | S1 | Reproducibilidad: el *hash* incluye la fecha; «cobertura 100%» es una tautología | `bundle_builder.py`, `data_loader.py` | §18 |
| R-15 | S1 | Conector GitHub no consulta GitHub | `github_connector.py` | §19 |
| R-16 | S1 | Datos reales y recalibración: solo una tasa de conversión (Beta-Binomial) | `api/v3.py` | §20 |
| R-17 | S2 | Dependencias: `camel-oasis` vs. Python 3.12; Zep obligatorio incluso para V3 | `pyproject.toml`, `config.py` | §21 |
| R-18 | S2 | Pruebas no herméticas (59 e2e dependen de datos locales) y pruebas contradictorias | `tests/` | §22 |
| R-19 | S2 | *Country Packs* MX/PE/CL son esqueletos de 12–15 líneas | `country_packs/` | §23 |
| R-20 | S2 | Frontend: solo 1 de 7 funciones V3 tiene pantalla; marca MiroFish residual | `frontend/src` | §24 |

---

## 4. MATRIZ «DOCUMENTO MAESTRO → REPOSITORIO»

| Sección del Maestro | Promesa | Estado en el repo | Veredicto |
|---|---|---|:-:|
| §4 Informe de 18 capítulos | Contenido profundo por capítulo | 18 capítulos presentes, pero ~1.200 palabras en total en un informe de prueba; capítulos 14–17 son texto fijo | 🟡 estructura sin contenido |
| §4.2 Etiquetas de evidencia | Cada cifra con su tipo | Etiquetas puestas por código, no por verificación | 🔴 engañosa |
| §4.3 Semáforo de confianza | A–D por hallazgo | Existe una función global; no por hallazgo; se calcula antes de validar | 🟡 parcial |
| §4.4 Ficha de transparencia | Completa y veraz | Existe; reproduce campos que el sistema no puede garantizar | 🟡 parcial |
| §5 Flujo de 9 pasos con bloqueos | Bloqueo si falta confirmación, calibración o validación | Solo `study-context/confirm` tiene UI; no hay bloqueos que impidan generar el informe | 🔴 no implementado |
| §6 Población por cuotas | Cuotas declaradas y auditadas | Cuotas por azar + ponderación; sin auditoría real | 🟡 parcial |
| §7 Investigación secundaria | Fuentes citadas, fecha, hash | 12 hechos fijos en el código | 🔴 no implementado |
| §8 Persona Engine V2 | 7 capas, microdatos, imperfecciones | Generador aleatorio sin microdatos, desconectado | 🔴 no implementado |
| §9 Calibración y *backtesting* | Anclas reales, *gate*, casos reales | Anclas sin fuente; casos inventados | 🔴 falso |
| §10 Conectores GitHub y web | Lectura segura de repos; web con controles | GitHub no se consulta; web solo en `context_fusion` | 🔴 no implementado |
| §11 Precios y finanzas | Mecanismo de cobro, Monte Carlo, sensibilidad | Matemática de precios correcta; finanzas con constantes | 🟡 parcial |
| §12 Validador | 45 reglas con bloqueo | 45 reglas; muchas triviales; no bloquea la entrega | 🟡 parcial |
| §13 Arquitectura | Multi-tenant, seguridad, reproducibilidad | Sin auth; *hash* no reproducible | 🔴 no implementado |
| §14 Marco legal | Políticas y cumplimiento | Módulo de reglas por *regex*; datos salen a terceros | 🟡 parcial |
| §16 Entregables | PDF/PPTX/XLSX/ZIP | Exportadores presentes (136 líneas) | 🟡 por validar |

---

# PARTE I — HALLAZGOS S0 (INVALIDAN EL PRODUCTO O CREAN RIESGO LEGAL)

## 5. R-01 · LA ENCUESTA NO SIMULA (S0)

### Qué hace hoy el código
| Elemento | Comportamiento real | Ubicación |
|---|---|---|
| Actitud de cada agente | Se reparte con **porcentajes fijos** (promotor ≈17%, neutral, escéptico 25%, crítico 20%, outlier…), **independiente** de ciudad, estrato y edad | `demographic_sampler.py:28` (`ATTITUDE_WEIGHTS`), asignación en `:218` |
| Edad y sexo | Edad **uniforme 21–62**; sexo 50/50; sin correlación entre variables; sin microdatos DANE | `demographic_sampler.py` |
| Respuestas (NPS, dolor, confianza, Van Westendorp, Gabor-Granger) | **Fórmulas** sobre actitud + tramo de estrato + edad + región + ruido | `survey_engine.py:240` (`_synthesize_record`) |
| La idea evaluada (`study_topic`) | **Se recibe pero no entra en ninguna fórmula** | `survey_engine.py:240` |
| Precio | `ref_price` = **mediana de la lista de precios**; la demanda se calcula como `ref_price × factores` → el «óptimo» cae en el escalón central | `survey_engine.py` |
| Modo LLM (`use_llm`) | **Apagado por defecto**; si se enciende, el LLM solo recibe `{ciudad, estrato, rol, actitud}` (no la idea ni el precio) y solo sobrescribe 3 puntajes; VW y GG siguen siendo fórmula | `survey_engine.py` |
| Psicografía | Cada agente recibe un tipo **MBTI** sorteado de una lista de 16 (`MBTI_POOL`), instrumento sin validez para segmentar consumo | `demographic_sampler.py:13` (`MBTI_POOL`), `:86`, `:134` |

### Impacto
- **Experimento A/B/C/F (§2.3):** tres productos distintos dan resultados idénticos; el precio óptimo depende de cómo escribas la lista.
- Todo el informe (precio, embudo, NPS, objeciones, finanzas) hereda esta falla. Sin corregirla, **ninguna otra mejora tiene valor**.

### Reparación exacta

**Paso 1 — Renombrar y rotular lo actual como heurístico (inmediato).**
```python
# survey_engine.py
# _synthesize_record  →  _heuristic_baseline_record
# Cada SurveyRecord debe llevar: generation_mode = "heuristic" | "llm_agent"
# Si CUALQUIER registro del estudio es "heuristic":
#   - confidence_grade máximo = "D"
#   - marca de agua en el informe: "SIMULACIÓN HEURÍSTICA — NO USAR PARA DECISIONES"
#   - V-26/V-27 fallan (BLOQUEO)
```

**Paso 2 — Nuevo ejecutor de encuesta por agente (`AgentSurveyRunner`).**
```python
# backend/app/services/agent_survey_runner.py  (NUEVO)
@dataclass
class RespondentTask:
    persona: dict        # ficha de PersonaEngineV2 (con microdatos)
    idea: dict           # StudyContext CONFIRMADO: problema, solución, mecanismo de cobro, canales, competidores
    stimulus: dict       # estímulo: p. ej. precio X, o comisión Y %, o landing
    seed: int
    model_family: str    # rotación entre ≥2 familias de modelos

class AgentSurveyRunner:
    QUESTIONS = ["problem_intensity", "current_alternative", "trust_signals",
                 "purchase_intent", "vw_too_cheap", "vw_cheap", "vw_expensive", "vw_too_expensive",
                 "gg_sequence", "recommend_0_10", "objections_open"]

    def run(self, task: RespondentTask) -> SurveyRecord:
        prompt = build_persona_prompt(task.persona, task.idea, task.stimulus)   # Anexo G.1 del Maestro
        raw = llm_gateway.chat_json(prompt, model_family=task.model_family, seed=task.seed)
        rec = validate_and_parse(raw)          # esquema estricto; rechaza respuestas fuera de rango
        rec.generation_mode = "llm_agent"
        rec.prompt_hash, rec.model, rec.seed = sha256(prompt), task.model_family, task.seed
        return rec
```
Reglas:
- **Una llamada por agente**, semilla propia, ≥2 familias de modelo.
- El LLM **recibe la idea y el estímulo** (hoy no los recibe).
- **VW y GG salen de las respuestas del agente**, no de `ref_price × factor`.
- Si el mecanismo de cobro es **comisión**, el estímulo es un porcentaje (con mínimo), no una lista de pesos fijos.
- Guardar `raw_response`, `prompt_hash`, `model`, `seed` por registro.

**Paso 3 — La actitud deja de ser una bolsa fija.**
```python
# demographic_sampler.py
# Eliminar ATTITUDE_WEIGHTS como asignador. La actitud se DERIVA:
#   p(promotor) = sigmoid(b0 + b1*confianza_inst + b2*apertura - b3*aversion_riesgo - b4*estafa_previa + ...)
# con coeficientes en country_packs/co/attitude_model.yaml, calibrados contra anclas (R-02).
```

**Paso 4 — La edad, el sexo y el hogar salen de microdatos** (ver R-09).

### Criterio de aceptación (pruebas que **hoy fallarían**)
```python
def test_idea_changes_outcome():
    a = run(topic="escrow de pagos", ...); b = run(topic="paseo de perros", ...)
    assert abs(a.nps - b.nps) > 3.0 or a.gg_curve != b.gg_curve      # hoy: idénticos

def test_optimum_not_tied_to_ladder():
    a = run(ladder=[5000,12000,25000,45000,80000]); b = run(ladder=[x*10 for x in LADDER])
    assert not (b.optimum == 10 * a.optimum and a.gg_curve == b.gg_curve)   # hoy: se cumple la igualdad

def test_seed_variability_is_nonzero_but_bounded():
    cv = coefficient_of_variation([run(seed=s).nps for s in range(10)])
    assert 0.02 < cv < 0.25
```

---

## 6. R-02 · CALIBRACIÓN FALSA (S0)

### Qué hace hoy el código
| Elemento | Realidad | Ubicación |
|---|---|---|
| Anclas | ~40 anclas **escritas en el código**, con una cadena de «fuente» pero **sin URL, sin fecha de consulta y sin verificación** | `calibration.py` |
| Valor «simulado» de cada ancla | **Fórmulas** sobre métricas del *bundle* (NPS, detractores, adopción) más constantes; **los agentes nunca responden las anclas** | `calibration.py` |
| *Gate* sin datos | Si no hay `calibration_result`, V-26 a V-29 valen `True` (**aprueba por defecto**) | `validators.py` |
| Contradicción interna | La ancla **ANC-17** (confianza interpersonal = **16,5%**, LAPOP 2024-04, `calibration.py:29`) contradice el hecho de `secondary_research.py:~108` para el mismo indicador y la misma fuente (**24,0%**, LAPOP 2024) | `calibration.py` vs. `secondary_research.py` |
| Etiquetado | El informe marca `[SINTÉTICO·CALIBRADO]` **sin condición** | `report_builder_v3.py` |

### Impacto
- El *gate* **no mide nada**: no compara la población con la realidad. El sello «calibrado» es una afirmación sin respaldo, justo la que el Maestro (§14.6) prohíbe hacer sin documentación.

### Reparación exacta

**Paso 1 — Sacar las anclas del código a datos versionados.**
```yaml
# backend/country_packs/co/anchors.yaml  (NUEVO)
- anchor_id: ANC-001
  indicator: "Adultos con al menos un producto financiero"
  definition: "..."                # definición exacta y población de referencia
  value: null                      # NO escribir valores sin fuente
  period: null
  source_name: null
  source_url: null
  retrieved_at: null
  verified: false                  # solo true tras verificación humana con captura/hash
  tolerance_pp: 8
  segments: [ciudad, estrato, edad, sexo]
  sectors: [fintech, pagos]
```
Toda ancla existente pasa a `verified: false` **hasta que alguien con la fuente abierta la confirme**. Las contradictorias (ANC-17 vs. ledger) se resuelven con la fuente primaria.

**Paso 2 — Medir con la población, no con fórmulas.**
```python
# calibration.py
class AnchorProbe:
    def measure(self, anchor, population) -> float:
        # formula el ítem como pregunta de encuesta a cada agente (una llamada por agente)
        # y devuelve el % observado en la población sintética
        ...

def evaluate_gate(self, ...):
    verified = [a for a in anchors if a.verified and a.is_current()]
    if len(verified) < 15 or sum(a.sector_match for a in verified) < 5:
        return {"status": "NO_EJECUTADO", "reason": "anclas verificadas insuficientes"}
    errors = [abs(probe.measure(a, pop) - a.value) for a in verified]
    ...
```

**Paso 3 — Fallar cerrado.**
```python
# validators.py (V-26..V-29)
cal_exec = bool(calibration_result and calibration_result.get("status") in ("APROBADO", "PARCIAL", "NO_APROBADO"))
V-26 = cal_exec
V-27 = cal_exec and (calibration_result["status"] != "NO_APROBADO" or report.level == "C")
V-28 = cal_exec and calibration_result["n_verified"] >= 15 and calibration_result["n_sector"] >= 5
V-29 = cal_exec and all(a["source_url"] and a["retrieved_at"] for a in calibration_result["anchors"])
```

**Paso 4 — Etiqueta condicionada.** `[SINTÉTICO·CALIBRADO]` solo si el gate es APROBADO; en otro caso `[SINTÉTICO·DIRECCIONAL]`.

### Criterio de aceptación
- Con 0 anclas verificadas: estado `NO_EJECUTADO`, V-26 **falla**, el informe sale en nivel C.
- Prueba de mutación: cambiar el valor real de 5 anclas en +30 pp → el gate pasa a `NO_APROBADO`.

---

## 7. R-03 · *BACKTESTING* FABRICADO (S0)

### Qué hace hoy el código
`backtesting.py` contiene **15 casos «históricos» escritos a mano** (`DEFAULT_BACKTEST_CASES`) con predicción y resultado; varios se parecen a tus propios negocios («Escrow Pagos Compra-Venta Segura CO 2024», «Gestión Reclamaciones Tránsito CO 2024»). El tablero (`/api/backtesting/dashboard`) los muestra como métricas de desempeño. **Ningún caso se ejecutó contra el motor.**

### Impacto (legal y reputacional)
Mostrar un tablero de «precisión» sin casos reales equivale a **publicidad engañosa** (Ley 1480 de 2011) y contradice el §14.6 del Maestro («ninguna cifra de acierto sin *backtesting* documentado»).

### Reparación exacta
1. **Eliminar los 15 casos inventados** del código.
2. Crear un esquema de caso con **procedencia**:
```yaml
# backend/backtest_cases/<case_id>.yaml (NUEVO)
case_id: BT-001
description: "..."
public_inputs_snapshot: evidence/BT-001_inputs.pdf   # lo que se sabía ANTES del lanzamiento
launch_date: 2025-xx-xx
outcome_source_url: "..."                            # resultado real verificable
outcome_metrics: {adoption_range: [..], price_rank: [..], top_objections: [..]}
blind_protocol: "nombres y fechas ocultados al modelo"
post_model_cutoff: true                              # evita contaminación (el modelo no "recuerda" el resultado)
verified_by: "analista X"
```
3. El tablero devuelve, mientras haya < N casos verificados (N inicial = 10):
```json
{"status": "sin_casos_verificados", "n_cases": 0, "message": "No hay evidencia de precisión publicable"}
```
y la UI **no muestra métricas** ni «acierto».
4. Implementar `BacktestRunner.run(case_id)`: ejecuta el estudio ciego con la información previa y compara contra `outcome_metrics` (acierto direccional, error de rango, correlación de *rankings*).

### Criterio de aceptación
- Búsqueda en el repo de casos con resultados escritos a mano: **0**.
- Con 0 casos reales, el endpoint responde `sin_casos_verificados`.

---

## 8. R-04 · LA INVESTIGACIÓN SECUNDARIA NO INVESTIGA (S0)

### Qué hace hoy el código (`secondary_research.py`, 354 líneas)
| Elemento | Realidad |
|---|---|
| «12 fuentes oficiales» | **Lista fija en el código** con cifras (población, salario mínimo, bancarización, confianza, informalidad…) |
| Enlaces | Apuntan a **páginas de inicio** (p. ej., portal de la SIC o del DANE), no a documentos |
| `content_hash` | Es el *hash* **del texto de la afirmación**, no del contenido descargado |
| `retrieved_at` | Es **la fecha y hora actuales**, lo que simula una consulta que no ocurrió |
| `snapshot_path` | Vacío |
| Etiqueta | `[VERIFICADO]` en **todas** |
| TAM/SAM/SOM | Poblaciones objetivo **fijas por palabra clave geográfica** (180.000 / 2,4 M / 14,5 M); el *bottom-up* es **SOM × 0,85** (**circular**, por eso V-37 siempre pasa) |
| Competidores | Plantilla genérica con precios sin fuente (p. ej., comisiones de pasarela) etiquetados `[VERIFICADO]` |
| Investigador web real | `live_web_researcher.py` existe (respeta `robots.txt`, usa DuckDuckGo HTML) pero **solo lo usa `context_fusion.py`**; `SecondaryResearchEngine` **no lo llama** |

### Impacto
Es la falla de integridad más grave después de R-01: **el informe afirma haber verificado datos que no verificó**, con fecha de hoy. El Maestro (§7.6, regla «cite-or-drop») queda invertida.

### Reparación exacta
1. **Mover los 12 hechos a datos marcados no verificados:**
```yaml
# backend/country_packs/co/baseline_facts.yaml (NUEVO)
- fact_id: BF-001
  claim: "..."
  value: ..
  verified: false           # etiqueta resultante: [SUPUESTO], no [VERIFICADO]
```
2. **Implementar la tubería real** en `SecondaryResearchEngine.run()`:
```python
queries   = plan_queries(study_context)                      # por tema: mercado, regulación, competencia, precios
hits      = LiveWebResearcher().search(queries)              # ya existe
for h in hits:
    page   = fetch(h.url, respect_robots=True)               # httpx + robots
    path   = save_snapshot(page.bytes, project_dir)          # evidence/<id>.html|pdf
    record = LedgerEntry(
        evidence_id=uuid(), claim=extract_claim(page),
        source_name=h.source, source_url=h.url,
        retrieved_at=now_utc(),                               # la fecha REAL de la descarga
        content_hash=sha256(page.bytes),                      # hash del CONTENIDO
        snapshot_path=path, label=assign_label(page))
```
3. **`assign_label`:** `[VERIFICADO]` solo si hay *snapshot* + *hash* de contenido + dominio oficial o revisión humana; si no, `[SUPUESTO]` o `[CLIENTE]`.
4. **TAM independiente:** *bottom-up* calculado desde el brief (canales × conversión × valor) **sin usar el SOM**; V-37 compara de verdad.
5. **Competencia:** que los precios de competidores vengan de páginas capturadas; sin captura, se omiten.

### Criterio de aceptación
- Ninguna entrada con `retrieved_at` sin `snapshot_path` ni `content_hash` distinto del *hash* del texto de la afirmación.
- Prueba de mutación: apagar la red → el módulo devuelve «sin dato confiable», **no** los 12 hechos fijos.

---

## 9. R-05 · DESPLIEGUE: SE EJECUTA OTRO PROYECTO (S0)

### Evidencia
| Archivo | Hallazgo |
|---|---|
| `docker-compose.yml:3` | `image: ghcr.io/666ghj/mirofish:latest` — **imagen del proyecto original**; el compose no usa tu código |
| `Dockerfile` | `CMD npm run dev` → **servidores de desarrollo** (Vite y Flask) en producción; corre como *root*; sin *healthcheck* |
| `.github/workflows` | Heredados de MiroFish (actualización de *star history*, publicación de imagen); **no hay CI de pruebas** |
| Marca | **44 archivos** aún contienen «MiroFish» (logs, mensajes, imágenes, compose) |

### Reparación exacta
```yaml
# docker-compose.yml
services:
  prospectica:
    build: .                      # construir ESTE repositorio
    container_name: prospectica
    env_file: .env
    environment:
      - FLASK_DEBUG=False
    ports:
      - "127.0.0.1:3000:3000"     # no exponer a 0.0.0.0 sin proxy con TLS
      - "127.0.0.1:5001:5001"
    volumes:
      - ./backend/uploads:/app/backend/uploads
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:5001/health"]
      interval: 30s
    restart: unless-stopped
```
```dockerfile
# Dockerfile (resumen de cambios)
# 1) Etapa de build del frontend:  RUN npm run build   (servir estáticos con nginx/caddy)
# 2) Backend con gunicorn:         CMD ["gunicorn","-w","2","-b","0.0.0.0:5001","app:create_app()"]   # run.py no expone `app` a nivel de módulo
# 3) Usuario no root:              RUN useradd -m app && USER app
# 4) /health ya existe (app/__init__.py:77): mantenerlo exento de autenticación
```
- **CI nuevo** (`.github/workflows/ci.yml`): instalar dependencias, ejecutar pruebas herméticas, *linters* y escaneo de dependencias. Eliminar los *workflows* heredados.
- Buscar y reemplazar «MiroFish» (ver R-06 para atribución legal obligatoria antes de borrar avisos).

### Criterio de aceptación
- `docker compose up --build` ejecuta **tu** código: `GET /api/version` devuelve el *commit* y un *hash* de build.
- La ficha del informe imprime esa versión (`engine_version` + commit).

---

## 10. R-06 · LICENCIA Y ORIGEN DEL CÓDIGO (S0)

### Evidencia
| Fuente | Dice |
|---|---|
| `LICENSE` | **GNU Affero General Public License v3.0** |
| `backend/pyproject.toml` | `license = AGPL-3.0` |
| `README.md` | «Repositorio privado… **todos los derechos reservados**» |
| Código | Base derivada de **MiroFish** (imagen y marca de `666ghj`), con módulos de simulación, grafo (Zep) y OASIS |

### Por qué importa
La AGPL-3.0 incluye una cláusula de **uso en red**: si ofreces una versión **modificada** como servicio a usuarios, **debes ofrecerles el código fuente** de esa versión. Un SaaS comercial cerrado sobre código AGPL **no es compatible** sin una solución jurídica. Además, el README contradice la licencia.

### Opciones (decidir con un abogado de propiedad intelectual y software)
| Opción | Qué implica | Cuándo conviene |
|---|---|---|
| **A. Cumplir la AGPL** | Publicar el código fuente de la versión servida; el negocio se apoya en datos, calibración, marca y servicio | Si el valor está en los datos y la operación, no en el código |
| **B. Licencia comercial** | Negociar con el titular original una licencia distinta | Si quieres seguir cerrado y usar la base actual |
| **C. Reescritura limpia (*clean-room*)** de las partes derivadas | Reemplazar los módulos de MiroFish por código propio | Si quieres un producto propietario a largo plazo |
| **D. Híbrido** | Mantener el motor derivado como servicio abierto y el valor en módulos propios separados (con revisión de «obra derivada») | Requiere análisis jurídico fino |

### Reparaciones inmediatas (cualquiera sea la opción)
1. Corregir el README: **no afirmar «derechos reservados»** mientras el código sea AGPL.
2. **No borrar avisos de autoría** de MiroFish; añadir `NOTICE` con atribuciones y licencias de terceros (camel-ai, OASIS, Zep SDK, etc.).
3. Inventario de licencias de dependencias (`pip-licenses`, `license-checker`).
4. Registrar la decisión en el Maestro (§14.5, cláusula de propiedad intelectual) para que los contratos no prometan lo que la licencia no permite.

---

## 11. R-07 · SEGURIDAD Y FLUJO DE DATOS (S0)

### Evidencia
| Hallazgo | Ubicación | Riesgo |
|---|---|---|
| **Sin autenticación ni autorización** en ninguna ruta | `app/__init__.py`, `api/*` | Cualquiera con acceso a la red lee y modifica proyectos |
| **CORS abierto** a cualquier origen | `__init__.py:43` → `CORS(app, resources={r"/api/*": {"origins": "*"}})` | Cualquier sitio puede llamar tu API desde el navegador de un usuario |
| **Borrado sin credenciales** | `api/v3.py` → `DELETE /project/<project_id>/data` | Pérdida de datos por cualquiera |
| `SECRET_KEY` con valor por defecto público | `config.py:21` → `'prospectica-secret-key'` | Firma de sesiones predecible |
| Puertos expuestos a todas las interfaces | `Dockerfile` / `docker-compose.yml` | Exposición accidental |
| **LLM por defecto en un proveedor de otro país** | `.env.example` (DashScope, Alibaba Cloud) | Transferencia internacional de datos del cliente sin contrato |
| **Zep Cloud obligatorio** (grafo de conocimiento en nube de terceros) | `config.py` (`validate`) | Documentos del cliente salen a un tercero; sin DPA |
| Mensajes de error y logs en chino, con marca «MiroFish» | varios | Soporte y cumplimiento |

> `FLASK_DEBUG` por defecto es `False` (correcto); `config.py:73` advierte si se activa.

### Choque con el Documento Maestro
- El Maestro (§14.4, §10.2, F.3) promete **minimización, redacción de datos personales, contratos de encargo y «no entrenamiento»**. Hoy el código **envía documentos del cliente a Zep Cloud y al LLM** sin redacción ni selección de región.
- Ley 1581 de 2012, art. 26 (transferencia internacional): se requiere analizar el país de destino o una excepción; el diseño actual no lo permite controlar.

### Reparación exacta
**1. Autenticación mínima (primer parche):**
```python
# app/__init__.py
from flask import request, abort

@app.before_request
def require_api_key():
    if request.path.startswith("/api/") and request.method != "OPTIONS":
        if request.path == "/health":
            return
        key = request.headers.get("X-API-Key", "")
        if not Config.API_KEY or not hmac.compare_digest(key, Config.API_KEY):
            abort(401)

CORS(app, resources={r"/api/*": {"origins": Config.ALLOWED_ORIGINS}})   # lista explícita desde .env
```
```python
# config.py
SECRET_KEY = os.environ["SECRET_KEY"]            # sin valor por defecto; falla si falta
API_KEY    = os.environ["API_KEY"]
ALLOWED_ORIGINS = [o.strip() for o in os.environ.get("ALLOWED_ORIGINS","").split(",") if o.strip()]
```
**2. Roles y *tenants* (siguiente):** modelo `client_id` en todos los recursos, roles `cliente / analista / administrador / auditor`, MFA para analistas.
**3. Endpoint de borrado:** exigir rol administrador + registro de auditoría + confirmación en dos pasos.
**4. Pasarela de modelos (`llm_gateway`):** proveedor configurable **por *tenant***; **redacción de PII** antes de enviar; registro de proveedor, región y modelo en cada llamada; cláusula contractual de no entrenamiento.
**5. Zep:** quitarlo de la ruta del informe V3 (ver R-17) o autoalojar el grafo (alternativa de código abierto) cuando se necesite.
**6. Cabeceras y límites:** límite de tamaño de carga, validación de tipos, *rate limiting*, cabeceras de seguridad, registro sin datos personales.

### Criterio de aceptación
- Petición sin `X-API-Key` a cualquier `/api/*`: **401**.
- `Origin` no listado: bloqueado por CORS.
- Prueba que verifica que el *payload* enviado al LLM **no contiene** correos ni teléfonos (reutilizar el escáner PII de `compliance.py`).

---

# PARTE II — HALLAZGOS S1 (INVALIDAN UN MÓDULO DEL DOCUMENTO MAESTRO)

## 12. R-08 · EL VALIDADOR ES PERMISIVO (S1)

Archivo: `backend/app/services/validators.py` (158 líneas, 45 reglas).

### 12.1 Defectos encontrados

| Tipo de defecto | Reglas | Qué pasa |
|---|---|---|
| **Valen `True` fijo** (no evalúan nada) | V-13 (L93), V-18 (L70), V-19 (L71), V-22/23/24 (L107-109), V-30 (L121), V-34 (L128), V-36 (L130), V-39 (L136), V-44 (L144) | 11 de 45 reglas **nunca fallan** |
| **Aprueban por defecto si falta el dato** | V-26, V-27, V-28, V-29 (sin `calibration_result`), V-41, V-32/V-33/V-35 (sin investigación secundaria), V-45 (sin firma) | Un informe **sin calibración, sin fuentes y sin firma** igual pasa |
| **Umbral distinto al del Maestro** | V-02: ciudad dominante ≤ **65%** (Maestro: tope ≈ 35%); V-20: apertura repetida ≤ **35%** y solo si hay ≥10 citas (Maestro: **3%**) | Tolerancia ~10× mayor |
| **Regla mal formulada** | V-20 mide aperturas de **3 palabras**; «Hablando claro, sí / ¿el / me» difieren en la 3.ª palabra → **no detecta** la repetición | Tu reporte COFRE pasa |
| **Regla mal formulada** | V-21 solo bloquea si **todas** las fricciones valen exactamente 1,0 | 13 canales al 50%/60% pasan |
| **Regla trivial** | V-06 pasa si el mecanismo de cobro tiene cualquier valor (por defecto «tarifa_fija»); V-05 solo verifica que exista el campo; V-01 solo `N > 0`; V-10 solo ≥12 filas | No detectan las contradicciones que debían |
| **Regla incompleta** | V-17 compara `PMC ≤ OPP ≤ PME` (omite IDP) y el motor **reordena** OPP/IDP si salen invertidos | Oculta la anomalía |
| **No bloquea la entrega** | El endpoint `/v3/report/generate` devuelve el informe aunque el estado sea `BLOQUEADO` | El «bloqueo» es solo informativo |
| **Firma por defecto** | `analyst_signature` vale `"Analista Principal Prospéctica"` si no se envía (`api/v3.py:316`, `report_builder_v3.py:71`) | **Firma humana falsa** |

### 12.2 Reparación exacta (código)

**V-45 (firma real):**
```python
DEFAULT_SIGNATURES = {"", "analista principal prospéctica"}
sig = (analyst_signature or "").strip().lower()
add_rule("V-45", "Gobernanza", "BLOQUEO", bool(sig) and sig not in DEFAULT_SIGNATURES,
         "Firma de analista humano (no valor por defecto)")
# api/v3.py:316  →  eliminar el valor por defecto; exigir el campo y registrar user_id del analista
```

**V-20 (diversidad de aperturas) — medir sobre TODO el corpus y con 2 palabras:**
```python
def opening(txt, n=2):
    w = re.findall(r"\w+", txt.lower())
    return " ".join(w[:n])

texts = [t for t in all_agent_texts(bundle) if t]              # todos los textos, no solo sample_quotes
if len(texts) >= 20:
    top_share = Counter(opening(t) for t in texts).most_common(1)[0][1] / len(texts)
    ok = top_share <= Config.V20_MAX_OPENING_SHARE              # 0.05 inicial; 0.03 meta
else:
    ok = False                                                  # corpus insuficiente = no validable
```

**V-21 (uniformidad de fricción):**
```python
rates = [round(r, 3) for r in fr_rates]
max_same = max(Counter(rates).values()) if rates else 0
ok = len(rates) >= 3 and max_same <= 2 and statistics.pstdev(rates) >= 0.03
```

**V-02 (ciudad dominante)** usar el tope del estudio:
```python
cap = study_context.get("city_cap", 0.35)
ok = max_city_share <= cap
```

**V-06 (modelo evaluado = modelo confirmado):**
```python
confirmed = study_context.get("business_model", {}).get("revenue_mechanism")
evaluated = bundle["pricing_econometrics"].get("mechanism_evaluated")
ok = bool(confirmed) and confirmed == evaluated and study_context.get("confirmed") is True
```

**V-05 (conciliación):**
```python
rev_unit = fin["revenue_per_unit"]; price = pricing["recommended_price"]
mix_explained = bool(fin.get("mix_explanation"))
ok = (abs(rev_unit - price) / max(price, 1) <= 0.05) or mix_explained
```

**V-17:** validar `PMC ≤ OPP ≤ IDP ≤ PME` **sin reordenar** en el motor; si se invierte, registrar advertencia.

**Reglas triviales (V-13, V-18, V-19, V-22, V-23, V-24, V-30, V-34, V-36, V-39, V-44):** implementar o **retirar del conteo de «45 reglas»**. Mientras estén en `True`, el informe debe decir «34 reglas activas».

**Bloqueo efectivo:**
```python
# api/v3.py  y  report_agent.py
res = ReportBuilderV3().build_report(...)
if res["validation_report"]["status"] == "BLOQUEADO":
    return jsonify({"success": False, "error": "informe bloqueado por validador",
                    "blocking_errors": res["validation_report"]["blocking_errors"]}), 422
```
(Opcional: permitir entrega solo como **borrador** marcado «NO PUBLICABLE».)

### 12.3 Criterio de aceptación (pruebas de mutación)
| Mutación | Regla que debe fallar |
|---|---|
| Embudo con etapas 2–3 al 100% | V-12 |
| 13 canales con fricción 0,5/0,6 | V-21 |
| 12 citas que empiezan con «Hablando claro» | V-20 |
| Informe sin firma | V-45 |
| Sin calibración | V-26, V-27, V-28, V-29 |
| Mecanismo evaluado ≠ confirmado | V-06 |
| Ingreso por unidad 45% sobre el precio sin explicación | V-05 |
| Reporte COFRE real (`cofre_report_b19af10de376.md`) | **≥ 8 reglas en BLOQUEO** (hoy: 4) |

---

## 13. R-09 · PERSONA ENGINE V2: DESCONECTADO Y SIN MICRODATOS (S1)

Archivo: `persona_engine_v2.py` (249 líneas).

| Maestro §8 | Código real |
|---|---|
| Esqueleto desde **microdatos DANE** (distribución conjunta) | **Azar** con diccionarios: edad uniforme 21–62 (sin 18–20 ni 63+), sexo 50/50, sin correlaciones |
| Vida digital y financiera con datos MinTIC/Superfinanciera | Valores sorteados de listas fijas |
| Psicografía (LAPOP, correlacionada) | Rasgos sorteados (`imperfection_trait`); el flujo vigente (`DemographicSampler`) usa **MBTI** sorteado |
| Estilo regional con topes | **Aperturas de frase fijas** por actitud |
| Historia y memoria con efectos causales | Lista corta de eventos sin efecto en las respuestas |
| Una llamada por agente, ≥2 familias de modelos | `model_family` es **solo una etiqueta** (rotación), no enruta llamadas |
| Integrado al estudio | **Solo lo usa el endpoint `/personas/v2/generate`**; el estudio sigue usando `DemographicSampler` |

### Reparación exacta
1. **Conectar:** `survey_engine` y los adaptadores de canal deben consumir fichas de `PersonaEngineV2`, no de `DemographicSampler`. Eliminar la ruta antigua o marcarla «legacy».
2. **Microdatos:**
```python
# persona_engine_v2.py
class MicrodataSampler:
    def __init__(self, geih_path, ecv_path): ...      # CSV/Parquet procesados con licencia/uso permitido
    def sample_joint(self, n, city, strata): ...      # muestreo conjunto con pesos de expansión
```
   Con datos no disponibles, **declarar «sin microdatos»** y degradar a nivel C (no inventar distribuciones).
3. **Rasgos:** reemplazar MBTI por rasgos con respaldo (confianza interpersonal/institucional, aversión al riesgo, sensibilidad al precio, alfabetización financiera, apertura a lo nuevo), con correlaciones documentadas.
4. **Actitud derivada** (R-01, paso 3), no sorteada.
5. **Imperfecciones humanas** (Maestro §8.4): parámetros por agente (`aquiescencia`, `deseabilidad_social`, `fatiga_umbral`, `prob_inconsistencia`, `prob_no_respuesta`) **aplicados** en `AgentSurveyRunner` (p. ej., cortar la atención después de la pregunta N, introducir *straight-lining* con probabilidad `p`).
6. **Estilo:** muestrear rasgos de estilo (registro, tratamiento, regionalismos con tope, longitud) y **dejar que el LLM redacte**; prohibir plantillas fijas.
7. **Memoria:** guardar eventos de vida y consultarlos en cada llamada.

### Criterio de aceptación
- Marginales de edad/sexo/estrato/ocupación del cohorte dentro de ±3 pp de DANE por ciudad.
- Correlación ingreso–educación del cohorte ≥ 0,3 (valor inicial; comparar con microdatos).
- Distinct-2 y similitud semántica dentro de umbral (Maestro §8.6).

---

## 14. R-10 · CANALES: PLANTILLAS FIJAS (S1)

Archivos: `backend/app/channels/adapters/_helpers.py`, `whatsapp_1on1.py` y demás adaptadores.

### Evidencia
- **Ningún adaptador de canal llama a un LLM** (búsqueda de `LLMClient`, `chat_json`, `openai` en `channels/` → vacío).
- Los «chats de WhatsApp» son **3 plantillas** (una por actitud: promotor / escéptico / crítico) con huecos para saludo, medio de pago, tema y ciudad.
- Las plantillas **incluyen objeciones de COFRE incrustadas** (pago anticipado, NIT, «tumbe», Nequi/PSE/Efecty). **Cualquier idea evaluada heredaría esas objeciones**; el libro de códigos «OBJ_DESCONFIANZA_PAGO 43,5%» refleja el porcentaje de agentes escépticos+críticos (≈25%+20%), no un hallazgo.
- La **fricción** se calcula con una función *hash* determinística sobre `actor_id`, ronda y canal, con una tasa base por canal (no depende del agente ni del producto).
- Los saludos «Hablando claro» y «Ajá compa» de tus reportes **no están en este código** (versión anterior).

### Reparación exacta
1. **Sacar el contenido de dominio de los adaptadores**: los adaptadores solo definen el **formato del canal** (longitud, estilo, restricciones: audio, texto, foro).
2. **Generar el texto con LLM** a partir de: ficha de persona + idea confirmada + estímulo + formato de canal.
3. **Fricción emergente:** que sea un resultado de la decisión del agente (p. ej., «abandonó en el pago porque no vio NIT») y no un *hash*.
4. **Controles de diversidad** (Maestro §8.6): rechazar y regenerar mensajes que violen topes de repetición.
5. Mantener las plantillas solo como **modo de prueba sin LLM** con marca explícita (`generation_mode="template"`).

### Criterio de aceptación
- La misma ejecución con dos ideas distintas produce libros de códigos **distintos** (distancia de Jaccard < 0,5 en códigos dominantes).
- V-20 y V-21 pasan con la regla corregida (R-08).

---

## 15. R-11 · EMBUDO TAUTOLÓGICO (S1)

Archivo: `backend/app/services/analytics/funnel_and_cdj.py`.

| Etapa | Cómo se calcula | Por qué da 100% |
|---|---|---|
| Descubrimiento | Todo el universo, por definición | No se mide |
| Consideración | `pain_score ≥ 5` | El generador casi siempre produce dolor ≥ 5 |
| Intención | `nms_intent_cheap ≥ 3` | El generador **solo emite 3 o 4** → siempre verdadero |
| Adopción | Regla sobre intención y precio | Aquí aparece la primera caída (45%) |

La caída «emergente» se aplica solo si hay señales de fricción; en tus reportes no se activó.

### Reparación exacta
1. Definir cada etapa con **preguntas medidas a los agentes** (conoce el producto, lo consideraría, intención de compra en escala) y no con umbrales sobre campos sintéticos.
2. **Descubrimiento** depende del canal y del presupuesto de la campaña (no 100%).
3. Reglas de consistencia: etapas **no crecientes**; ninguna intermedia = 100% si existen agentes con objeciones registradas (V-12).
4. La intención se descuenta por sesgo hipotético antes de la adopción; el factor se guarda en el *bundle* y se recalibra con datos reales (R-16).

---

## 16. R-12 · FINANZAS (S1)

Archivo: `backend/app/services/analytics/funnel_finance.py` (363 líneas).

### 16.1 Defectos (con líneas)
| # | Defecto | Línea | Efecto |
|---|---|---:|---|
| F-1 | **Sensibilidad inventada:** `base_24m_cash*0.58 - 18_000_000`, `base_24m_cash - 22_500_000`, `base_24m_cash - 15_000_000` | 193, 199, 205 | No se reejecuta el modelo; **«conversión −30%» da mejor caja (−113,6 M) que la base (−164,8 M)** — ilógico |
| F-2 | `monthly_m1_m24` devuelve `sc_monthly_details` (**último escenario del bucle = optimista**) | 357 (`if "sc_monthly_details" in locals()`) | El detalle mes a mes M1–M24 **no corresponde al caso base** que usan el resumen y la caja |
| F-3 | Monte Carlo con **semilla fija 42** y solo **3 variables** (CPL, conversión, crecimiento); precio, costo variable, OPEX, atach y churn **no varían** | 283 | Intervalos subestimados; resultado idéntico entre ejecuciones |
| F-4 | Crecimiento mensual **fijo 6% / 11% / 16%** compuesto 24 meses (≈ ×11 en leads en el escenario base) | — | Escenarios arbitrarios, no derivados de percentiles |
| F-5 | OPEX fijo **COP 4.200.000** y costo variable **35% del ticket** por defecto para **cualquier** negocio; *upsell* a **2,5× el precio** con *attach* 12–18% | — | El ingreso por transacción (≈ COP 36.250 sobre un precio de 25.000) sale de este *upsell* inventado |
| F-6 | «Margen de contribución» resta **25% del CAC** | — | Mezcla adquisición con contribución (conceptualmente incorrecto) |
| F-7 | `has_proven_recurrence` es **verdadero por supuesto** (tasa de recompra 1,6 si ticket < 25.000) | — | V-07 se «satisface» con un supuesto, no con evidencia |

### 16.2 Reparación exacta

**F-1: sensibilidad real (reejecutar el modelo).**
```python
def _simulate(self, params) -> SimulationResult:      # refactor de las líneas ~128–160
    ...
def sensitivity(self, base_params):
    cases = {
      "conversion_-30%": {**base_params, "conv": base_params["conv"] * 0.70},
      "cpl_+50%":        {**base_params, "cpl":  base_params["cpl"]  * 1.50},
      "opex_+20%":       {**base_params, "opex": base_params["opex"] * 1.20},
      "churn_+30%":      {**base_params, "churn": base_params["churn"] * 1.30},
    }
    return {k: self._simulate(p).cash_24m for k, p in cases.items()}
```
Prueba: la caja de «conversión −30%» **debe ser peor** que la base.

**F-2: guardar el detalle del caso base.**
```python
for sc_name, sc_params in scenarios.items():
    ...
    if sc_name == "base":
        base_monthly_details = sc_monthly_details
...
"monthly_m1_m24": base_monthly_details,
```

**F-3: Monte Carlo correcto.**
- Semilla **configurable y registrada** (`bundle["monte_carlo"]["seed"]`).
- Variables con distribución PERT/triangular: CPL, conversión, ticket, costo variable, OPEX, *attach*, churn, crecimiento; con **correlaciones** declaradas.
- ≥ 5.000 corridas; reportar P10/P50/P90, probabilidad de equilibrio < M24 y de caja negativa.
- Escenarios conservador/base/optimista **derivados** de P10/P50/P90.

**F-5/F-6/F-7:**
- Mover constantes a `StudyContext.business_model` (OPEX, costo variable, *attach*, precio *upsell*) **obligatorias con confirmación del cliente**; si faltan, el informe lo declara y baja la confianza.
- Calcular **MC = ingreso unitario − costos variables**; CAC se trata **aparte** (LTV/CAC, *payback*).
- `has_proven_recurrence` solo con evidencia (datos reales N2/N3).

### Criterio de aceptación
- Con una sola variable alterada, la caja cambia en la dirección económica esperada (pruebas de monotonicidad).
- `monthly_m1_m24[11]["cash"]` coincide con la caja M12 del caso base.

---

## 17. R-13 · INFORME V3: ESQUELÉTICO Y CON *BUGS* (S1)

Archivo: `report_builder_v3.py` (402 líneas). Corrí un informe de prueba.

### Hallazgos medidos
- **18 capítulos, ~1.200 palabras en total** (varios con 16–45 palabras).
- **Tabla del registro de evidencias imprime «-» en todas las columnas** (`:304`): lee `source_id`, `institution`, `year`, pero el registro usa `evidence_id`, `source_name`, `period`.
- **Tabla de competidores imprime «-»** (`:324`): lee `category`, `pricing_model`, `differentiator`; la matriz usa `type`, `price_model`, `strength`.
- **DOFA, capítulo 16 y capítulo 17 son texto fijo**, independientes de los datos.
- **Firma pre-llenada** («Analista Principal Prospéctica»).
- `[SINTÉTICO·CALIBRADO]` **incondicional**; todas las normas del capítulo legal etiquetadas `[VERIFICADO]` sin verificar (solo Ley 1581 y 1480 genéricas).
- **Veredicto** decidido por el **signo del NPS** y el *gate*; ignora caja, LTV/CAC y punto de equilibrio.
- El grado de confianza del encabezado se calcula **antes** de validar.
- Los capítulos **no coinciden** con el Maestro §4.1: faltan **brief/hipótesis (cap. 2)**, **JTBD y segmentación (cap. 7)** y el **plan de validación con umbrales (cap. 17)**.

### Reparación exacta
1. **Corregir claves** (parche directo):
```python
# report_builder_v3.py:304
rows = "\n".join(
    f"| {e.get('evidence_id','-')} | {e.get('source_name','-')} | {e.get('period','-')} | {e.get('label','[SUPUESTO]')} |"
    for e in ev) or "| - | Sin fuentes verificadas | - | - |"
# :324
f"| {c.get('name','-')} | {c.get('type','-')} | {c.get('price_model','-')} | {c.get('strength','-')} |"
```
2. **Etiquetar por dato**, no por capítulo: la etiqueta sale del origen (`ledger.label`, `calibration.status`, `generation_mode`).
3. **Orden de operaciones:** primero validar, luego calcular el grado, luego redactar el encabezado.
4. **Veredicto multi-criterio:** reglas explícitas sobre (gate, caja P50/P10, LTV/CAC, payback, objeciones críticas, regulación). Documentar la matriz de decisión.
5. **Capítulos de contenido:** generarlos con el redactor (Maestro G.4: *solo cifras del bundle*) y el verificador numérico, no con plantillas.
6. **Capítulos faltantes:** implementar 2 (brief/hipótesis falsables), 7 (JTBD/segmentos) y 17 (experimentos con umbrales **fijados antes**).
7. **Firma:** solo con analista autenticado (R-08).
8. **Capítulo 14 legal:** normas aplicables al **negocio del cliente**, con fecha y fuente (de la investigación secundaria real).

### Criterio de aceptación
- Un informe N1 de referencia tiene ≥ 8.000 palabras, 0 celdas «-» en tablas de datos y **todas** las cifras con etiqueta derivada de su origen.
- Prueba: ningún capítulo contiene frases fijas idénticas entre dos estudios de ideas distintas, salvo las plantillas legales de aviso.

---

## 18. R-14 · REPRODUCIBILIDAD E INTEGRIDAD (S1)

| Hallazgo | Ubicación | Reparación |
|---|---|---|
| El *hash* del *bundle* **incluye `generated_at`** → distinto en cada ejecución; «reproducible» es falso | `bundle_builder.py:95,115` | Calcular el *hash* **sin** `generated_at` (y sin campos volátiles) |
| «**Cobertura 100%**» es una **tautología**: el denominador es la suma de los mismos conteos que el numerador | `data_loader.py:173` | Contar registros **crudos** (incluidos los descartados o con error) y reportar `parseados / crudos`; listar descartes |
| Registros heredados se convierten en ciudad «Legado» y actitud «neutral» | `data_loader.py` | No mezclar legado con estudios V3; excluir o marcar |
| Semillas/versiones/modelos no se guardan por respuesta | varios | Registrar `seed`, `model`, `prompt_hash`, `engine_version`, `commit` |

```python
# bundle_builder.py
hash_payload = {k: v for k, v in core_payload.items() if k not in ("generated_at", "sha256_hash")}
canonical = json.dumps(hash_payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
core_payload["sha256_hash"] = hashlib.sha256(canonical).hexdigest()
```
**Criterio:** dos ejecuciones con la misma semilla, datos y versiones generan **el mismo hash**.

---

## 19. R-15 · CONECTOR GITHUB (S1)

`github_connector.py` (63 líneas) **no realiza ninguna llamada a la API de GitHub**: procesa metadatos o texto que se le pasan. El Maestro §10 exige lectura segura por repositorio con permisos mínimos.

### Reparación exacta
- Autenticación con **GitHub App** (permisos de solo lectura, por repositorio), token cifrado y expirable.
- Lectura de: README, docs, estructura de directorios, *issues*, actividad de *commits*, licencia, dependencias (sin descargar el código completo).
- **Escáner de secretos** y descarte automático.
- Registro de **consentimiento por repositorio** y de retención.
- Salidas: ficha de producto para el `StudyContext` y señales de riesgo técnico.
- Pruebas con repositorios de ejemplo y con un repositorio privado sin permiso (debe fallar con 403).

---

## 20. R-16 · DATOS REALES Y RECALIBRACIÓN (S1)

`/real-data/upload` y `/calibration/update` solo ejecutan **`BayesianCalibrator.update_with_real_data`** sobre **una tasa de conversión** (prior Beta-Binomial). No actualizan sesgos de personas, estilo, descuento de intención ni anclas, ni comparan distribuciones.

### Reparación exacta
- Esquema `real_data_batch` (tipo, n, anonimización, consentimiento, canal).
- **Comparador sintético vs. real** por pregunta y segmento (distribuciones, *ranking* de objeciones).
- Actualización de parámetros por **sector/ciudad**: descuento intención→acción, aquiescencia, desconfianza, sensibilidad al precio.
- Registro auditado de cada cambio (parámetro, antes/después, evidencia).
- Regla V-31: con datos reales, **prevalecen** y se muestran lado a lado.

---

# PARTE III — HALLAZGOS S2 (DEUDA TÉCNICA QUE BLOQUEA LA ESCALA)

## 21. R-17 · DEPENDENCIAS Y ACOPLAMIENTO

| Hallazgo | Detalle | Reparación |
|---|---|---|
| `camel-oasis==0.2.5` **no se instala en Python 3.12** (requiere < 3.12) pero `pyproject` declara `>=3.11,<3.13` | Instalación falla en 3.12 | Fijar `requires-python = ">=3.11,<3.12"` o actualizar OASIS; documentar |
| `zep-cloud` debe estar fijado (3.25.0) | Versiones nuevas rompen `from zep_cloud import BatchAddItem` | Fijar versión y añadir prueba de importación |
| **`ZEP_API_KEY` obligatoria incluso para el informe V3** | `ReportAgent.__init__` instancia `ZepToolsService` y falla sin clave; `Config.validate()` también | Inyección de dependencias: Zep **opcional**; el informe V3 no debe requerirlo |
| Mensajes y *logs* en chino; marca MiroFish en 44 archivos | `config.py`, `logger`, `locales` | Traducir/limpiar (respetando avisos legales, R-06) |
| `SECRET_KEY` y claves por defecto | R-07 | Obligatorias, sin valor por defecto |

---

## 22. R-18 · PRUEBAS

### Medición
| Suite | Resultado |
|---|---|
| Comando del README (6 suites V3 + `test_m1…`) | **28/28 pasan**, **solo si `ZEP_API_KEY` está definida**; sin ella falla `test_v3_phase6` |
| Suite completa | **≈ 68–70 fallos**; **59 pruebas e2e** (`tests/e2e_prospectica/*`) dependen de **datos locales** (`uploads/projects/proj_…`, PDF de referencia de COFRE) **que no están en el repositorio** (404 / «Missing COFRE reference PDF») |
| Fallos de aserción funcional (ejemplos observados) | «promotores generan fricción», «reemplazo crítico→promotor 0,5 vs 0,1667», `452 == 528`, y una prueba que **exige «ESOMAR»** en un capítulo que ahora dice «Ficha de Transparencia Sintética» (**prueba contradictoria con el Maestro**) |

### Problemas de fondo
1. **Pruebas no herméticas:** no corren en un clon limpio ni en CI.
2. **Las pruebas V3 verifican presencia, no corrección:** pasan 28/28 con un validador que aprueba por defecto (R-08) y una calibración falsa (R-02).
3. No hay pruebas de **ablación**, **semilla**, **mutación**, **estudios dorados** ni de **regresión de calibración** (Maestro §13.9).

### Reparación exacta
- Fixtures **versionados y sintéticos** en `tests/fixtures/` (sin depender de `uploads/`); marcar e2e con datos locales como `@pytest.mark.local_data` y excluirlos de CI.
- Corregir o eliminar la prueba que exige «ESOMAR».
- Añadir las pruebas de aceptación de este documento (§25) y una **matriz CI** (Python 3.11).
- Cobertura mínima en módulos V3 (≥ 80%) y *lint*/*type-check*.

---

## 23. R-19 · COUNTRY PACKS

| País | Estado real |
|---|---|
| Colombia (`co`) | Pack completo con `archetypes.yaml`, `cities.json`, `sources.yaml`, `taxonomy_stratum.yaml` (revisar vigencia de datos) |
| México, Perú, Chile | `pack.yaml` de **12–15 líneas** con `status: "planned"`; **sin** anclas, fuentes, arquetipos, marco legal ni expertos |

**Reparación:** no anunciar MX/PE/CL como disponibles; aplicar la plantilla del Maestro (Anexo I) y exigir su criterio de aceptación (≥ 40 anclas, revisión legal y de experto local, *backtesting* local) antes de activar cada país.

---

## 24. R-20 · FRONTEND

| Hallazgo | Detalle | Reparación |
|---|---|---|
| Solo `confirmStudyContext` se usa | `frontend/src/api/v3.js` define 7 funciones (brief, investigación, calibración, datos reales, *backtesting*…); **solo `Step1GraphBuild.vue` importa una** | Construir pantallas: brief, evidencias, gate de calibración, validador, datos reales, firma de analista |
| El paso de informe llama al flujo antiguo | `report.js` → `/api/report/generate` | Apuntar al flujo V3 y mostrar el **Informe de Consistencia** |
| Texto de interfaz con ESOMAR/ISO 20252 | `locales/es.json` (`step04Desc`) | Cambiar a «ficha de transparencia sintética» |
| Marca MiroFish | 44 archivos, logos incluidos | Reemplazar (respetando avisos de licencia, R-06) |
| Sin indicación de modo | La UI no distingue estudio heurístico vs. con agentes | Rótulo visible de `generation_mode` y del grado de confianza |

---

# PARTE IV — PLAN DE REPARACIÓN

## 25. PRUEBAS DE ACEPTACIÓN QUE DEBEN EXISTIR (HOY FALLAN O NO EXISTEN)

Se crean **primero** (desarrollo guiado por pruebas). El trabajo termina cuando todas pasan.

| ID | Prueba | Qué demuestra | Hoy |
|---|---|---|:-:|
| T-01 | `test_idea_changes_outcome` (dos ideas distintas → NPS o curva distintos) | La simulación depende de la idea | ❌ falla |
| T-02 | `test_optimum_not_tied_to_ladder` (lista ×10 → no basta con escalar) | El precio se descubre, no se copia | ❌ falla |
| T-03 | `test_seed_variability_bounded` (CV entre 2% y 25%) | Hay variabilidad real y acotada | ❌ falla |
| T-04 | `test_attributes_matter` (barajar estrato/ciudad cambia métricas por segmento) | Los atributos de la persona influyen | ⚠️ parcial |
| T-05 | `test_funnel_not_tautological` (etapas 2–3 < 100% con objeciones) | Embudo real | ❌ falla |
| T-06 | `test_sensitivity_monotonic` (conversión −30% empeora la caja) | Sensibilidad coherente | ❌ falla |
| T-07 | `test_base_monthly_matches_base_cash` | `monthly_m1_m24` = caso base | ❌ falla |
| T-08 | `test_bundle_hash_reproducible` (misma semilla → mismo hash) | Reproducibilidad | ❌ falla |
| T-09 | `test_coverage_counts_raw_records` | Cobertura no tautológica | ❌ falla |
| T-10 | Mutaciones del validador (tabla de §12.3) | Cada regla detecta su falla | ❌ 4 de 8 |
| T-11 | `test_no_default_pass_without_calibration` | Falla cerrado | ❌ falla |
| T-12 | `test_signature_required` | Firma humana real | ❌ falla |
| T-13 | `test_ledger_has_snapshot_and_content_hash` | Evidencia real | ❌ falla |
| T-14 | `test_backtest_empty_without_cases` | Sin casos, sin métricas | ❌ falla |
| T-15 | `test_api_requires_key` / `test_cors_blocks_unknown_origin` | Seguridad básica | ❌ falla |
| T-16 | `test_no_pii_sent_to_llm` | Minimización | ❌ no existe |
| T-17 | `test_report_tables_have_no_dash_cells` | Informe sin *bugs* de render | ❌ falla |
| T-18 | `test_chapters_differ_between_ideas` | Capítulos no son plantillas | ❌ falla |
| T-19 | Suite hermética en CI (Python 3.11, sin `uploads/`) | Reproducible por terceros | ❌ no existe |
| T-20 | `test_cofre_report_blocked` (tu reporte real → ≥ 8 reglas en BLOQUEO) | El validador habría evitado el problema | ❌ 4 reglas |

### 25.1 Código de las pruebas clave
```python
# backend/tests/test_v3_acceptance.py
import statistics as st
from app.services.demographic_sampler import DemographicSampler
from app.services.agent_survey_runner import AgentSurveyRunner   # tras R-01

LADDER = [5000, 12000, 25000, 45000, 80000]

def study(topic, ladder=LADDER, seed=1234, n=312):
    # misma infraestructura que el flujo real
    ...
    return {"nps": ..., "gg": [...], "optimum": ...}

def test_idea_changes_outcome():
    a, b = study("escrow de pagos"), study("paseo de perros")
    assert abs(a["nps"] - b["nps"]) > 3.0 or a["gg"] != b["gg"]

def test_optimum_not_tied_to_ladder():
    a = study("escrow de pagos")
    b = study("escrow de pagos", ladder=[p * 10 for p in LADDER])
    assert not (b["optimum"] == 10 * a["optimum"] and a["gg"] == b["gg"])

def test_seed_variability_bounded():
    vals = [study("escrow de pagos", seed=s)["nps"] for s in range(10)]
    cv = st.pstdev(vals) / max(abs(st.mean(vals)), 1e-9)
    assert 0.02 < cv < 0.25
```

---

## 26. HOJA DE RUTA POR FASES

> **Regla de oro:** no se escribe una línea del Persona Engine nuevo ni de capítulos nuevos **hasta que pasen T-01 a T-03**, porque sin ellas la simulación no responde a la idea evaluada.

### FASE A — «DETENER LA HEMORRAGIA» (primeros días)
**Objetivo:** que nadie, incluido tú, use ni muestre resultados falsos.

| # | Tarea | Hallazgo | Archivos | Tamaño |
|---|---|---|---|:-:|
| A-1 | Reemplazar `image:` por `build: .` y levantar **tu** código; imprimir versión/commit | R-05 | `docker-compose.yml`, `Dockerfile`, `api` (`/api/version`) | S |
| A-2 | Rotular el modo actual como **heurístico**; informe con marca de agua y grado máximo D | R-01 | `survey_engine.py`, `report_builder_v3.py` | S |
| A-3 | **Retirar el tablero de *backtesting*** y los 15 casos inventados | R-03 | `backtesting.py`, `api/v3.py`, UI | S |
| A-4 | Cambiar etiquetas: lo no verificado pasa de `[VERIFICADO]` a `[SUPUESTO]`; quitar `[SINTÉTICO·CALIBRADO]` incondicional | R-02, R-04 | `secondary_research.py`, `report_builder_v3.py` | S |
| A-5 | Autenticación por API key, CORS con lista, `SECRET_KEY`/`API_KEY` obligatorias, proteger `DELETE` | R-07 | `__init__.py`, `config.py`, `api/v3.py` | S |
| A-6 | Corregir README (licencia, «derechos reservados») y añadir `NOTICE`; **abrir conversación con abogado de PI** | R-06 | `README.md`, `NOTICE` | S |
| A-7 | Parches de *bugs*: V-45 sin firma por defecto, claves de tablas del informe, `monthly_m1_m24`, *hash* sin `generated_at`, cobertura real | R-08, R-12, R-13, R-14 | ver §12, §16, §17, §18 | S |
| A-8 | Validador: **fallar cerrado** (V-26 a V-29, V-41, V-32/33/35) y **bloquear la entrega** | R-08 | `validators.py`, `api/v3.py` | S |

**Criterio de salida A:** T-07, T-08, T-09, T-11, T-12, T-14, T-15, T-17 en verde; `GET /api/version` muestra el commit; ningún tablero muestra cifras de precisión.

### FASE B — «QUE LA SIMULACIÓN SIMULE» (semanas 2–5)
| # | Tarea | Hallazgo | Tamaño |
|---|---|---|:-:|
| B-1 | `llm_gateway` con proveedor configurable, redacción de PII, registro de modelo/seed/prompt | R-07, R-01 | M |
| B-2 | `AgentSurveyRunner` (una llamada por agente; idea y estímulo en el prompt; esquema estricto) | R-01 | L |
| B-3 | Actitud derivada de rasgos (sin `ATTITUDE_WEIGHTS`) | R-01 | M |
| B-4 | Canales con texto generado por LLM; sin contenido de dominio en adaptadores; fricción emergente | R-10 | L |
| B-5 | Embudo con etapas medidas | R-11 | M |
| B-6 | Finanzas: sensibilidad real, Monte Carlo completo, escenarios derivados de percentiles, parámetros desde `StudyContext` | R-12 | M |
| B-7 | Diversidad y anti-repetición (reglas V-20, V-21 corregidas con corpus completo) | R-08, R-10 | M |

**Criterio de salida B:** T-01 a T-06, T-10 (≥ 8 mutaciones), T-20 en verde. **Hito de demostración:** correr COFRE y «paseo de perros» y comprobar que los informes difieren.

### FASE C — «DATOS REALES DE ANCLAJE» (semanas 4–10, en paralelo con B)
| # | Tarea | Hallazgo | Tamaño |
|---|---|---|:-:|
| C-1 | Persona Engine V2 con **microdatos** (GEIH/ECV) y rasgos con respaldo; integrarlo al flujo; retirar MBTI | R-09 | L |
| C-2 | Pasar anclas a `anchors.yaml` con fuente/fecha/`verified`; verificar ≥ 15 con captura y *hash* | R-02 | L (trabajo humano) |
| C-3 | `AnchorProbe` y *gate* real con fallo cerrado | R-02 | M |
| C-4 | Investigación secundaria real: tubería de búsqueda → captura → *hash* → ledger; TAM *bottom-up* independiente | R-04 | L |
| C-5 | `baseline_facts.yaml` con `verified:false` hasta confirmación | R-04 | S |
| C-6 | Esquema de casos de *backtesting* y `BacktestRunner`; reunir ≥ 10 casos reales | R-03 | L (trabajo humano) |

**Criterio de salida C:** T-13, T-14; gate ejecutable; ≥ 15 anclas verificadas; marginales demográficos dentro de ±3 pp de DANE.

### FASE D — «INFORME PROFESIONAL Y PRODUCTO» (semanas 8–14)
| # | Tarea | Hallazgo | Tamaño |
|---|---|---|:-:|
| D-1 | Capítulos con contenido real: brief/hipótesis, JTBD/segmentación, plan de validación con umbrales | R-13 | L |
| D-2 | Veredicto multi-criterio; grado de confianza **después** de validar; etiquetado por dato | R-13 | M |
| D-3 | Exportadores PDF/PPTX/XLSX/ZIP revisados con informes reales | R-13 | M |
| D-4 | Pantallas del frontend: brief, evidencias, gate, validador, datos reales, firma de analista | R-20 | L |
| D-5 | Conector GitHub con GitHub App y controles | R-15 | M |
| D-6 | Datos reales (N2/N3): comparador sintético vs. real y recalibración por parámetros | R-16 | L |

**Criterio de salida D:** T-17, T-18; informe N1 de referencia ≥ 8.000 palabras; firma de analista autenticado.

### FASE E — «PRODUCCIÓN» (semanas 12–20)
| # | Tarea | Hallazgo | Tamaño |
|---|---|---|:-:|
| E-1 | Roles, *tenants*, MFA, auditoría de acceso, retención y eliminación | R-07 | L |
| E-2 | Contenedores de producción (sin *root*, gunicorn, TLS), CI/CD, escaneo de dependencias | R-05 | M |
| E-3 | Resolución de **licencia** (opción A, B, C o D) ejecutada | R-06 | — (jurídico) |
| E-4 | Zep opcional o autoalojado; fijar y probar versiones; resolver `camel-oasis` | R-17 | M |
| E-5 | Pruebas herméticas + CI + cobertura; retirar o aislar e2e con datos locales | R-18 | M |
| E-6 | Limpieza de marca y mensajes (con atribuciones legales) | R-05, R-20 | S |
| E-7 | Country Packs MX/PE/CL: **no publicar** hasta cumplir Maestro Anexo I | R-19 | — |

**Criterio de salida E:** checklist de §28 completo.

---

## 27. BACKLOG DE TICKETS (EXACTO POR ARCHIVO)

| Ticket | Archivo(s) | Cambio exacto | Prioridad |
|---|---|---|:-:|
| BK-01 | `docker-compose.yml` | Línea 3 `image: ghcr.io/666ghj/mirofish:latest` → `build: .`; puertos a `127.0.0.1` | P0 |
| BK-02 | `Dockerfile` | Etapa de build + servidor de estáticos; `gunicorn "app:create_app()"`; usuario no *root* | P0 |
| BK-03 | `app/__init__.py:43` | CORS con `Config.ALLOWED_ORIGINS`; `before_request` con API key | P0 |
| BK-04 | `config.py:21` | Quitar valor por defecto de `SECRET_KEY`; añadir `API_KEY`, `ALLOWED_ORIGINS` | P0 |
| BK-05 | `api/v3.py` (`DELETE /project/<id>/data`) | Exigir rol administrador + auditoría | P0 |
| BK-06 | `api/v3.py:316`, `report_builder_v3.py:71` | Eliminar firma por defecto; exigir analista autenticado | P0 |
| BK-07 | `validators.py` (V-26..V-29, V-41, V-32/33/35, V-45) | Fallar cerrado | P0 |
| BK-08 | `validators.py` (V-02, V-06, V-05, V-20, V-21, V-17) | Reescritura de §12.2 | P0 |
| BK-09 | `validators.py` (11 reglas `True`) | Implementar o retirar del conteo | P1 |
| BK-10 | `api/v3.py` `/v3/report/generate`, `report_agent.py` | Responder 422 si el estado es `BLOQUEADO` | P0 |
| BK-11 | `report_builder_v3.py:304, :324` | Corregir claves de tablas | P0 |
| BK-12 | `report_builder_v3.py` | Etiquetas por dato; validar antes de calcular grado; veredicto multi-criterio | P1 |
| BK-13 | `analytics/bundle_builder.py:95,115` | *Hash* sin `generated_at` | P0 |
| BK-14 | `analytics/data_loader.py:173` | Cobertura sobre registros crudos | P0 |
| BK-15 | `analytics/funnel_finance.py:193-205` | Sensibilidad real (reejecutar el modelo) | P0 |
| BK-16 | `analytics/funnel_finance.py:357` | `monthly_m1_m24` = caso base | P0 |
| BK-17 | `analytics/funnel_finance.py:283` y vecinas | Monte Carlo configurable, multivariable, con correlaciones | P1 |
| BK-18 | `analytics/funnel_and_cdj.py` | Etapas medidas; reglas de consistencia | P1 |
| BK-19 | `survey_engine.py:240` | Renombrar a `_heuristic_baseline_record`; `generation_mode` | P0 |
| BK-20 | `agent_survey_runner.py` (nuevo) | Ejecutor de encuesta por agente | P0 |
| BK-21 | `demographic_sampler.py:28,218` | Quitar `ATTITUDE_WEIGHTS` como asignador | P1 |
| BK-22 | `persona_engine_v2.py` | Microdatos, rasgos con respaldo, imperfecciones, integración | P1 |
| BK-23 | `channels/adapters/*` | Quitar contenido de dominio; generación por LLM; fricción emergente | P1 |
| BK-24 | `calibration.py` + `country_packs/co/anchors.yaml` | Anclas verificables, `AnchorProbe`, *gate* real | P1 |
| BK-25 | `backtesting.py` + `backtest_cases/` | Eliminar casos inventados; esquema con procedencia | P0 |
| BK-26 | `secondary_research.py` + `baseline_facts.yaml` | Tubería real; etiquetas por verificación | P1 |
| BK-27 | `github_connector.py` | GitHub App, lectura segura, escáner de secretos | P2 |
| BK-28 | `api/v3.py` (`/real-data/upload`, `/calibration/update`) | Comparador sintético vs. real; actualización de parámetros | P2 |
| BK-29 | `llm_gateway` (nuevo) | Proveedor por *tenant*, redacción de PII, trazabilidad | P1 |
| BK-30 | `config.py`, `report_agent.py` | Zep opcional; el informe V3 no lo requiere | P1 |
| BK-31 | `pyproject.toml` | `requires-python` coherente con `camel-oasis`; fijar versiones | P1 |
| BK-32 | `tests/` | Pruebas T-01…T-20; fixtures herméticos; CI | P0 |
| BK-33 | `locales/es.json`, `frontend/src/*` | Quitar ESOMAR/ISO; pantallas V3; rótulo de modo | P1 |
| BK-34 | `README.md`, `NOTICE`, `LICENSE` | Coherencia legal y atribuciones | P0 |
| BK-35 | `.github/workflows/*` | Reemplazar los heredados por CI propio | P1 |

---

## 28. CHECKLIST «LISTO PARA VENDER»

**Integridad del motor**
- [ ] T-01 a T-06 en verde (la simulación responde a la idea, al precio y a las personas).
- [ ] Ninguna cifra del informe procede de constantes del código sin etiqueta `[SUPUESTO]`.
- [ ] Gate de calibración con ≥ 15 anclas **verificadas**.
- [ ] Investigación secundaria con captura y *hash* de contenido por evidencia.
- [ ] ≥ 10 casos de *backtesting* reales y verificables **antes** de publicar cualquier métrica de precisión.

**Validador y entrega**
- [ ] Reglas implementadas o retiradas del conteo; fallo cerrado; entrega bloqueada si hay BLOQUEO.
- [ ] Tu reporte COFRE real dispara ≥ 8 reglas.
- [ ] Firma de analista humano autenticado.

**Seguridad y legal**
- [ ] Autenticación, roles, CORS restringido, borrado protegido.
- [ ] Proveedor de LLM y región elegibles por cliente; PII redactada; DPA firmados.
- [ ] Decisión de licencia ejecutada (§10); README, `NOTICE` y contratos coherentes.
- [ ] Checklist legal del Maestro §14.10 completo.

**Operación**
- [ ] `docker compose up --build` ejecuta este repositorio; versión visible en el informe.
- [ ] CI con pruebas herméticas.
- [ ] Frontend con las pantallas del flujo V3.

---

## 29. DECISIONES QUE SOLO TÚ PUEDES TOMAR

| # | Decisión | Por qué bloquea |
|---|---|---|
| 1 | **Licencia** (opciones A–D, §10) | Define si el producto puede ser cerrado y cómo se contrata |
| 2 | **Proveedor(es) de LLM** y si hay regiones/contratos de no entrenamiento | Cumplimiento de datos (Ley 1581, art. 26) |
| 3 | Dónde conseguir **microdatos** (DANE) y quién verifica las **anclas** | Sin esto, la población no se puede calibrar |
| 4 | Quién será el **analista firmante** y el **experto local** | Requisito del Maestro; hoy la firma es falsa |
| 5 | Qué **casos de *backtesting*** usar (propios, de clientes, posteriores al corte de los modelos) | Única forma honesta de publicar «precisión» |
| 6 | Si **Zep** se mantiene, se autoaloja o se reemplaza | Dependencia obligatoria y transferencia de datos |
| 7 | **Nombre de la entidad** («Inc.» sugiere sociedad extranjera) | Efectos tributarios, contractuales y de datos |

---

# ANEXOS

## ANEXO A — INVENTARIO DE MÓDULOS V3 (LÍNEAS APROXIMADAS Y ESTADO)

| Módulo | Líneas | Estado | Comentario |
|---|---:|:-:|---|
| `validators.py` | 158 | 🟡 | 45 reglas; 11 fijas; defaults que aprueban |
| `persona_engine_v2.py` | 249 | 🔴 | Azar sin microdatos; desconectado del flujo |
| `calibration.py` | 204 | 🔴 | Anclas sin fuente; valores simulados por fórmula |
| `backtesting.py` | 62 | 🔴 | Casos inventados |
| `compliance.py` | 120 | 🟡 | Reglas por *regex* usadas por V-40/V-42/V-43 y el aviso sintético; el registro de consentimientos y la retención no se aplican en el flujo principal (no auditado a fondo) |
| `github_connector.py` | 63 | 🔴 | No consulta GitHub |
| `secondary_research.py` | 354 | 🔴 | 12 hechos fijos con etiqueta `[VERIFICADO]` |
| `report_builder_v3.py` | 402 | 🟡 | Esqueleto; *bugs* de tablas; firma por defecto |
| `report_exporters.py` | 136 | ⚪ | No auditado en profundidad |
| `api/v3.py` | 383 | 🟡 | Rutas presentes; sin autenticación; sin bloqueo |
| `analytics/pricing_econometrics.py` | ~260 | 🟢 | Matemática correcta; `unit_var_cost` por defecto 18.000 |
| `analytics/funnel_finance.py` | 363 | 🔴 | Ver R-12 |
| `analytics/funnel_and_cdj.py` | ~140+ | 🟡 | Etapas tautológicas |
| `survey_engine.py` / `demographic_sampler.py` | — | 🔴 | Ver R-01 |
| `channels/adapters/*` | — | 🔴 | Plantillas fijas |
| `country_packs/co` | — | 🟡 | Revisar vigencia |
| `country_packs/mx,pe,cl` | 12–15 c/u | 🔴 | Esqueletos |

Leyenda: 🟢 sólido · 🟡 parcial · 🔴 no cumple · ⚪ no auditado.

---

## ANEXO B — EXPERIMENTO DE ABLACIÓN (REPRODUCIBLE)

### B.1 Resultados medidos
```
A producto: escrow COFRE          NPS= -44.6  prom=16.7%  det=61.2%  aceptacion=[74.2, 60.9, 35.2, 10.3, 2.9]  optimo=25,000
B producto: app paseo de perros   NPS= -44.6  prom=16.7%  det=61.2%  aceptacion=[74.2, 60.9, 35.2, 10.3, 2.9]  optimo=25,000
C producto: SaaS de nómina        NPS= -44.6  prom=16.7%  det=61.2%  aceptacion=[74.2, 60.9, 35.2, 10.3, 2.9]  optimo=25,000
D misma idea, semilla 99          NPS= -41.3  prom=18.6%  det=59.9%  aceptacion=[74.7, 62.2, 37.6, 11.5, 3.0]  optimo=25,000
E misma idea, semilla 777         NPS= -44.2  prom=17.0%  det=61.2%  aceptacion=[74.3, 61.6, 36.6, 10.9, 2.9]  optimo=25,000
F escalera de precios x10         NPS= -44.6  prom=16.7%  det=61.2%  aceptacion=[74.2, 60.9, 35.2, 10.3, 2.9]  optimo=250,000
G solo Cartagena E3               NPS= -37.8  prom=19.6%  det=57.4%  aceptacion=[76.3, 65.4, 42.3, 11.1, 2.0]  optimo=25,000
H solo Bogotá E6                  NPS= -23.4  prom=23.7%  det=47.1%  aceptacion=[83.9, 77.8, 66.0, 44.9, 12.3]  optimo=45,000
```

### B.2 Script (ejecutar desde `backend/` con los módulos `camel`/`oasis` simulados si no están instalados)
```python
import statistics as st
from app.services.demographic_sampler import DemographicSampler
from app.services.survey_engine import SurveyEngine

def run(topic, ladder, seed, n=312, cities=None, strata=None):
    s = DemographicSampler("co")
    allocs = s.sample_allocations(count=n, country_code="co",
                                  target_cities=cities, target_strata=strata, seed=seed + n)
    recs = [SurveyEngine._synthesize_record(a, topic, ladder, seed_offset=seed) for a in allocs]
    nps = [r.nps_score for r in recs]
    prom = sum(x >= 9 for x in nps) / n * 100
    det  = sum(x <= 6 for x in nps) / n * 100
    gg   = [round(st.mean(r.gg_grid[str(p)] for r in recs) * 100, 1) for p in ladder]
    best = max(range(len(ladder)), key=lambda i: ladder[i] * gg[i])
    return f"NPS={prom-det:6.1f} prom={prom:4.1f}% det={det:4.1f}% acept={gg} optimo={ladder[best]:,}"

L = [5000, 12000, 25000, 45000, 80000]
print(run("COFRE escrow de pagos", L, 1234))
print(run("Aplicación de paseo de perros", L, 1234))
print(run("SaaS de nómina para microempresas", L, 1234))
print(run("COFRE escrow de pagos", [p * 10 for p in L], 1234))
```
**Interpretación:** si tras las reparaciones las líneas 1–3 siguen idénticas, **R-01 no está resuelto**.

---

## ANEXO C — PRUEBA DEL VALIDADOR CONTRA EL REPORTE COFRE REAL

Entrada: `cofre_report_b19af10de376.md` + *bundle* equivalente (embudo 308/308/308/139/51; 13 canales con fricción 0,5/0,6; 12 citas con aperturas repetidas; sin firma; sin calibración).

| Regla | Resultado actual | Debía |
|---|---|---|
| V-03 («NPS medio») | **BLOQUEO** ✔ | BLOQUEO |
| V-07 (CAC > MC) | **BLOQUEO** ✔ | BLOQUEO |
| V-12 (embudo 100%) | **BLOQUEO** ✔ | BLOQUEO |
| V-40 (ESOMAR/ISO) | **BLOQUEO** ✔ | BLOQUEO |
| V-20 (aperturas repetidas) | pasa ✘ | BLOQUEO |
| V-21 (fricción uniforme) | pasa ✘ | BLOQUEO |
| V-45 (firma) | pasa ✘ | BLOQUEO |
| V-26..V-29 (calibración) | pasan ✘ | BLOQUEO |
| V-05 (ingreso ≠ precio, ARPU ≈ 36.250 vs 25.000) | no evaluado ✘ | BLOQUEO si no hay mezcla explicada |
| V-06 (modelo de cobro) | pasa por defecto ✘ | BLOQUEO (COFRE es comisión) |

Resultado actual: **BLOQUEADO con 4 reglas**. Objetivo de la reparación: **≥ 8**.

---

## ANEXO D — ORÍGENES DE LAS CIFRAS DE TUS REPORTES COFRE (TRAZADO)

| Cifra en el reporte | De dónde sale realmente |
|---|---|
| Promotores 16,6% | Peso fijo de actitud «promotor» (≈17%) en `ATTITUDE_WEIGHTS` |
| Libro de códigos «desconfianza de pago 43,5%» | ≈ escépticos (25%) + críticos (20%) con plantillas que incluyen esa objeción |
| Precio óptimo COP 25.000 | Escalón central de la lista de precios (mediana); cambia con la lista |
| Ingreso por transacción ≈ COP 36.250 | Precio 25.000 + *upsell* inventado (2,5× el precio con *attach* 18%) |
| Sensibilidad «conversión −30%» = −113,6 M | `base_24m_cash × 0,58 − 18.000.000` (constante, no reejecución) |
| Cobertura 100% | Numerador = denominador |
| «Hablando claro», «Ajá compa» | **No existen en este repo**: versión anterior |
| Ficha «ESOMAR / ISO 20252» | **No existe en este repo**: versión anterior |

---

## ANEXO E — QUÉ CONSERVAR TAL CUAL
- `pricing_econometrics.py` (Van Westendorp, Gabor-Granger, isotonía PAV): matemática correcta; solo hay que dejar de reordenar OPP/IDP y parametrizar `unit_var_cost`.
- La **separación en servicios** y la API V3 como esqueleto.
- Las **suites V3** como base: se vuelven útiles al añadirles pruebas de comportamiento (§25).
- La **idea de etiquetas de evidencia** y de **semáforo**, una vez que se calculen con datos reales.
- `LiveWebResearcher` (respeta `robots.txt`): reutilizarlo en la investigación secundaria real.

---

## ANEXO F — LÍMITES Y CONFIANZA DE ESTA AUDITORÍA
| Afirmación | Nivel de confianza | Cómo se obtuvo |
|---|:-:|---|
| Resultados idénticos con ideas distintas (R-01) | **Alta** | Experimento reproducible (Anexo B) |
| Validador: reglas fijas, defaults, huecos con tu reporte | **Alta** | Lectura de líneas + prueba ejecutada (Anexo C) |
| `docker-compose` descarga la imagen de `666ghj/mirofish` | **Alta** | Lectura de `docker-compose.yml:3` |
| Texto de tus reportes ausente del repo | **Alta** | Búsqueda en todo el código |
| Anclas/fuentes/casos de *backtesting* fabricados | **Alta** (por lectura); **Media** en cuanto a la intención | Lectura de los módulos; no valida cada cifra contra su fuente |
| Veracidad de cada cifra del código (población, salario mínimo, etc.) | **No evaluada** | Requiere verificar fuente por fuente |
| Licencia AGPL y su efecto jurídico | **Alta** en el hecho; **requiere abogado** en la consecuencia | `LICENSE`, `pyproject.toml`, `README.md` |
| Ruta «con LLM» y simulación social OASIS | **No ejercitadas** | Sin claves; OASIS simulado |
| Frontend | **Media** | Lectura estática |

---

*Fin del documento. Esta auditoría se basa en el commit `30cc296`. Tras cada fase de reparación conviene repetir el experimento del Anexo B y la prueba del Anexo C como pruebas de regresión.*
