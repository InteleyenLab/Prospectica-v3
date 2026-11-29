# PROSPÉCTICA INC. — DOCUMENTO MAESTRO V3
## Estándar profesional de estudios de mercado sintéticos para ideas, empresas en desarrollo y startups (Colombia → LATAM)

> **Estado:** propuesta de diseño completa · **Fecha de redacción:** 26 de noviembre de 2026
> **Alcance:** producto, metodología, estructura del informe, motor de agentes humanos (Persona Engine), calibración, arquitectura técnica, marco legal y ético, operación, modelo comercial, hoja de ruta y anexos.
> **Aviso importante:** las secciones legales son una **guía de ingeniería de cumplimiento**, no asesoría jurídica. Toda norma citada debe ser **verificada con un abogado colombiano** (datos personales, consumidor, propiedad intelectual y tributario) antes del lanzamiento comercial. Las normas cambian; la sección 14 incluye un procedimiento de revisión periódica.

---

## 0. CÓMO USAR ESTE DOCUMENTO

| Si eres… | Lee primero… |
|---|---|
| Fundador / decisión de negocio | §1, §2, §3, §16, §17 |
| Diseñador de producto / UX | §3, §4, §5, §6 |
| Ingeniero backend / datos | §7, §8, §9, §10, §11, §12, §13, Anexos B, C, D |
| Abogado / compliance | §14, §15, Anexo F |
| Investigador de mercados / analista | §4, §5, §7, §8, §9, Anexos A, G |

**Convenciones:** `P0` = obligatorio antes de vender; `P1` = necesario para competir con firmas serias; `P2` = escala y diferenciación. Los valores numéricos marcados como *«valor inicial»* son **parámetros configurables a calibrar**, no verdades.

---

## 1. RESUMEN EJECUTIVO DE LA PROPUESTA

### 1.1 Qué es Prospéctica V3
Prospéctica V3 es un **laboratorio de pre-validación de ideas de negocio** que combina cuatro capas que hoy casi ninguna herramienta une:

1. **Investigación secundaria con evidencia citada** (fuentes oficiales y web con fecha, hash y captura).
2. **Población sintética calibrada y más humana** (agentes construidos por capas con microdatos reales, contexto regional, historia de vida e imperfecciones de respuesta).
3. **Motor econométrico y financiero determinístico y auditable** (precios, embudo, economía unitaria, simulación Monte Carlo).
4. **Puente a validación humana** (protocolo de validación real y recalibración con muestras pequeñas de personas reales).

### 1.2 Principio rector
> **Prospéctica no vende «la verdad del mercado»; vende un filtro rápido, transparente y calibrable que reduce el riesgo de invertir a ciegas, y un plan concreto para confirmarlo con personas reales.**

Esta frase es la promesa defendible de la empresa (equivalente a la «promesa defendible» de NEXO: claridad, método y acompañamiento, no resultados garantizados).

### 1.3 Los siete cambios que transforman el producto

| # | Cambio | Problema que corrige | Prioridad |
|---|---|---|---|
| 1 | Reemplazar la «Ficha ESOMAR/ISO 20252» y los intervalos de confianza por una **Ficha de Transparencia Sintética** y un **Semáforo de Confianza por hallazgo** | Afirmaciones metodológicas insostenibles sobre datos generados | P0 |
| 2 | **Validador de consistencia** automático (≥40 reglas) antes de publicar cualquier informe | Contradicciones internas (precio vs. ingresos, NPS vs. adopción, embudo al 100%) | P0 |
| 3 | **Paso de confirmación humana del StudyContext** («esto entendí de tu negocio») | Estudiar un modelo de negocio equivocado (p. ej., tarifa fija para un escrow que cobra comisión) | P0 |
| 4 | **Módulo de investigación secundaria** con TAM/SAM/SOM, competencia y regulación con fuentes | Informes sin mercado, sin competencia y sin cifras verificables | P0 |
| 5 | **Persona Engine V2** (7 capas + imperfecciones humanas + estilo regional probabilístico) | Verbatims clonados, estereotipos, homogeneidad, tasas idénticas por canal | P1 |
| 6 | **Calibración y backtesting** (anclas contra datos reales + casos históricos) | Ninguna evidencia de que la simulación se parezca a la realidad | P1 |
| 7 | **Entregables profesionales** (PDF ejecutivo, PPTX, XLSX, paquete de reproducibilidad) + **firma de analista humano** | Markdown no es un entregable que un cliente pague | P1 |

### 1.3.1 Mapa «crítica → corrección» (hallazgos del informe COFRE)

| Hallazgo observado en el informe COFRE | Causa probable | Corrección en V3 |
|---|---|---|
| Embudo con 100% en Descubrimiento, Consideración e Intención | Etapas no modeladas con caída real | §9.4: embudo con tasas por etapa generadas por agente y validadas (regla V-12) |
| Ingreso por transacción (~COP 36.000) ≠ precio óptimo (COP 25.000) | Mix de precios no declarado | §11: tabla de conciliación precio→ingreso (regla V-05) |
| CPA (34.000) > margen de contribución (17.812) sin advertencia | Sin LTV ni payback | §11: LTV, payback, razón LTV/CAC y semáforo financiero (V-07, V-08) |
| NPS agregado −64,9 vs. «NPS medio» por estrato ≈ 5 | Escalas distintas mezcladas | §9.3: una sola definición de NPS; las medias 0–10 se rotulan «promedio de recomendación» (V-03) |
| Verbatims con el mismo molde («Hablando claro…») | Generación en lote con un solo prompt | §8: un agente por llamada, semilla propia, topes de repetición (V-20) |
| Fricción idéntica de 50–60% en casi todos los canales | Reglas de etiquetado uniformes | §8.6 y V-21: variabilidad mínima exigida y prueba de uniformidad |
| Muestra con 51% en Bogotá, sin estratos 5–6 ni Montería | Cuotas mal diseñadas | §6.3: diseño muestral sintético explícito con cuotas declaradas y auditadas (V-01, V-02) |
| «Oferta principal: acceso a la propuesta de valor central» (texto genérico) | StudyContext no capturó el negocio | §5.2: confirmación humana + plantilla de modelo de negocio (P0.3) |
| DOFA sin listar F/O/D/A | Plantilla incompleta | §4.1 cap. 16: DOFA con evidencia enlazada a hallazgos |
| «Ficha ESOMAR/ISO 20252», IC Wilson, raking | Lenguaje de encuesta real aplicado a datos generados | §4.4: ficha de transparencia sintética; sin IC clásicos sobre muestras sintéticas |
| Marco territorial de una sola frase | Sin investigación secundaria | §7: módulo de investigación secundaria obligatorio |

---

## 2. POSICIONAMIENTO, PRODUCTO Y PROMESA DEFENDIBLE

### 2.1 Qué es y qué NO es

| Prospéctica ES | Prospéctica NO ES |
|---|---|
| Un estudio **sintético** de pre-validación basado en evidencia secundaria + agentes calibrados | Una encuesta a personas reales |
| Un generador de **hipótesis ordenadas, rangos y riesgos** | Un oráculo de demanda ni una garantía de ventas |
| Un puente hacia validación real con protocolo, tamaños de muestra y umbrales | Un sustituto de entrevistas, pilotos o paneles en decisiones de alto riesgo |
| Transparente sobre modelos, datos, límites y confianza | Una caja negra con «cobertura 100%» |
| Útil para **filtrar, priorizar y diseñar** el siguiente experimento | Apto para estudios electorales o de opinión política (excluidos, ver §14) |

### 2.2 Promesa comercial defendible
- **Sí decir:** «Reduce incertidumbre antes de construir», «convierte tu idea en hipótesis medibles», «identifica objeciones, rangos de precio y riesgos con trazabilidad», «te entrega un plan de validación real de 90 días».
- **No decir:** «Predice con precisión tu demanda», «estudio ESOMAR/ISO 20252», «representativo de Colombia», «reemplaza una encuesta», «resultados garantizados», «margen de error ±X%» (salvo en la validación humana real).

### 2.3 Niveles de servicio

| Nivel | Nombre | Qué incluye | Tiempo objetivo | Evidencia máxima |
|---|---|---|---|---|
| **N0** | **Radar** | Brief guiado, investigación secundaria resumida, hipótesis, riesgos y 10 preguntas críticas | Horas | C |
| **N1** | **Pre-validación sintética** | Informe completo (18 capítulos), población calibrada, precios, finanzas, plan de validación | 1–3 días | B |
| **N2** | **Sintético + validación humana ligera** | N1 + 100–300 respuestas reales (WhatsApp/panel) o 15–30 entrevistas; **recalibración** de resultados | 2–4 semanas | A− |
| **N3** | **Programa de validación completo** | N2 + piloto (landing/preventa/concierge), seguimiento a 90 días, informe comparativo sintético vs. real | 8–12 semanas | A |

> El **N2/N3 es el foso competitivo**: cada estudio real recalibra el motor y mejora a Prospéctica en ese sector, ciudad y tipo de producto.

### 2.4 Clientes objetivo y sus necesidades

| Cliente | Decisión típica | Módulos clave |
|---|---|---|
| **Idea sin empresa** (emprendedor) | ¿Vale la pena construirla? ¿Para quién? ¿A qué precio? | Radar, segmentación, precio, riesgos, plan 90 días |
| **Startup en desarrollo / SaaS con IA** | ¿Qué plan de precios? ¿Qué canal? ¿Qué objeciones? ¿Pivotar? | Competencia (incl. repos), pricing SaaS, embudo, unit economics |
| **Pyme existente** (nuevo producto/sucursal/ciudad) | ¿Dónde abrir? ¿Cuánto cobrar? ¿Quién compra? | Tamaño de mercado local, ciudades/estratos, canales, estacionalidad |
| **Corporativo / intraemprendimiento** | ¿Aprobar o descartar un proyecto? | Escenarios, sensibilidad, riesgo regulatorio, comparación con alternativas |
| **Inversionista / aceleradora** | ¿Es creíble el supuesto de mercado del fundador? | Auditoría de supuestos, TAM/SAM/SOM, semáforo de evidencia |

---

## 3. ESTÁNDAR MÍNIMO DE UN ESTUDIO DE MERCADO PROFESIONAL (PARA IDEAS Y STARTUPS)

Un estudio serio —sintético o no— debe responder **por escrito** estas preguntas. Prospéctica V3 las convierte en capítulos obligatorios.

| # | Componente obligatorio | Pregunta que responde | Evidencia exigida |
|---|---|---|---|
| 1 | **Brief y decisiones** | ¿Qué decisión se tomará con este estudio? ¿Qué hipótesis se prueban? | Brief firmado por el cliente |
| 2 | **Definición del problema y del cliente (JTBD)** | ¿Qué trabajo contrata el cliente? ¿Qué alternativas usa hoy? | Secundaria + cualitativo sintético |
| 3 | **Tamaño de mercado (TAM/SAM/SOM)** | ¿Cuánta gente/dinero hay y cuánto es alcanzable? | Top-down **y** bottom-up, con fuentes y fecha |
| 4 | **Competencia y sustitutos** | ¿Quién resuelve esto hoy y a qué precio? Incluye «no hacer nada» | Matriz con precios y fuentes |
| 5 | **Segmentación y personas** | ¿Quién compra, por qué, cuánto, por qué canal? | Persona Engine + anclas |
| 6 | **Validación de problema y concepto** | ¿Duele? ¿Pagarían? ¿Qué los frena? | Cualitativo + cuantitativo sintético calibrado |
| 7 | **Precio y modelo de monetización** | ¿Cuánto y cómo cobrar? | Van Westendorp, Gabor-Granger, conjoint ligero/MaxDiff, benchmarks |
| 8 | **Canales y adquisición** | ¿Cómo llegar y a qué costo? | Embudo + CAC por rango + benchmarks |
| 9 | **Economía unitaria y finanzas** | ¿Es rentable? ¿Cuándo? ¿Cuánto capital hace falta? | LTV, CAC, payback, Monte Carlo, caja |
| 10 | **Riesgos y marco legal/regulatorio** | ¿Qué puede matar el negocio o generar sanciones? | Normas citadas con fecha |
| 11 | **Sensibilidad y escenarios** | ¿Qué supuestos mueven más el resultado? | Tornado + escenarios con probabilidades |
| 12 | **Recomendación y plan de validación real** | ¿Avanzar, pivotar o detener? ¿Qué experimento sigue? | Umbrales de decisión y tamaños de muestra |
| 13 | **Transparencia metodológica** | ¿Cómo se hizo? ¿Qué no se puede concluir? | Ficha de transparencia sintética |
| 14 | **Anexos reproducibles** | ¿Puede un tercero auditar el trabajo? | Cuestionarios, personas, prompts, semillas, fuentes, datos |

### 3.1 Qué cambia según el tipo de cliente

| Módulo | Idea | Startup/SaaS | Pyme existente | Corporativo | Inversionista |
|---|:-:|:-:|:-:|:-:|:-:|
| Brief y JTBD | ● | ● | ● | ● | ● |
| TAM/SAM/SOM | ● | ● | ● (local) | ● | ● |
| Competencia + repos GitHub | ○ | ● | ○ | ● | ● |
| Pricing completo | ● | ● | ● | ● | ○ |
| Embudo y canales | ● | ● | ● | ● | ○ |
| Unit economics (LTV/CAC) | ○ | ● | ● | ● | ● |
| Monte Carlo y caja | ○ | ● | ● | ● | ● |
| Auditoría de supuestos | ○ | ○ | ○ | ○ | ● |
| Plan de validación real | ● | ● | ● | ● | ● |

● obligatorio · ○ opcional/resumido

---

## 4. EL INFORME V3 — ESTRUCTURA DE 18 CAPÍTULOS

Reemplaza los 12 capítulos actuales. Cada capítulo declara **objetivo, insumos, contenido mínimo, gráficos y criterio de calidad**. Todo hallazgo lleva una **etiqueta de evidencia** (§4.2) y un **semáforo de confianza** (§4.3).

### 4.1 Índice y contenido

| Cap. | Título | Contenido mínimo | Gráficos / tablas | Criterio de calidad |
|---|---|---|---|---|
| **0** | **Portada y control documental** | Cliente, proyecto, versión, fecha, ID de estudio, nivel de servicio (N0–N3), hash del paquete, analista responsable | — | Identificadores únicos y trazables |
| **1** | **Resumen ejecutivo y decisión** | Veredicto (AVANZAR / AVANZAR CON CONDICIONES / PIVOTAR / DETENER / NO CONCLUYENTE), 5 hallazgos clave, 3 riesgos críticos, 3 próximos pasos, **grado de confianza global** | Semáforo, tablero de 1 página | Cabe en 1 página; el veredicto incluye condiciones y qué lo cambiaría |
| **2** | **Brief, objetivos, decisiones e hipótesis** | Brief confirmado por el cliente; decisión a tomar; hipótesis numeradas (H1…Hn) con criterio de aceptación/rechazo | Tabla de hipótesis | Cada hipótesis es falsable y se retoma en cap. 17 |
| **3** | **Transparencia metodológica sintética** | **Ficha de Transparencia Sintética** (§4.4): modelos, versiones, prompts, semillas, datos de anclaje, calibración, límites | Ficha técnica | Sin lenguaje de encuesta probabilística; declara qué no se puede inferir |
| **4** | **Contexto de mercado y entorno** | Macro, sector, tendencias, adopción digital, bancarización/conectividad si aplica; fuentes oficiales con fecha | Series de tiempo, mapas | Cada cifra con fuente, fecha y enlace/hash |
| **5** | **Tamaño de mercado (TAM/SAM/SOM)** | Método **top-down y bottom-up**, triangulación, supuestos explícitos, rangos (mín–prob–máx) | Embudo de mercado, tabla de supuestos | Ambos métodos convergen dentro de un rango o se explica la brecha |
| **6** | **Competencia, sustitutos y benchmarks** | Competidores directos/indirectos, sustitutos, «no hacer nada»; precios; propuesta de valor; reseñas; (si aplica) repos de GitHub | Matriz competitiva, mapa de posicionamiento | Mínimo 8 alternativas relevantes o justificación de por qué hay menos |
| **7** | **Cliente, JTBD y segmentación** | Trabajo a realizar, dolores, ganancias, alternativas actuales; 4–8 segmentos con tamaño relativo; personas arquetipo | Mapa de segmentos, fichas de persona | Segmentos mutuamente excluyentes y con tamaño estimado |
| **8** | **Diseño de la población sintética y calibración** | Cuotas por ciudad/región/NSE/edad/sexo, anclas de calibración, error de calibración, métricas de diversidad | Tabla de cuotas, tabla de anclas (real vs. sintético) | **Gate de calibración superado** (§9.2) o informe degradado a nivel C |
| **9** | **Hallazgos cualitativos** | Entrevistas y grupos sintéticos: temas, objeciones, lenguaje del cliente, matriz de contradicciones, citas con trazabilidad | Libro de códigos, mapa de temas | Citas variadas (límites de repetición §8.6); se reportan también disensos |
| **10** | **Prueba de problema y de concepto** | Intensidad del problema, intención de uso/compra **calibrada**, drivers y barreras, *top-box* con descuento por sesgo de intención | Barras, matriz importancia–desempeño | La intención declarada nunca se presenta como demanda real |
| **11** | **Precio y monetización** | Modelos evaluados (fijo, suscripción, comisión %, freemium, uso, éxito); Van Westendorp + NMS; Gabor-Granger; MaxDiff/conjoint ligero; benchmarks; recomendación con rango | Curvas, tabla de modelos | El modelo de cobro evaluado coincide con el modelo del negocio (P0.3) |
| **12** | **Canales, embudo y adquisición** | Embudo por etapa con caída realista, CAC por canal (rango), fricciones por canal, mensajes que funcionan, riesgos de confianza (estafa, NIT, etc.) | Embudo, matriz canal–segmento | Tasas por etapa no idénticas ni 100%; CAC con rango y fuente/supuesto |
| **13** | **Economía unitaria y finanzas** | LTV, CAC, margen de contribución, payback, punto de equilibrio, 24 meses mes a mes, **Monte Carlo** (≥5.000 corridas), necesidades de caja | Fan chart de caja, tornado | Conciliación precio→ingreso→margen; semáforo financiero |
| **14** | **Riesgos, marco legal y regulatorio** | Matriz de riesgos (prob × impacto), normas aplicables al **negocio del cliente** con fecha y fuente, requisitos de cumplimiento, banderas rojas que requieren abogado | Matriz de calor | Cada norma con fecha de verificación; sin asesoría legal definitiva |
| **15** | **Sensibilidad y escenarios** | Escenarios conservador/base/optimista con probabilidades justificadas; tornado de supuestos; puntos de quiebre («si X cae a Y, el negocio deja de ser viable») | Tornado, tabla de quiebres | Se muestran los 5 supuestos que más mueven el resultado |
| **16** | **Estrategia: posicionamiento, propuesta de valor y DOFA** | Posicionamiento, mensajes validados, propuesta de valor, DOFA **con evidencia enlazada** a capítulos | DOFA con referencias | Cada ítem DOFA referencia un hallazgo |
| **17** | **Recomendación y plan de validación real (90 días)** | Veredicto razonado; experimentos (entrevistas, landing, preventa, piloto), **tamaños de muestra**, **umbrales de decisión** (avanzar/ajustar/detener), presupuesto estimado, calendario | Calendario, tabla de umbrales | Umbrales numéricos definidos *antes* de ejecutar |
| **18** | **Autocrítica, limitaciones y anexos** | Qué podría estar equivocado; sesgos probables; hallazgos de menor confianza; anexos A–K del estudio | — | Autocrítica específica (≥5 puntos concretos), no genérica |

### 4.2 Etiquetas de evidencia (obligatorias en cada cifra y afirmación)

| Etiqueta | Significado | Ejemplo |
|---|---|---|
| `[VERIFICADO]` | Dato de fuente externa con cita, fecha y captura/hash | `[VERIFICADO · DANE · 2025 · hash a3f…]` |
| `[CALCULADO]` | Resultado determinístico a partir de datos verificados o del cliente | `[CALCULADO · bottom-up v2]` |
| `[CLIENTE]` | Dato aportado por el cliente, sin verificar | `[CLIENTE · brief §3]` |
| `[SUPUESTO]` | Supuesto del modelo con justificación y rango | `[SUPUESTO · conversión 1,5–4%]` |
| `[SINTÉTICO·CALIBRADO]` | Resultado de agentes con gate de calibración superado | — |
| `[SINTÉTICO·DIRECCIONAL]` | Resultado de agentes sin calibración suficiente; solo orientativo | — |
| `[REAL]` | Dato de personas reales (N2/N3) | `[REAL · n=187 · WhatsApp]` |

### 4.3 Semáforo de confianza por hallazgo

| Grado | Criterio | Uso permitido |
|---|---|---|
| **A — Alta** | Respaldado por datos verificados **y** validado con datos reales o por backtesting | Base de decisión, con cautela normal |
| **B — Media** | Sintético calibrado + evidencia secundaria concordante | Priorizar, diseñar el piloto |
| **C — Baja** | Sintético sin calibración suficiente o evidencia secundaria débil | Solo generar hipótesis |
| **D — Especulativa** | Supuesto sin evidencia | No usar para decidir; marcar para validación |

El **grado global del informe** es el **mínimo ponderado** de los hallazgos que sustentan el veredicto (no el promedio).

### 4.4 Ficha de Transparencia Sintética (reemplaza «Ficha ESOMAR/ISO 20252»)

```
FICHA DE TRANSPARENCIA SINTÉTICA — [ID de estudio]
1. Naturaleza del estudio: Simulación con agentes sintéticos. NO es una encuesta a personas reales
   ni un muestreo probabilístico. No permite inferencia estadística sobre la población.
2. Quién lo realizó / para quién: Prospéctica Inc. / [cliente]. Financiado por: [cliente].
3. Fecha de ejecución y versión del motor: [fecha] / Prospéctica-V3.x (commit [hash]).
4. Modelos de lenguaje: [proveedor, modelo, versión, temperatura, fecha], rol de cada uno.
5. Datos de anclaje: [fuentes oficiales con fecha] usadas para construir y calibrar agentes.
6. Población sintética: N=[..]; cuotas declaradas por ciudad/región/NSE/edad/sexo; método de
   generación; semilla global [..].
7. Calibración: [k] anclas; error medio absoluto [..]; resultado del gate: [APROBADO/PARCIAL/NO APROBADO].
8. Diversidad y control de calidad: métricas de diversidad lingüística y de estereotipos; resultado.
9. Investigación secundaria: [n] fuentes; lista con fecha de consulta y hash en Anexo H.
10. Validadores de consistencia: [n] reglas ejecutadas; [n] advertencias; [n] bloqueos resueltos.
11. Revisión humana: analista [nombre/ID], fecha de firma.
12. Limitaciones conocidas: [lista específica del estudio].
13. Uso de datos personales: [ninguno / tipo, base legal, proveedor encargado, país].
14. Qué NO debe concluirse de este estudio: [lista].
15. Referencia de buenas prácticas: Código ICC/ESOMAR; guía «20 preguntas para compradores de
    servicios basados en IA» (ESOMAR); estándares emergentes de datos sintéticos.
```

### 4.5 Formatos de entrega

| Entregable | Formato | Contenido | Para quién |
|---|---|---|---|
| Informe completo | **PDF** (maquetado) | 18 capítulos | Dirección, socios |
| Resumen ejecutivo | **PDF 1–2 páginas** + **PPTX 10–15 láminas** | Cap. 1, 5, 11, 13, 17 | Junta, inversionistas |
| Libro de datos | **XLSX** | Cuotas, anclas, precios, embudo, finanzas, escenarios, fuentes | Analistas |
| Paquete de reproducibilidad | **ZIP** | `analytics_bundle.json`, personas (anonimizadas), cuestionarios, prompts, semillas, versiones, hashes | Auditoría, clientes técnicos |
| Plan de validación | **PDF/XLSX** | Cap. 17 con calendario y umbrales | Equipo del cliente |
| Interfaz interactiva | Web (Paso 5) | Entrevistas con agentes, preguntas al analista | Cliente |

> El **Markdown** pasa a ser formato interno; el cliente recibe PDF/PPTX/XLSX.

---

## 5. FLUJO DE PRODUCTO V3 (DE 5 A 9 PASOS)

| Paso | Nombre | Qué ocurre | Control de calidad |
|---|---|---|---|
| **0** | **Intake y brief** | Formulario guiado (Anexo A): problema, cliente, modelo de negocio, precio actual, canales, competidores conocidos, decisión a tomar, restricciones | Campos obligatorios; consentimiento y aviso de privacidad |
| **1** | **Comprensión y confirmación (StudyContext)** | La app extrae el modelo de negocio y muestra «esto entendí»; el cliente corrige o confirma | **Bloqueo:** no se simula sin confirmación (P0.3) |
| **2** | **Investigación secundaria** | Agente investigador consulta fuentes oficiales y web (§10); genera TAM/SAM/SOM preliminar, competencia, regulación | Evidence Ledger con fecha y hash |
| **3** | **Hipótesis y diseño del estudio** | Se fijan hipótesis, segmentos, cuotas, canales y preguntas | Revisión del analista (N1: automática + checklist; N2/N3: humana) |
| **4** | **Construcción y calibración de la población** | Persona Engine V2 genera agentes; se ejecutan anclas | **Gate de calibración** (§9.2) |
| **5** | **Simulación multicanal y encuesta** | Cualitativo → cuantitativo → social, con imperfecciones humanas | Controles anti-uniformidad y diversidad |
| **6** | **Análisis determinístico** | Precios, embudo, economía unitaria, Monte Carlo | Hash del bundle |
| **7** | **Validación y consistencia** | Ejecución de reglas V-01…V-45; bloqueos y advertencias | Sin bloqueos abiertos para publicar |
| **8** | **Informe, firma y entrega** | Generación de PDF/PPTX/XLSX; revisión y firma del analista; entrega | Firma humana obligatoria (N1+) |
| **9** | **Interacción y validación real** | Chat con agentes/analista; plan de validación; recalibración con datos reales | Registro para el *backtesting* continuo |

### 5.1 Reglas de bloqueo (la app no avanza si…)
- El cliente no confirmó el StudyContext.
- No hay al menos **N fuentes secundarias** verificadas (valor inicial: 12 para N1).
- El **gate de calibración** no fue ejecutado (si falla, el informe se rotula nivel C automáticamente).
- Existe un **bloqueo del validador** sin resolver.
- El tema cae en una **categoría excluida** (§14.7).

### 5.2 Plantilla de modelo de negocio (se llena en el paso 1 y se confirma)

| Campo | Pregunta |
|---|---|
| Tipo de cliente | B2C / B2B / B2B2C / marketplace / plataforma |
| Qué se vende | Producto, servicio, suscripción, comisión, acceso |
| **Mecanismo de ingreso** | Tarifa fija / suscripción / **comisión % por transacción** / freemium / uso / éxito / mixto |
| Quién paga y quién usa | ¿Son la misma persona? |
| Unidad económica | Pedido, transacción, suscripción, consulta, usuario activo |
| Costos variables | Por unidad (pasarela, logística, soporte, API, etc.) |
| Costos fijos | OPEX mensual y plan de equipo |
| Alternativa actual | Qué hace hoy el cliente (incluye «nada») |
| Barreras legales | Licencias, permisos, regulación sectorial |

> **Ejemplo COFRE (escrow de pagos):** el mecanismo de ingreso es **comisión porcentual** sobre el valor custodiado, con posibles mínimos y tarifas por servicio. Probar escalones fijos de COP 5.000–80.000 como «precio de acceso» es un error de diseño que el paso 1 debe detectar.

### 5.3 Nuevo flujo de interacción profunda (Paso 9)
- Entrevistar a cualquier agente con memoria persistente y trazabilidad de sesión.
- «Modo abogado del diablo»: un agente crítico intenta refutar el veredicto con evidencia del propio estudio.
- «Modo cliente escéptico»: simula la objeción más fuerte y entrega la mejor respuesta basada en evidencia.
- Exportar transcripciones con etiqueta `[SINTÉTICO]`.

---

## 6. DISEÑO DEL ESTUDIO SINTÉTICO Y DE LA POBLACIÓN

### 6.1 Principios de diseño
1. **La muestra se diseña, no se «corrige».** Como la población sintética la genera el sistema, se construye directamente con **cuotas explícitas** alineadas a la distribución real. El *raking* y los intervalos de Wilson sobre estos datos **dejan de presentarse** como inferencia estadística.
2. **Más agentes no significan más precisión.** Un N de 300 o de 3.000 agentes generados por el mismo modelo no aporta potencia estadística equivalente a una muestra real. En su lugar se reporta **estabilidad entre réplicas** (§6.5).
3. **El polo escéptico no es una cuota fija arbitraria.** Se **deriva** de los datos reales de confianza (interpersonal e institucional, experiencia con estafas) por región y NSE, con un **piso mínimo** (valor inicial: 30%) para evitar complacencia.
4. **Independencia de agentes.** Cada agente responde en una llamada propia con semilla propia (§8.6).
5. **Población objetivo vía filtro de incidencia.** Para estudios como NEXO («víctimas de accidentes por terceros asegurados»), se genera una población general y se aplica un **filtro de incidencia realista** (qué fracción vivió el evento), en vez de crear solo personas que ya lo vivieron.
6. **Cobertura territorial explícita.** Ninguna ciudad objetivo del cliente puede quedar con menos del mínimo de celda (valor inicial: 20 agentes cuantitativos por ciudad priorizada).

### 6.2 Fuentes de anclaje (Colombia)

| Variable / dimensión | Fuente sugerida | Uso en el motor |
|---|---|---|
| Distribución demográfica y territorial | DANE: proyecciones de población, DIVIPOLA, Censo | Cuotas de ciudad, edad, sexo |
| Ingreso, ocupación, informalidad, hogar | DANE: GEIH (microdatos) | Esqueleto socioeconómico del agente |
| Calidad de vida, gasto, vivienda, estrato | DANE: ECV, Encuesta de Presupuesto de Hogares | Estrato, gasto, tenencia de bienes |
| Acceso y uso de TIC, WhatsApp, internet | MinTIC / DANE (ECV, EC-TIC) | Canales, madurez digital |
| Bancarización, billeteras, pagos digitales | Superfinanciera, Banca de las Oportunidades (reportes de inclusión financiera), Findex | Medios de pago, confianza financiera |
| Confianza social e institucional, valores | LAPOP / Barómetro de las Américas, Latinobarómetro | Psicografía: confianza, escepticismo |
| Seguridad, estafas, victimización | DANE (Encuesta de Convivencia y Seguridad Ciudadana), Policía Nacional, SIC (quejas) | Experiencias de fraude |
| Consumo y marcas | Estudios TGI, Euromonitor, Fenalco, Raddar, CCCE | Hábitos de compra |
| Movilidad y seguros (si aplica) | Fasecolda, RUNT, ANSV, Mintransporte | Parque automotor, siniestralidad |
| Empresas y comercio | Confecámaras (RUES), cámaras de comercio, DIAN | Tamaño de empresas y comercios |

> Cada fuente entra al **Evidence Ledger** con fecha, enlace y hash. Si una fuente no está disponible o está desactualizada, el motor lo declara y degrada el nivel de confianza del dominio afectado.

### 6.3 Diseño muestral sintético por defecto

| Componente | N0 | N1 | N2/N3 (sintético) |
|---|---|---|---|
| Agentes cuantitativos (encuesta) | — | 300–600 | 600–1.200 |
| Agentes en profundidad (entrevista) | 8–12 | 24–40 | 40–60 |
| Grupos focales sintéticos | 1–2 | 6–10 | 10–16 |
| Réplicas con semillas distintas | 1 | 3–5 | 5–10 |
| Ciudades | Hasta 3 | Hasta 8 | Hasta 15 |

**Asignación por ciudad:** proporcional a la población objetivo con **mínimo de celda** y *sobremuestreo* de ciudades pequeñas (se documenta el factor). **NSE:** se modelan simultáneamente **estrato** (clasificación de la vivienda) e **ingreso del hogar**, porque el estrato es un proxy imperfecto de capacidad de pago; el informe presenta resultados por ambos.

**Ejemplo de cuotas declaradas (ilustrativo, a ajustar por estudio):**

| Dimensión | Reglas |
|---|---|
| Ciudades | Bogotá, Medellín, Cali, Barranquilla, Cartagena, Montería, Bucaramanga, Cúcuta, Pereira, Santa Marta, Ibagué, Manizales (+ otras según cliente) |
| Peso de Bogotá | Proporcional a su población objetivo, **sin superar** un tope definido (valor inicial: 35%) salvo que el cliente lo exija |
| NSE | Estratos 1–6 según el objetivo; si el cliente excluye (p. ej., «3 en adelante») se documenta |
| Edad | 18–70 con distribución real; cuotas mínimas por tramo |
| Sexo | Distribución real del objetivo |
| Canal digital | Distribución real de uso de WhatsApp/redes/pagos |

### 6.4 NSE y «Country Packs» por país
Cada país tiene su propia definición socioeconómica. El **Country Pack** debe incluir:

| Elemento | Colombia | México | Perú | Chile / Argentina / otros |
|---|---|---|---|---|
| Clasificación socioeconómica | Estrato (vivienda) + ingreso del hogar | NSE AMAI | APEIM | Definir por pack |
| Fuente demográfica oficial | DANE | INEGI | INEI | INE / INDEC |
| Divisiones territoriales | DIVIPOLA | Claves INEGI | UBIGEO | Códigos oficiales |
| Pagos y bancarización | Nequi, Daviplata, PSE, Efecty | SPEI, OXXO, Mercado Pago | Yape, Plin | Por pack |
| Marco de datos personales | Ley 1581 | LFPDPPP (verificar vigente) | Ley 29733 | Por pack |
| Marco del consumidor | Ley 1480 | LFPC | Código del Consumidor | Por pack |
| Calendario y estacionalidad | Primas, festivos, temporadas | Aguinaldo, Buen Fin | Gratificaciones | Por pack |

> **Regla:** un Country Pack no se publica sin (i) datos de anclaje del país, (ii) banco de anclas de calibración, (iii) revisión de un experto local y (iv) revisión legal local.

### 6.5 Estabilidad entre réplicas (sustituye a los intervalos de confianza clásicos)
- Se ejecutan K réplicas con semillas y *mezclas de modelos* distintas.
- Se reporta, para cada métrica clave, **mediana, rango entre réplicas y coeficiente de variación**.
- **Regla V-30:** si una métrica clave varía más de un umbral entre réplicas (valor inicial: CV > 25%), el hallazgo baja un grado de confianza y se anota «inestable».

---

## 7. MÓDULO DE INVESTIGACIÓN SECUNDARIA

### 7.1 Objetivo
Entregar al estudio **hechos verificables** antes de simular: mercado, competencia, regulación, precios y benchmarks. Sin este módulo el estudio se degrada a nivel C.

### 7.2 Fuentes por categoría (Colombia)

| Categoría | Fuentes | Qué se extrae |
|---|---|---|
| Demografía y economía | DANE, Banco de la República, DNP, Minhacienda | Población, ingresos, inflación, PIB sectorial |
| Digital y TIC | MinTIC, CRC, DANE EC-TIC | Penetración de internet/móvil, uso de plataformas |
| Financiero y pagos | Superfinanciera, Banca de las Oportunidades, Asobancaria, Colombia Fintech | Bancarización, volumen de pagos digitales, regulación |
| Comercio y empresas | Confecámaras (RUES), cámaras de comercio, DIAN, Fenalco | Número y tamaño de empresas, formalización |
| Consumidor | SIC (quejas y sanciones), Defensoría del Consumidor Financiero | Fricciones, quejas típicas del sector |
| Sectoriales | Fasecolda, RUNT, ANSV, INVIMA, MinSalud, Superservicios, etc. | Según el negocio |
| Ecosistema startup | Reportes de capital de riesgo y aceleradoras, Crunchbase/Dealroom (si hay acceso), Wellfound | Rondas, competidores, valoraciones |
| Web y reseñas | Tiendas de apps, Google Maps, Trustpilot, foros, redes públicas | Competencia, quejas, lenguaje del cliente |
| Código abierto | GitHub (ver §10) | Competidores técnicos, madurez, actividad |

### 7.3 Método de tamaño de mercado (TAM/SAM/SOM)

**Top-down:**
`TAM = población objetivo total × frecuencia anual de uso × valor por uso`
`SAM = TAM × % alcanzable por canal, ciudad, NSE y regulación`
`SOM = SAM × cuota alcanzable en 24 meses (limitada por capacidad operativa y CAC)`

**Bottom-up:**
`Ingreso anual alcanzable = Σ canales [ (alcance × tasa de conversión por etapa) × valor anual por cliente ]`

**Triangulación obligatoria:** ambos métodos se presentan con rangos (mín–prob–máx). Si difieren más de 3×, el informe **explica por qué** y marca el hallazgo como grado C hasta aclararlo.

### 7.4 Matriz de competencia (campos obligatorios)

| Campo | Descripción |
|---|---|
| Tipo | Directo / indirecto / sustituto / «no hacer nada» / informal |
| Propuesta de valor | En palabras del competidor y en palabras del cliente |
| Modelo de ingreso y precio | Con fuente y fecha |
| Segmento y geografía | A quién atiende |
| Fortalezas / debilidades | Con evidencia (reseñas, quejas, repos) |
| Tracción visible | Reseñas, estrellas de repo, empleos publicados, tráfico estimado |
| Barreras de cambio | Costos de migrar |
| Riesgo regulatorio | Licencias o sanciones conocidas |

### 7.5 Benchmarks de precio, conversión y CAC
- Se buscan en fuentes públicas (reportes sectoriales, documentación de plataformas publicitarias, estudios de mercado publicados).
- Si no hay dato confiable para Colombia, se marca `[SUPUESTO]`, se usa un **rango amplio** y se anota **cómo validarlo** (p. ej., una campaña de prueba con presupuesto mínimo).
- **Nunca** se presenta un benchmark extranjero como si fuera colombiano.

### 7.6 Reglas del módulo
- **Cite-or-drop:** toda afirmación factual del informe referencia un registro del Evidence Ledger o se elimina/etiqueta como supuesto.
- **Antigüedad máxima:** valores iniciales de 12 meses para datos macroeconómicos y de precios, 24 meses para estructurales.
- **Contradicciones:** si dos fuentes difieren, se muestran ambas con su método; no se promedian en silencio.
- **Política de «sin dato»:** el informe dice «no se encontró dato confiable» y propone cómo obtenerlo.

### 7.7 Evidence Ledger (esquema)

| Campo | Tipo | Descripción |
|---|---|---|
| `evidence_id` | string | Identificador único |
| `claim` | text | Afirmación o dato extraído |
| `value` / `unit` / `period` | — | Valor, unidad y periodo al que se refiere |
| `source_name` / `source_url` | — | Fuente y enlace |
| `retrieved_at` | datetime | Fecha y hora de consulta |
| `content_hash` | sha256 | Hash de la captura |
| `snapshot_path` | path | Copia de la página/archivo |
| `source_type` | enum | oficial / gremial / académica / prensa / comercial / comunitaria |
| `reliability` | 1–5 | Calificación del analista o regla |
| `used_in` | list | Capítulos y cifras que dependen de esta evidencia |

---

## 8. PERSONA ENGINE V2 — AGENTES MÁS HUMANOS

### 8.1 Qué significa «humano» aquí (definición operativa)
Un agente es más humano cuando es: **(1) heterogéneo** (no hay dos iguales por casualidad), **(2) contextual** (decide según su presupuesto, hogar, ciudad y momento), **(3) imperfecto** (se equivoca, se cansa, se contradice, no entiende todo), **(4) consistente en el tiempo** (tiene historia y memoria), **(5) anclado a datos reales** (sus rasgos reproducen distribuciones conocidas), y **(6) verificable** (se puede auditar por qué respondió así).

### 8.2 Arquitectura de siete capas

| Capa | Contenido | Cómo se construye | Control |
|---|---|---|---|
| **1. Esqueleto demográfico** | Edad, sexo, ciudad/barrio, estrato, ingreso del hogar, ocupación, informalidad, educación, composición del hogar, vivienda | **Muestreo conjunto** desde microdatos (GEIH/ECV) para preservar correlaciones (p. ej., ingreso–ocupación–educación) | Comparar marginales y correlaciones con DANE |
| **2. Vida digital y financiera** | Dispositivo, plan de datos, uso de WhatsApp/redes, bancarización, billeteras, medios de pago, deudas, experiencia con estafas | Desde TIC/inclusión financiera, condicionado a capa 1 | Anclas de uso de pagos digitales |
| **3. Psicografía** | Rasgos de personalidad, confianza interpersonal e institucional, aversión al riesgo, orientación al precio, apertura a lo nuevo, alfabetización financiera, locus de control | Distribuciones de LAPOP/Latinobarómetro y literatura; **correlacionadas** con capas 1–2, no independientes | Anclas de confianza por región/NSE |
| **4. Cultura y estilo comunicativo** | Registro (formal/informal), tratamiento (usted/tú/vos), muletillas, regionalismos con tope, longitud, ortografía de WhatsApp, uso de emojis, notas de voz | Muestreo probabilístico por región y perfil (§8.5) | Métricas de diversidad y tope de jerga (§8.6) |
| **5. Historia y memoria** | Eventos de vida relevantes (accidente, estafa, deuda, emprendimiento), experiencias previas con el sector, relaciones de confianza | Generador de eventos con probabilidades realistas y **efectos causales** en actitudes | Pruebas de consistencia de memoria |
| **6. Ejecución cognitiva** | Prompt propio, semilla propia, modelo asignado, contexto de respuesta (hora, dispositivo, estado de ánimo, nivel de atención) | Un agente por llamada; mezcla de ≥2 familias de modelos | Registro de modelo, semilla y prompt por respuesta |
| **7. Control de calidad** | Anclas, diversidad, estereotipos, consistencia, revisión humana | Pruebas automáticas + revisión por muestra | Gate de calibración (§9.2) |

### 8.3 Ejemplo de ficha de persona (resumen; esquema completo en Anexo B)

```yaml
agent_id: CO-CTG-0187
seed: 4411872
demografia:
  edad: 41
  sexo: mujer
  ciudad: Cartagena
  estrato: 3
  ingreso_hogar_rango_smmlv: "2-3"
  ocupacion: "administradora de negocio familiar (informal)"
  educacion: "técnica"
  hogar: "pareja + 2 hijos, vive en arriendo"
vida_digital_financiera:
  dispositivo: "Android gama media, plan prepago"
  uso_whatsapp: "diario, grupos familiares y de clientes"
  medios_pago: ["Nequi", "efectivo", "transferencia bancaria ocasional"]
  bancarizacion: "cuenta de ahorros básica"
  experiencia_estafa: "un intento de fraude por llamada (no perdió dinero)"
psicografia:
  confianza_interpersonal: baja-media
  confianza_instituciones: baja
  aversion_al_riesgo: alta
  sensibilidad_precio: alta
  alfabetizacion_financiera: media-baja
  apertura_a_nuevo: media
estilo_comunicativo:
  registro: "informal, cordial con desconocidos"
  tratamiento: "usted con desconocidos, tú con cercanos"
  regionalismos: "ocasionales (máx. 1 por mensaje)"
  longitud_media_mensaje: "corta"
  notas_de_voz: "frecuentes, con pausas y repeticiones"
  errores_ortograficos: "bajos-medios en WhatsApp"
historia:
  eventos:
    - "2023: choque menor de su moto; el tercero tenía seguro, el trámite tardó meses"
    - "2024: conocida perdió dinero en una estafa por transferencia"
  efectos: "desconfía de pagos anticipados; valora que haya NIT y contrato"
contexto_de_respuesta:
  momento: "tarde, atendiendo el negocio"
  atencion: media
  animo: neutro
  tiempo_disponible: "corto"
sesgos_activos: [aquiescencia_baja, deseabilidad_social_media, sesgo_hipotetico_medio]
```

### 8.4 Realismo conductual: catálogo de imperfecciones humanas

| Fenómeno | Qué es | Cómo se modela | Valor inicial / rango (calibrar) |
|---|---|---|---|
| **Aquiescencia** | Tendencia a decir «sí» | Parámetro por agente; menor en polo escéptico | 0–0,4 |
| **Deseabilidad social** | Responder lo «correcto» | Mayor en entrevistas cara a cara y grupos que en encuestas anónimas | 0–0,5 |
| **Sesgo hipotético** | Decir que pagaría y no hacerlo | Factor de descuento intención→acción, **recalibrado con datos reales** | No fijar; calibrar por categoría |
| **Satisficing / fatiga** | Respuestas apuradas en cuestionarios largos | Atención decae con el número de preguntas; aparece *straight-lining* | Umbral desde pregunta ~20 |
| **Estilo de respuesta extremo/central** | Usar extremos o el centro de la escala | Rasgo individual y cultural | Distribución por persona |
| **Aversión a la pérdida** | Peso mayor a lo que se pierde | Afecta disposición a pagar y a adoptar | Por psicografía |
| **Sesgo del presente** | Preferir beneficio inmediato | Afecta suscripciones/ahorro | Por psicografía |
| **Heurísticas de confianza** | Juzgar por señales (NIT, reseñas, referidos, estética) | Reglas ponderadas por experiencia previa de estafa | Por historia (capa 5) |
| **Memoria falible** | Olvidar detalles o reconstruirlos | Pérdida probabilística de detalles con el tiempo | Por tipo de dato |
| **Desconocimiento** | No entender términos técnicos (escrow, póliza, RC) | Alfabetización por tema; pregunta de aclaración o respuesta errónea plausible | Por alfabetización |
| **Contradicción intraindividuo** | Decir A y luego B | Pequeña probabilidad de inconsistencia en preguntas relacionadas | 3–8% (calibrar) |
| **No respuesta y abandono** | No contestar o dejar a medias | Probabilidad por canal, carga, hora y confianza | Por canal |
| **Ruido contextual** | Distracción, ánimo, prisa | Estado de contexto muestreado por interacción | Por contexto |
| **Influencia social** | Cambiar opinión por otros | Peso limitado y dependiente del vínculo (§8.8) | Con tope de conformidad |

> **Prohibido:** que todos los agentes respondan «razonablemente». La razonabilidad homogénea es la señal más clara de datos sintéticos de baja calidad.

### 8.5 Motor de estilo y lenguaje regional (probabilístico, no caricatura)

**Principio:** el estilo es una **distribución** con variación entre personas de la misma región, no un disfraz por región.

**Variables de estilo por agente (fijas en su idiolecto, con variación según contexto):** registro, tratamiento, longitud, ritmo, puntuación, emojis, abreviaturas, errores de teclado, muletillas, nivel de regionalismos, disfluencias en nota de voz transcrita, formalidad según interlocutor (desconocido vs. cercano).

**Hipótesis regionales iniciales (a calibrar con corpus reales y revisión de expertos locales; NO son verdades):**

| Región (arquetipos del Country Pack) | Dimensiones a calibrar | Riesgo de caricatura a evitar |
|---|---|---|
| Andina centro (Bogotá, Boyacá, Cundinamarca) | Formalidad, tratamiento, directo vs. indirecto, ritmo en WhatsApp | Reducirlo a «frío» o «formal» |
| Paisa / Eje Cafetero | Uso de «vos»/«usted», cortesía, regionalismos moderados | Usar «parce» en cada mensaje |
| Caribe | Expresividad, informalidad, oralidad en notas de voz | Imitar acento de forma exagerada; asumir informalidad en todos |
| Pacífica | Variedad interna (Cali/Valle vs. costa), registros diversos | Tratar la región como un bloque |
| Santanderes | Estilo directo, uso de «usted» | Estereotipar el carácter |
| Andina sur / Orinoquía / Amazonía | Variedad rural–urbana, baja disponibilidad de datos | Extrapolar desde otras regiones sin avisar; se declara baja confianza |

**Calibración:** corpus reales (reseñas públicas, comentarios, transcripciones de entrevistas con consentimiento, mensajes aportados voluntariamente) para estimar frecuencias de rasgos. **Tope inicial:** como máximo 1–2 marcadores regionales por mensaje y en no más del 30% de los mensajes de una persona (valores a calibrar).

### 8.6 Diversidad y anti-repetición (controles automáticos)

| Control | Regla | Valor inicial |
|---|---|---|
| Una llamada por agente | Prohibido generar muchos agentes en un solo prompt | Obligatorio |
| Semilla propia | Cada agente tiene su semilla registrada | Obligatorio |
| Mezcla de modelos | ≥2 familias de modelos distribuidas entre agentes | Obligatorio en N1+ |
| Aperturas repetidas | Ninguna apertura de 3 palabras en más del X% de mensajes | X = 3% |
| Diversidad de n-gramas | *Distinct-2* y *self-similarity* dentro de umbrales | Calibrar con corpus real |
| Diversidad semántica | Similitud coseno media entre respuestas al mismo estímulo bajo un umbral | Calibrar |
| Tope de jerga regional | Ver §8.5 | 30% / 1–2 marcadores |
| Variación de longitud | Distribución de longitudes comparable a datos reales | Calibrar |
| Fricción por canal | La tasa de fricción por canal no puede ser idéntica en más de 2 canales ni quedar en valores «redondos» repetidos | Regla V-21 |
| Revisión humana | Muestra de respuestas leída por un analista | ≥30 respuestas por estudio |

### 8.7 Memoria, historia y evolución
- **Grafo de eventos de vida** por agente con causalidad (una estafa vivida aumenta desconfianza y exige señales de verificación).
- **Memoria persistente** entre canales y rondas del mismo estudio; **olvido** y reconstrucción probabilística.
- **Pruebas de consistencia:** el agente no puede contradecir hechos de su ficha (ingreso, ciudad, historia) salvo con la probabilidad de inconsistencia declarada.
- **Evolución:** las opiniones cambian por exposición a información e influencia social, con *anclaje a rasgos* para evitar derivas.

### 8.8 Simulación social realista
- **Redes:** hogar, familia ampliada (grupo de WhatsApp), vecinos/barrio, trabajo, comunidades de Facebook, creadores de contenido.
- **Contagio con tope:** peso por fuerza del vínculo; tope de conformidad; minorías persistentes.
- **Dinámicas de confianza:** referidos, reseñas, señales de legitimidad (NIT, términos, pasarela reconocida), rumores y experiencias de estafa («tumbe»).
- **Líderes de opinión locales:** agentes con mayor alcance y sesgos propios.

### 8.9 Entrevistas y grupos focales sintéticos
- **Moderador sintético** con guía semiestructurada y reglas de neutralidad; registra sesgos del moderador.
- **Dinámica de grupo:** dominancia, silencio, acuerdo prematuro, subgrupos; la composición evita grupos homogéneos irreales.
- **Duración y fatiga:** la calidad de respuesta decae en sesiones largas.
- **Protocolo de profundización:** «por qué» en cadena, guiones de objeciones y pruebas proyectivas.

### 8.10 Comportamiento revelado vs. declarado
Además de preguntar, se simulan **tareas conductuales**: recorrer una landing con fricciones, decidir con presupuesto limitado, abandonar un pago por desconfianza, comparar contra una alternativa informal. Los resultados se reportan **aparte** de la intención declarada y se marcan como grado B/C hasta validarse con datos reales.

### 8.11 Anti-complacencia
- Los LLM tienden a ser amables y a coincidir con el interlocutor. Se contrarresta con: rasgo individual de desacuerdo, instrucciones de honestidad e incertidumbre, calibración del escepticismo contra anclas reales, y un **agente crítico** que revisa resultados «demasiado buenos».
- **Regla V-25:** si más del umbral de agentes expresa intención alta sin objeciones (valor inicial: 60%), el informe se marca «posible complacencia» y baja un grado de confianza.

### 8.12 Mejora «más humana» con personas reales (puente con N2/N3)
- **Panel espejo:** 30–50 voluntarios reales por ciudad prioritaria que aportan entrevistas y mensajes (con **consentimiento informado** y anonimización) para calibrar lenguaje, objeciones y ritmos.
- **Biblioteca viva de objeciones colombianas** alimentada por estudios reales.
- **Aprendizaje continuo:** cada validación real actualiza parámetros de sesgo, estilo y confianza por sector y región.

### 8.13 Límites que seguirán existiendo
Emoción vivida, novedades radicales sin análogo, comportamiento en crisis, subpoblaciones con poca información (rurales, étnicas, informales) y decisiones de alto riesgo seguirán requiriendo **personas reales**. El informe debe decirlo.

---

## 9. CALIBRACIÓN, VALIDACIÓN Y ANÁLISIS CUANTITATIVO

### 9.1 Banco de anclas de calibración
Una **ancla** es una pregunta o indicador cuya respuesta real en la población colombiana es conocida por una fuente confiable. Antes de usar la población sintética en una pregunta nueva, se le hacen las anclas relevantes y se compara.

| Familia de anclas | Ejemplos de indicadores | Fuente típica |
|---|---|---|
| Inclusión financiera | Tenencia de cuenta, uso de billeteras, pago digital frecuente | Superfinanciera, Banca de las Oportunidades, Findex |
| Digital | Uso de WhatsApp, compra en línea, dispositivo principal | MinTIC, DANE, estudios de comercio electrónico |
| Confianza | Confianza interpersonal, en instituciones, en empresas | LAPOP, Latinobarómetro |
| Seguridad y fraude | Victimización por estafa, percepción de inseguridad | DANE (convivencia y seguridad), Policía |
| Hogar y consumo | Tenencia de vehículo/moto, vivienda propia/arriendo, gasto en rubros | DANE (ECV, presupuesto de hogares) |
| Mercado laboral | Informalidad, ocupación por sector | DANE (GEIH) |
| Sector del estudio | Tasas de adopción o penetración conocidas del sector | Fuentes sectoriales |

El banco se versiona por país y por año. **Cada estudio usa mínimo 15 anclas** (valor inicial), de las cuales al menos 5 son del sector o de la geografía del estudio.

### 9.2 Gate de calibración

**Procedimiento**
1. Seleccionar anclas relevantes y su valor real (con fuente y fecha).
2. Ejecutar la población sintética con las anclas (sin conocer el valor real).
3. Calcular error absoluto por ancla y **error medio absoluto (EMA)**, por total y por segmento (ciudad, NSE).
4. Aplicar umbrales (valores iniciales, a ajustar con experiencia).

| Resultado | Criterio inicial | Consecuencia |
|---|---|---|
| **APROBADO** | ≥80% de anclas dentro de ±8 puntos porcentuales y EMA ≤ 6 pp; sin segmento con sesgo > 15 pp | Hallazgos sintéticos pueden llegar a grado B |
| **PARCIAL** | 60–80% dentro de tolerancia | Se ajustan parámetros y se repite; si persiste, grado máximo C |
| **NO APROBADO** | <60% dentro de tolerancia | Informe rotulado **nivel C**; se bloquea el veredicto «AVANZAR» sin validación real |

**Ajuste permitido:** recalibrar parámetros de la población (psicografía, sesgos, mezcla de modelos). **Prohibido:** «forzar» respuestas para que cuadren con las anclas; el ajuste actúa sobre rasgos, no sobre respuestas.

### 9.3 Métricas de experiencia y recomendación (definiciones únicas)
- **NPS** = % promotores (9–10) − % detractores (0–6) sobre la pregunta de recomendación 0–10. Es la **única** definición; las medias de recomendación 0–10 se rotulan «promedio de recomendación», nunca «NPS medio».
- **CSAT** (top-2-box en escala 1–5) y **CES** (1–7) solo se calculan cuando hay una experiencia de uso que evaluar (no sobre un concepto).
- En un estudio de **concepto** (sin uso previo), la recomendación es una **intención** y se reporta como tal.
- **Polarización y consenso** se reportan como descriptivos; la alerta de bimodalidad se explica cualitativamente.
- **Regla V-03:** el informe no puede mostrar NPS y «NPS medio» como cifras distintas del mismo constructo.

### 9.4 Embudo con caída realista
Cada agente atraviesa etapas con decisiones propias, no con una tasa global impuesta:

`Conciencia → Consideración → Intención → Prueba/Adopción → Retención/Recomendación`

- La caída entre etapas **emerge** de las decisiones del agente (confianza, precio, fricción de canal, alternativa informal).
- **Reglas:** ninguna etapa intermedia puede ser 100% si hay agentes con objeciones registradas (V-12); la conversión final debe ser consistente con la intención declarada descontada por sesgo hipotético (V-13).
- **Resultado:** rangos (mín–prob–máx) por etapa y por canal, con grado de confianza.

### 9.5 Backtesting con casos reales
**Objetivo:** medir cuánto se parece Prospéctica a la realidad, y publicar esa precisión (sin inflarla).

| Paso | Descripción |
|---|---|
| 1 | Seleccionar 15–20 casos de lanzamientos, cambios de precio o campañas en Colombia con resultado conocido |
| 2 | **Evitar contaminación:** preferir casos posteriores al corte de conocimiento de los modelos o casos privados de clientes; ocultar nombres y fechas; comprobar que el modelo no «recuerda» el resultado |
| 3 | Ejecutar el estudio sintético con la información disponible *antes* del lanzamiento |
| 4 | Comparar predicción vs. resultado: orden de preferencia de precio, rango de adopción, objeciones principales, canal más eficiente |
| 5 | Publicar métricas: acierto direccional, error de rango, correlación de rankings |
| 6 | Registrar en un **tablero de desempeño** por sector y ciudad |

> **Regla comercial:** ninguna afirmación de precisión («acierta el X%») sin un backtesting documentado y fechado.

### 9.6 Recalibración con datos reales (N2/N3)
- **Entrada:** 100–300 respuestas reales o 15–30 entrevistas por estudio.
- **Método:** comparación de distribuciones y de ranking de objeciones; ajuste **bayesiano** de parámetros (descuento intención→acción, sensibilidad al precio, desconfianza) usando los datos reales como evidencia; se guarda el cambio en un registro auditado.
- **Regla V-31:** cuando existen datos reales, **prevalecen** sobre los sintéticos y el informe lo muestra lado a lado. Las **discrepancias** entre sintético y real se destacan como el hallazgo más informativo.

### 9.7 Estadística: qué sí y qué no
| Sí | No |
|---|---|
| Descriptivos, distribuciones, dispersión, tamaños de efecto, órdenes de ranking | Intervalos de confianza y valores *p* presentados como inferencia poblacional |
| Estabilidad entre réplicas (§6.5) | «Margen de error», «representatividad nacional» |
| Pruebas como **herramienta exploratoria** con aviso explícito | «Significativo al 95%» sobre datos sintéticos |
| Intervalos sobre **datos reales** del N2/N3 | Mezclar datos reales y sintéticos sin etiquetarlos |

---

## 10. CONECTORES: GITHUB Y WEB

### 10.1 GitHub — para qué sirve
- **Comprender el producto del cliente** (README, documentación, issues, estructura) cuando es un SaaS/herramienta: qué hace, para quién, qué funciones existen.
- **Analizar competidores de código abierto:** actividad, madurez, comunidad, licencias, funciones.
- **Detectar riesgos técnicos y de adopción:** dependencia de terceros, licencias incompatibles, mantenimiento, seguridad básica visible.
- **Alimentar el StudyContext** y la matriz de competencia (§7.4).

### 10.2 Controles de seguridad y legales (obligatorios)

| Control | Regla |
|---|---|
| Permisos mínimos | **GitHub App u OAuth de solo lectura**, por repositorio autorizado; nunca acceso a toda la cuenta |
| Consentimiento | Autorización expresa del cliente por repositorio; registro de la autorización |
| Secretos | Escaneo automático; **no se almacenan** claves, tokens ni credenciales; si se detectan, se descartan y se alerta al cliente |
| Alcance de lectura | Se leen solo metadatos, README/documentación, issues y estructura necesaria; **no se copia código** más allá de lo imprescindible para el análisis |
| Uso del código del cliente | **Prohibido entrenar o afinar modelos con el código o documentos del cliente**; no se comparte con otros clientes |
| Retención | Eliminación a solicitud y por defecto a los X días tras la entrega (valor inicial: 90) |
| Licencias | Para repos de terceros, respetar la licencia; solo citar con atribución y extensión limitada |
| Confidencialidad | Acuerdo de confidencialidad (NDA) y cláusulas en el contrato (§14) |
| Proveedores de IA | Verificar que el proveedor de modelos no use los datos del cliente para entrenar; **minimizar y redactar** datos antes de enviarlos |

### 10.3 Investigación web y *scraping* — reglas de ingeniería y cumplimiento

| Regla | Detalle |
|---|---|
| Prioridad a APIs oficiales | Usar APIs y datos abiertos antes que *scraping* |
| Respeto de `robots.txt` y términos de uso | Lista de dominios permitidos/bloqueados; revisión legal de fuentes sensibles |
| Tasa y etiqueta | *Rate limiting*, identificación del agente, reintentos con retroceso |
| Sin elusión | **No se evaden** muros de acceso, CAPTCHAs ni medidas técnicas; se evita cualquier acceso no autorizado (riesgo de delitos informáticos, Ley 1273 de 2009) |
| Datos personales | **No se recolectan** datos personales identificables de personas particulares; si una reseña o comentario los contiene, se anonimiza antes de almacenar |
| Evidencia, no copia | Se guarda captura y hash para **verificación interna**; en el informe solo se parafrasea o se cita brevemente con atribución |
| Calidad de fuentes | Puntuación de confiabilidad; las fuentes comunitarias se usan para lenguaje y objeciones, no para cifras |
| Sesgo de selección | Se declara qué fuentes se consultaron y cuáles no |
| Alucinación | Todo dato web pasa por el Evidence Ledger (§7.7); sin registro no entra al informe |

### 10.4 Componentes técnicos
- **Cola de tareas** (p. ej., Celery/RQ o equivalente) para trabajos de investigación.
- **Navegador sin interfaz** para páginas dinámicas, con aislamiento (contenedor) y límites de recursos.
- **Caché y deduplicación** por URL y hash.
- **Extractor** de texto y tablas con validación de unidades y periodos.
- **Evaluador de calidad**: frescura, tipo de fuente, coincidencia entre fuentes.

---

## 11. PRECIO, ECONOMÍA UNITARIA Y FINANZAS

### 11.1 Elegir el modelo de monetización **antes** de medir precios

| Modelo | Cuándo aplica | Qué se prueba | Ejemplo |
|---|---|---|---|
| **Tarifa fija por servicio** | Servicios profesionales, consultas | Rangos de precio | Orientación inicial (NEXO) |
| **Suscripción** | SaaS, membresías | Planes, límites, descuento anual | Herramientas B2B |
| **Comisión porcentual (take rate)** | Marketplaces, escrow, pagos | **% y mínimo por transacción** | COFRE |
| **Freemium** | Productos virales | Qué es gratis, umbral de conversión | Apps de productividad |
| **Uso / consumo** | APIs, créditos | Precio por unidad y paquetes | Servicios de IA |
| **Honorario de éxito** | Reclamaciones, cobro | % sobre resultado (solo si es legal y viable) | Gestión de reclamaciones |
| **Mixto** | Combinaciones | Estructura y complejidad percibida | Base + comisión |

**Regla P0.3:** el modelo evaluado debe coincidir con el modelo declarado y **confirmado** en el paso 1. Si el negocio cobra comisión, se evalúan **porcentajes** (y mínimos), no escalones fijos.

### 11.2 Métodos de precio

| Método | Uso | Cautelas |
|---|---|---|
| **Van Westendorp (PSM) + NMS** | Rango aceptable y óptimo de ingreso/margen para servicios de precio fijo | Es descriptivo; sensible a la redacción; no usar con comisiones sin adaptación |
| **Gabor-Granger (con monotonía)** | Curva de demanda por escalones | La intención declarada **sobreestima** la compra: aplicar descuento calibrado |
| **MaxDiff / conjoint ligero** | Qué atributos y planes valoran más | Requiere diseño experimental cuidadoso |
| **Benchmarks competitivos** | Anclas de mercado | Fuente y fecha; no mezclar países |
| **Valor percibido/ROI (B2B)** | Precio como fracción del ahorro/ingreso generado | Requiere supuestos explícitos del valor |
| **Costo + margen objetivo** | Piso de viabilidad | Informar margen objetivo y supuestos |

**Salida:** un **corredor de precio** (mínimo viable – recomendado – techo), con grado de confianza, **por segmento y ciudad** cuando haya diferencias, y con la **elasticidad** estimada. Se muestra siempre la intención **cruda** y la **calibrada**.

### 11.3 Intención declarada → compra real
- Se aplica un **factor de descuento** (no un número fijo): se estima por categoría y nivel de confianza, se parte de rangos de la literatura y se **recalibra con datos reales** del N2/N3 y del backtesting.
- El informe presenta: `intención declarada → intención ajustada → conversión estimada (rango)`.

### 11.4 Economía unitaria (definiciones)

| Métrica | Fórmula |
|---|---|
| Ingreso por unidad (ARPU / take rate × ticket) | Según modelo (ver §11.1) |
| Costo variable por unidad (CV) | Pasarela, logística, soporte, API, comisiones, impuestos aplicables |
| **Margen de contribución (MC)** | `Ingreso por unidad − CV` |
| **CAC** | `Gasto de adquisición ÷ clientes nuevos` (por canal y rango) |
| **LTV** | `MC por periodo × vida esperada` (con churn y frecuencia) |
| **Razón LTV/CAC** | `LTV ÷ CAC` |
| **Payback** | `CAC ÷ MC mensual` |
| **Punto de equilibrio** | `Costos fijos mensuales ÷ MC por unidad` (unidades/mes) |
| **Runway** | `Caja ÷ quema mensual neta` |

**Semáforo financiero (heurísticas iniciales, ajustables por sector):** LTV/CAC ≥ 3 verde, 1–3 ámbar, < 1 rojo; payback ≤ 12 meses verde, 12–24 ámbar, > 24 rojo; MC > 0 obligatorio para «AVANZAR». **Regla V-07:** si CAC > MC de la primera compra y no hay recurrencia demostrada, el informe debe mostrarlo y explicar cómo se recuperaría el CAC.

### 11.5 Proyección a 24 meses y Monte Carlo
- **Mes a mes (M1–M24)**, no trimestral, para las partidas clave.
- Parámetros con distribuciones (triangular/PERT desde mín–prob–máx), **correlaciones** declaradas (p. ej., CPL y conversión).
- **≥5.000 corridas** (valor inicial); resultados **P10/P50/P90** de ingresos, caja, clientes y punto de equilibrio; **probabilidad** de alcanzar equilibrio antes del mes 24 y de caja negativa.
- **Necesidad de financiación** = máxima caja negativa acumulada en P90 + colchón (valor inicial: 3 meses de gastos).
- **Tornado** de sensibilidad y **puntos de quiebre** («si el CAC supera X, el negocio no es viable»).
- Los tres escenarios (conservador/base/optimista) se **derivan** de los percentiles; no son números independientes.

### 11.6 Conciliación (anti-contradicción)
Tabla obligatoria que muestra el **camino del dinero**: precio/tasa evaluado → mix real de productos/planes → ingreso por unidad → CV → MC → margen total. Si el ingreso por unidad difiere del precio óptimo, **se explica el mix** (V-05).

### 11.7 Ejemplo aplicado: COFRE (escrow de pagos) en V3
| Elemento | Enfoque V3 |
|---|---|
| Mecanismo | **Comisión %** sobre el valor custodiado + mínimo por operación + posibles servicios premium |
| Preguntas de precio | «¿Qué comisión te parece justa? ¿A partir de qué % lo dejarías de usar?» por tamaño de transacción y segmento (vendedor, comprador, comercio) |
| Riesgos clave a cuantificar | Desconfianza a pagos anticipados, necesidad de NIT/términos visibles, medios de pago (Nequi, Daviplata, PSE, Efecty), regulación de custodia de fondos |
| Métricas | GMV, *take rate*, margen tras costos de pasarela, tasa de disputas, CAC por lado del mercado (vendedores/compradores) |
| Validación real | Piloto con un grupo de comercios y compradores en 2 ciudades, umbrales definidos antes |

---

## 12. VALIDADOR DE CONSISTENCIA Y CONTROL DE CALIDAD

### 12.1 Qué es
Un conjunto de **reglas determinísticas** que se ejecutan sobre el `analytics_bundle.json`, la base de datos y el texto del informe **antes de publicar**. Genera un **Informe de Consistencia** (anexo) con resultado por regla.

### 12.2 Severidades
| Severidad | Significado | Efecto |
|---|---|---|
| **BLOQUEO** | Contradicción o violación grave | El informe **no se puede publicar** |
| **ADVERTENCIA** | Inconsistencia atenuable o dato débil | Se publica solo con nota visible y baja el grado de confianza |
| **INFO** | Observación de calidad | Se registra |

### 12.3 Familias de reglas (lista completa en Anexo D)
Muestra y cuotas · Definición de métricas · Precios y conciliación · Embudo · Economía unitaria y finanzas · Calidad de texto y diversidad · Calibración · Fuentes y evidencia · Legal y lenguaje prohibido · Reproducibilidad.

### 12.4 Verificación narrativa
El **redactor** (LLM) solo puede usar cifras que existan en el bundle; un verificador compara cada número del texto con el bundle (extensión de `verify_numeric_consistency`). Cualquier cifra sin respaldo bloquea la publicación.

### 12.5 Revisión humana (firma de analista)
Un analista revisa: (1) StudyContext, (2) cuotas, (3) anclas, (4) muestra de respuestas, (5) veredicto y recomendaciones, (6) lenguaje (promesas, claims). Su firma queda en la ficha de transparencia.

---

## 13. ARQUITECTURA TÉCNICA Y DATOS

### 13.1 Principios
- Conservar el stack actual (Flask + Vue 3 + SQLite WAL + econometría determinística + multiagente) y **añadir módulos**, no reescribir.
- Separar siempre: **datos → cálculo determinístico → redacción → verificación**.
- Todo resultado es **reproducible** (semillas, versiones, hashes).
- **Aislamiento por cliente y por proyecto.**

### 13.2 Módulos nuevos o modificados

| Módulo | Función | Estado |
|---|---|---|
| `intake_brief` | Formulario de brief y consentimientos | Nuevo |
| `study_context_builder` + **confirmación humana** | Extracción y confirmación del modelo de negocio | Modificado |
| `secondary_research` | Investigación secundaria + Evidence Ledger | Nuevo |
| `github_connector` | Lectura segura de repos | Nuevo |
| `web_researcher` | Búsqueda/rastreo con controles | Modificado (de `live_web_researcher`) |
| `persona_engine_v2` | 7 capas, ficha de persona, estilo | Nuevo (reemplaza `oasis_profile_generator` y parte de `demographic_sampler`) |
| `calibration` | Anclas, gate, backtesting, recalibración | Nuevo |
| `survey_engine` | Cuestionarios con imperfecciones y cuotas | Modificado |
| `channels/adapters` | Canales con variabilidad y reglas anti-repetición | Modificado |
| `pricing_econometrics` | Modelos de precio por mecanismo de cobro | Modificado |
| `funnel_finance` | Embudo emergente + Monte Carlo | Modificado |
| `validators` | Reglas V-01…V-45 | Nuevo |
| `report_builder_v3` | 18 capítulos + PDF/PPTX/XLSX + paquete de reproducibilidad | Nuevo (extiende `report_agent_v2`) |
| `compliance` | Consentimientos, retención, registro de tratamiento, exclusiones | Nuevo |
| `llm_gateway` | Enrutamiento multi-modelo, redacción de datos, costos | Modificado |

### 13.3 Modelo de datos (entidades principales)

| Entidad | Campos clave |
|---|---|
| `client` | id, nombre, país, contacto, contrato, NDA, consentimientos |
| `project` | id, client_id, nombre, nivel (N0–N3), estado, country_pack |
| `brief` | project_id, campos del Anexo A, versión, confirmado_por, fecha |
| `study_context` | project_id, modelo_negocio (JSON), confirmado (bool), versión |
| `evidence` | Ledger (§7.7) |
| `population` | project_id, diseño de cuotas, semilla global, anclas, resultado del gate |
| `agent` | agent_id, ficha (JSON), modelo, semilla, versión del motor |
| `interaction` | agent_id, canal, estímulo, respuesta, tokens, modelo, semilla, timestamp |
| `analytics_bundle` | JSON sellado, hash, versión |
| `validation_run` | reglas, resultados, severidad, resolución |
| `report` | project_id, versión, formatos, hash, firma_analista |
| `backtest_case` | caso, predicción, resultado real, métricas |
| `real_data_batch` | project_id, tipo (encuesta/entrevista), n, anonimización, consentimiento |
| `audit_log` | quién, qué, cuándo, desde dónde |

### 13.4 API (nuevos endpoints orientativos)
- `POST /api/brief` · `POST /api/study-context/confirm`
- `POST /api/research/secondary/run` · `GET /api/research/evidence`
- `POST /api/github/authorize` · `POST /api/github/analyze`
- `POST /api/population/build` · `POST /api/calibration/run` · `GET /api/calibration/result`
- `POST /api/validators/run` · `GET /api/validators/report`
- `POST /api/report/generate?format=pdf|pptx|xlsx|zip`
- `POST /api/real-data/upload` · `POST /api/calibration/update`
- `GET /api/compliance/records` · `DELETE /api/project/<id>/data` (eliminación)

### 13.5 Orquestación y reproducibilidad
- **Cola de trabajos** con reintentos, checkpoints por etapa y **reanudación**.
- **Registro de versiones**: motor, modelos, prompts, bancos de anclas, country pack.
- **Cadena de hashes** (bundle → informe) para detectar alteraciones.
- **Modo «re-ejecución exacta»** para auditoría (misma semilla, mismos modelos cuando sea posible).

### 13.6 Gateway de modelos
- Enrutamiento entre **≥2 familias de modelos** para diversidad y resiliencia.
- **Redacción previa de datos personales** y de datos confidenciales no necesarios.
- Control de **costos** por estudio (presupuesto, alertas, *caching* de llamadas deterministas).
- Registro de **latencia, errores y reintentos**; degradación controlada cuando un proveedor falla.
- Política de **no entrenamiento** con datos del cliente (contrato con proveedores).

### 13.7 Almacenamiento y escalado
- **Piloto/uso interno:** SQLite WAL es suficiente.
- **Multi-cliente (SaaS):** migrar a **PostgreSQL** con aislamiento por *tenant*; almacenamiento de objetos para capturas, reportes y bundles; copias de seguridad cifradas.

### 13.8 Seguridad
- Autenticación robusta, roles (cliente, analista, administrador, auditor), **MFA** para analistas/administradores.
- Cifrado en tránsito y en reposo; gestión de secretos; registro de acceso (*audit log*).
- **Aislamiento de ejecución** para *scraping* y análisis de repos (contenedores sin acceso a la red interna).
- Pruebas de seguridad básicas (dependencias, OWASP Top 10) antes de abrir a clientes.
- Plan de respuesta a incidentes y notificación (ver §14).

### 13.9 Estrategia de pruebas
| Tipo | Qué cubre |
|---|---|
| Unitarias y de contrato | Cálculos, esquemas JSON, endpoints |
| **Estudios dorados** | 10–20 estudios de referencia con resultados esperados y tolerancias |
| **Pruebas de mutación del validador** | Introducir errores a propósito (p. ej., embudo 100%) y verificar que el validador los detecta |
| Regresión de calibración | Que una nueva versión no empeore el EMA en las anclas |
| Pruebas de diversidad | Umbrales §8.6 |
| Pruebas legales | Que los textos del informe no contengan lenguaje prohibido (V-40…V-45) |
| E2E por país | Escenarios completos por Country Pack |

### 13.10 Observabilidad
Tablero con: costo por estudio, tiempo por etapa, errores de modelo, EMA de calibración, tasa de bloqueos del validador, desempeño de backtesting, satisfacción del cliente.

---

## 14. MARCO LEGAL Y DE CUMPLIMIENTO (COLOMBIA)

> **Advertencia:** esta sección organiza **qué revisar y qué construir**; no reemplaza el concepto de un abogado. Las referencias normativas se verificaron en fuentes públicas a la fecha de redacción y **deben reconfirmarse** (ver §14.9).

### 14.1 Estado normativo relevante a la fecha

| Tema | Estado según fuentes consultadas (nov. 2026) | Implicación |
|---|---|---|
| **Ley de inteligencia artificial** | Según fuentes consultadas, **no hay una ley específica de IA vigente**. El proyecto anterior (043/2025 Senado – 324/2025 Cámara) se hundió; está en trámite el **Proyecto de Ley 025 de 2026 Cámara** (ponencia positiva para primer debate, sept./oct. 2026), que propone una **clasificación de sistemas de IA por niveles de riesgo** | Diseñar desde ya con prácticas de transparencia y supervisión humana; revisar el proyecto trimestralmente |
| **Datos personales e IA** | La **Circular Externa 002 de 2024 de la SIC** (21 de agosto de 2024) fija lineamientos para el tratamiento de datos personales en sistemas de IA: criterios de **idoneidad, necesidad, razonabilidad y proporcionalidad**, **responsabilidad demostrada**, **privacidad desde el diseño**, gestión de riesgos y seguridad | Aplica a Prospéctica cuando trate datos personales para desarrollar, probar o usar IA |
| **Encuestas (Ley 2494 de 2025)** | Regula la elaboración, publicación y divulgación de encuestas; exige ficha técnica con datos como quién la realizó y encomendó, financiación, tipo y tamaño de muestra y procedimiento. La Corte Constitucional la describe como regulación de **encuestas electorales y de opinión política**; hay demandas y un proyecto de derogación en curso | **Excluir** estudios electorales/políticos (§14.7); no presentar resultados sintéticos como «encuesta» ni publicarlos como estudio cuantitativo de opinión sin concepto jurídico |

### 14.2 Matriz de normas y acciones

| Norma / fuente | Qué regula | Cómo afecta a Prospéctica | Acción de ingeniería / compliance |
|---|---|---|---|
| **Constitución, art. 15** | Habeas data y derecho a la intimidad | Base de todo tratamiento de datos personales | Principios de finalidad, necesidad, circulación restringida, seguridad |
| **Ley 1581 de 2012** (+ reglamentación, compilada en el Decreto 1074 de 2015; verificar) | Protección de datos personales | Datos del cliente y de sus colaboradores; datos de panelistas reales (N2/N3); datos en documentos cargados; correos de contacto | Política de tratamiento, aviso de privacidad, autorizaciones previas, expresas e informadas, atención de consultas y reclamos, manual interno, medidas de seguridad |
| **Ley 1581, art. 26 (transferencia internacional)** | Restricciones para enviar datos personales a países sin nivel adecuado de protección, con excepciones | Proveedores de modelos de lenguaje, nube y *scraping* pueden estar fuera de Colombia | **Minimización y anonimización antes de enviar a proveedores**; contratos de transmisión/encargo; verificar país y excepciones aplicables |
| **Registro Nacional de Bases de Datos (RNBD)** | Inscripción de bases de datos para ciertos responsables | Posible obligación según tamaño/umbral | Verificar umbral vigente y registrar si aplica |
| **Ley 1266 de 2008** | Habeas data financiero y crediticio | Solo si se tratan datos de historial crediticio | Evitar; si es indispensable, revisión específica |
| **Circular Externa 002/2024 SIC** | Lineamientos de IA y datos personales | Diseño de agentes, pruebas y monitoreo con datos | Evaluación de impacto de privacidad, privacidad por diseño, trazabilidad, supervisión humana |
| **Ley 1480 de 2011 (Estatuto del Consumidor)** | Información veraz, publicidad no engañosa, términos claros, garantías, ventas a distancia | Venta del servicio a personas naturales (B2C) y a emprendedores | Precios totales, alcance, límites de IA, T&C, canal de PQR; **no** claims de precisión o garantía de resultados; revisar derecho de retracto en contratación a distancia con personas naturales |
| **Ley 527 de 1999 y reglamentación de firma electrónica** | Validez de mensajes de datos y firmas electrónicas | Contratación y consentimientos digitales | Firma electrónica / aceptación con trazabilidad (fecha, IP, versión del texto) |
| **Derechos de autor (Ley 23 de 1982; Decisión Andina 351 de 1993; verificar actualizaciones)** | Obras, software, bases de datos, citas | Informes, software, personas generadas, contenido de terceros | Cláusulas de titularidad y licencia; citas breves con atribución; no copiar contenido protegido; revisar titularidad de contenido generado por IA |
| **Secretos empresariales y competencia desleal (Ley 256 de 1996; verificar)** | Protección de información reservada | Documentos de negocio y repos de clientes | NDA, controles de acceso, trazabilidad |
| **Ley 1273 de 2009 (delitos informáticos)** | Acceso abusivo, daño informático, interceptación | *Scraping* y conexión a repos | Prohibido eludir controles de acceso; respetar permisos y términos; autorización por escrito del cliente |
| **Estatuto Tributario / DIAN** | Facturación electrónica, IVA, retenciones | Cobro de servicios | Facturación electrónica; asesoría contable; definir entidad que factura |
| **Marco societario** | Forma jurídica | El nombre «Inc.» sugiere sociedad extranjera; en Colombia lo habitual es S.A.S. | **Definir** la figura jurídica (S.A.S. colombiana, filial o entidad extranjera) y sus efectos tributarios, contractuales y de datos |
| **Regulación sectorial del cliente** (SFC, SIC, INVIMA, Mintransporte, etc.) | Licencias, custodia de fondos, salud, seguros | El estudio debe **señalarla**, no resolverla | Capítulo 14 del informe con banderas rojas y recomendación de asesoría especializada |
| **Código ICC/ESOMAR y guía «20 preguntas» de ESOMAR** (autorregulación) | Transparencia y ética en investigación y en servicios con IA | Estándar de confianza para clientes | Alinear ficha de transparencia, consentimientos y contratos |
| **Referencias voluntarias de gestión de IA** (p. ej., NIST AI RMF, ISO/IEC 42001) | Gobierno y gestión de riesgos de IA | Madurez y confianza | Adoptar como guía interna de gobernanza (§15) |

### 14.3 Obligaciones operativas de Prospéctica como empresa

| Área | Qué debe existir antes de vender |
|---|---|
| **Datos personales** | Política de tratamiento; aviso de privacidad; formatos de autorización; manual interno; procedimiento para consultas/reclamos y para derechos del titular; inventario de bases de datos y flujos; contratos con encargados (hosting, modelos); registro de incidentes; oficial responsable designado |
| **Seguridad de la información** | Controles del §13.8; plan de respuesta a incidentes que incluya notificación a la autoridad cuando corresponda |
| **Contratos** | Contrato marco de servicios (MSA) + orden de trabajo por estudio (SOW) + NDA + acuerdo de encargo de datos (DPA) |
| **Consumidor** | Términos y condiciones; política de reembolsos y correcciones; canal de PQR; información clara de precios y alcance |
| **Propiedad intelectual** | Registro de marca «Prospéctica»; política de licencias del informe; cláusulas sobre código/documentos del cliente |
| **Tributario/contable** | Facturación electrónica; asesor contable; definición de la entidad |
| **Publicidad** | Manual de claims permitidos/prohibidos (§14.6) |

### 14.4 Tratamiento de datos en cada módulo

| Módulo | Datos personales | Base y medidas |
|---|---|---|
| Intake y cuenta de cliente | Sí (nombre, correo, teléfono) | Autorización; finalidad contractual; seguridad |
| Documentos cargados por el cliente | Posible | Aviso al cliente para **no subir datos personales innecesarios**; detección y redacción automática; DPA |
| Agentes sintéticos | **No** (no son personas reales) | Se rotulan «sintéticos»; no se generan identidades reales ni se usan datos de personas reales como plantilla identificable |
| Panel real (N2/N3) | Sí | **Consentimiento informado**, anonimización, retención limitada, derecho de retiro; sin menores; sin datos sensibles salvo necesidad y autorización específica |
| *Scraping* / web | Posible incidental | No recolectar datos personales; anonimizar; no perfilar individuos |
| Repos GitHub | Posible (autores, correos en *commits*) | Minimizar; no almacenar identificadores personales; ver §10 |
| Registros (logs) | Sí (IP, usuario) | Retención limitada; acceso restringido |

### 14.5 Contratos y textos modelo (resumen; cláusulas en Anexo F)
Elementos mínimos del contrato con el cliente:
1. **Objeto y naturaleza sintética** del servicio; qué es y qué no es.
2. **Entregables, plazos y criterios de aceptación.**
3. **Responsabilidades del cliente** (veracidad del brief, autorizaciones sobre repos/documentos).
4. **Confidencialidad y NDA**; propiedad y uso de la información del cliente; **prohibición de entrenar** con ella.
5. **Propiedad intelectual y licencia** del informe y de los datos derivados.
6. **Tratamiento de datos personales** (encargo, subencargados, transferencias internacionales, seguridad, retención/eliminación).
7. **Limitación de responsabilidad** y exclusión de garantías de resultado (con las salvedades que la ley imponga).
8. **Uso permitido** y categorías excluidas.
9. **Corrección de errores** (política de errata y re-ejecución).
10. **Ley aplicable y solución de controversias.**

### 14.6 Claims y publicidad (manual de lenguaje)

| Permitido | Prohibido |
|---|---|
| «Pre-validación con agentes sintéticos calibrados con fuentes oficiales» | «Estudio con rigor ESOMAR/ISO 20252» (si no hay certificación ni encuesta real) |
| «Reduce incertidumbre y diseña tu validación real» | «Reemplaza tu encuesta» / «Predice la demanda» |
| «Resultados con grado de confianza explícito» | «Resultados garantizados», «100% precisos» |
| «Calibrado contra [n] indicadores oficiales (error medio X)» *solo si es verdad y está documentado* | «Margen de error ±X%» o «representativo de Colombia» |
| «Rendimiento en *backtesting* documentado (fecha, casos)» | Cualquier cifra de acierto sin *backtesting* publicado |
| «Estudio sintético» en toda comunicación | Presentar opiniones de agentes como opiniones de personas reales |

### 14.7 Categorías excluidas o restringidas

| Categoría | Política |
|---|---|
| **Electoral / opinión política** | **Excluida** (riesgo regulatorio —Ley 2494 de 2025— y reputacional) |
| **Menores de edad** como población de estudio | Excluida o con revisión especial |
| **Salud individual y datos sensibles** | Restringida: solo conceptos de mercado, sin diagnóstico ni datos personales de salud |
| **Decisiones individuales sobre crédito, empleo o seguros** | Excluida (riesgo de discriminación y de uso indebido) |
| **Contenido ilícito, armas, explotación, desinformación** | Excluida |
| **Difamación de personas o marcas reales** | Las percepciones de competidores se redactan como «percepciones simuladas» con respaldo de fuentes; no se atribuyen hechos no verificados |
| **Presentar resultados sintéticos como si fueran de personas reales** | Prohibido en cualquier formato |
| **Estudios que sirvan para engañar a inversionistas o autoridades** | Prohibido; el contrato lo permite terminar |

### 14.8 Qué debe decir el informe sobre el marco legal del negocio del cliente (capítulo 14)
- Normas sectoriales aplicables con **fecha de verificación y enlace**.
- Banderas rojas: licencias, custodia de fondos, datos sensibles, publicidad regulada, actividades reservadas a profesionales (p. ej., ejercicio de la abogacía en servicios de reclamaciones).
- Recomendación explícita de **asesoría especializada** cuando haya riesgo alto.
- **Sin** conclusiones jurídicas definitivas.

### 14.9 Procedimiento de vigilancia normativa
- **Responsable:** oficial de cumplimiento + abogado externo.
- **Frecuencia:** trimestral y ante eventos (nueva ley, circular, sentencia).
- **Tablero legal:** norma, estado, impacto, acción, responsable, fecha. Incluye al menos: IA (PL 025/2026 Cámara), datos personales (SIC), encuestas (Ley 2494 y su eventual derogación), consumidor, firma electrónica y regulaciones de cada país activo.
- **Regla:** ningún Country Pack nuevo se activa sin revisión legal local.

### 14.10 Checklist legal pre-lanzamiento (P0)
- [ ] Definir entidad jurídica y facturación.
- [ ] Política de tratamiento de datos, aviso de privacidad y autorizaciones.
- [ ] Inventario de bases de datos y flujos de datos (incluye proveedores de IA).
- [ ] Contratos con encargados y evaluación de transferencias internacionales.
- [ ] Evaluación de impacto de privacidad del Persona Engine y de los conectores.
- [ ] Términos y condiciones, política de reembolsos/errata y canal de PQR.
- [ ] MSA, SOW, NDA, DPA modelo revisados por abogado.
- [ ] Manual de claims y revisión de la web comercial.
- [ ] Registro de marca y dominios.
- [ ] Política de categorías excluidas implementada en el producto.
- [ ] Plan de respuesta a incidentes y de notificación.
- [ ] Verificación del umbral de RNBD y registro si aplica.

---

## 15. ÉTICA, GOBERNANZA DE IA Y OPERACIÓN HUMANA

### 15.1 Principios
1. **Transparencia:** todo lo sintético se rotula como tal.
2. **Honestidad sobre los límites:** se dice qué no se puede concluir.
3. **Supervisión humana:** ningún informe sale sin firma de analista.
4. **Equidad:** auditoría contra estereotipos regionales, de estrato y de género.
5. **Privacidad desde el diseño:** minimización, anonimización y retención limitada.
6. **Reproducibilidad y auditabilidad.**
7. **No daño:** rechazo de usos engañosos o dañinos.
8. **Mejora continua con evidencia real.**

### 15.2 Roles

| Rol | Responsabilidad |
|---|---|
| **Director metodológico** | Diseño de estudios, calibración, criterios de calidad |
| **Analista senior (firmante)** | Revisión y firma de informes; conversación con el cliente |
| **Científico/ingeniero de datos** | Motor, validadores, calibración, *backtesting* |
| **Oficial de datos personales / compliance** | Políticas, contratos, derechos del titular, incidentes, vigilancia normativa |
| **Experto local por país** | Revisión cultural, lingüística y de mercado del Country Pack |
| **Responsable de seguridad** | Controles técnicos y respuesta a incidentes |

### 15.3 Gobierno del modelo
- **Ficha de modelo** (*model card*) del motor y de cada versión: propósito, datos, métricas, límites, riesgos.
- **Gestión de cambios:** ninguna actualización de modelo/prompt llega a producción sin pasar la **regresión de calibración** y los estudios dorados.
- **Evaluación de sesgos** semestral: comparar rasgos y respuestas por región, estrato y género contra datos reales.
- **Registro de incidentes:** errores de informe, filtraciones, fallas de calibración; con análisis de causa y acciones.

### 15.4 Política de correcciones (errata)
Si el cliente o el equipo detecta un error: se documenta, se corrige, se **re-ejecuta sin costo** cuando el error es atribuible a Prospéctica, y se notifica a los afectados. Las correcciones quedan en el historial del informe.

### 15.5 Transparencia pública (diferenciador)
Publicar (con consentimiento de clientes cuando aplique) un **tablero de desempeño**: resultados de *backtesting*, EMA de calibración por versión, cantidad de estudios con validación real y discrepancias aprendidas. Es la mejor respuesta a la pregunta «¿por qué debería creerles?».

---

## 16. MODELO COMERCIAL Y OPERACIÓN

### 16.1 Estructura de oferta

| Nivel | Entrega | Tiempo | Para quién |
|---|---|---|---|
| **N0 Radar** | Brief guiado + resumen de investigación + hipótesis + riesgos | Horas | Ideas tempranas, filtro rápido |
| **N1 Pre-validación** | Informe completo 18 capítulos + libro de datos + plan de validación | 1–3 días | Startups, pymes, ideas serias |
| **N2 Sintético + real ligero** | N1 + 100–300 respuestas reales o 15–30 entrevistas + recalibración | 2–4 semanas | Decisiones de inversión media |
| **N3 Programa** | N2 + piloto + seguimiento a 90 días + informe comparativo | 8–12 semanas | Lanzamientos, rondas de inversión |

**Complementos:** país o ciudad adicional; módulo de competencia/repos; auditoría de supuestos para inversionistas; monitoreo trimestral; entrenamiento de equipos en el plan de validación.

### 16.2 Fijación de precios (método, sin cifras)
1. **Piso de costo por estudio:** costo de modelos + cómputo + datos/licencias + panel real (N2/N3) + horas de analista + legal/cumplimiento + margen de error de calibración.
2. **Valor para el cliente:** costo evitado de equivocarse (desarrollo, pauta, inventario) y ahorro frente a un estudio tradicional.
3. **Referencias de mercado:** cotizaciones reales de firmas locales y de plataformas de investigación (se levantan en la fase de validación comercial).
4. **Prueba de precio con clientes reales** (Van Westendorp aplicado al propio producto), aplicando las mismas reglas de este documento.

### 16.3 Operación de un estudio (SLA interno)

| Etapa | Responsable | Tiempo objetivo (N1) |
|---|---|---|
| Intake y confirmación | Analista + cliente | Mismo día |
| Investigación secundaria | Motor + analista | 2–6 horas |
| Población, calibración y simulación | Motor | 2–8 horas |
| Validación y consistencia | Motor + analista | 1–3 horas |
| Redacción, revisión y firma | Analista | 4–12 horas |
| Entrega y sesión de resultados | Analista | 1 hora |

### 16.4 Ventas y alianzas
- **Canales:** aceleradoras, incubadoras y programas de emprendimiento; universidades; cámaras de comercio; fondos y *angels* que necesitan auditar supuestos; comunidades de creadores de SaaS/IA.
- **Prueba social creíble:** casos de estudio con **comparación sintético vs. real**; *backtesting* público.
- **Oferta de entrada:** N0 gratuito o de bajo costo para captar y educar; conversión a N1.
- **Educación de mercado:** guías sobre «qué es y qué no es un estudio sintético», para evitar expectativas infladas.

### 16.5 Políticas al cliente
- **Garantía de calidad (no de resultado):** si hay error atribuible a Prospéctica, se corrige y re-ejecuta.
- **Sin promesas de demanda ni de inversión.**
- **Derecho a eliminación** de datos y entrega del paquete de reproducibilidad.
- **Conflictos de interés:** Prospéctica no cobra comisiones por conseguir inversión ni por ventas del cliente que puedan sesgar el veredicto.

---

## 17. HOJA DE RUTA, KPIs Y RIESGOS

### 17.1 Fases

| Fase | Duración orientativa | Entregables | Criterio de aceptación |
|---|---|---|---|
| **0. Corrección P0** | Semanas 0–2 | Retiro de claims ESOMAR/ISO/IC; Ficha de Transparencia; validador (≥25 reglas críticas); confirmación de StudyContext; plantilla de modelo de negocio | Un estudio de COFRE re-generado pasa el validador sin bloqueos y con modelo de comisión |
| **1. Investigación y Persona Engine** | Semanas 2–10 | `secondary_research` + Evidence Ledger; Persona Engine V2 (capas 1–7); controles de diversidad; banco de anclas Colombia v1 | Gate de calibración ejecutable; métricas de diversidad dentro de umbral |
| **2. Calibración y backtesting** | Semanas 8–18 | 15–20 casos de *backtesting*; tablero de desempeño; recalibración bayesiana; informe PDF/PPTX/XLSX | Métricas publicadas con metodología; EMA documentado |
| **3. Legal y operación** | Semanas 4–14 (en paralelo) | Políticas, contratos, T&C, DPA, evaluación de impacto, registro de marca, roles | Checklist §14.10 completo |
| **4. Piloto con clientes** | Semanas 14–26 | 5–10 clientes N1/N2; panel real en 2–3 ciudades; casos de estudio | Satisfacción y comparación sintético vs. real documentadas |
| **5. Escala y país 2** | Mes 7–12 | PostgreSQL multi-cliente; Country Pack nuevo; auditoría externa | Revisión legal y experto local del país 2 |

### 17.2 Backlog priorizado

| ID | Tarea | Prioridad |
|---|---|---|
| B-01 | Reemplazar capítulo ESOMAR/IC por Ficha de Transparencia Sintética | P0 |
| B-02 | Validador V-01…V-45 con bloqueo de publicación | P0 |
| B-03 | Paso de confirmación del StudyContext + plantilla de modelo de negocio | P0 |
| B-04 | Módulo de investigación secundaria + Evidence Ledger | P0 |
| B-05 | Conciliación precio→ingreso→margen y semáforo financiero | P0 |
| B-06 | Persona Engine V2 (microdatos, 7 capas, imperfecciones) | P1 |
| B-07 | Banco de anclas y gate de calibración | P1 |
| B-08 | Embudo emergente y anti-uniformidad por canal | P1 |
| B-09 | Monte Carlo y escenarios derivados | P1 |
| B-10 | Report builder PDF/PPTX/XLSX/ZIP + firma de analista | P1 |
| B-11 | Conectores GitHub y web con controles legales | P1 |
| B-12 | *Backtesting* y tablero de desempeño | P1 |
| B-13 | Panel real y recalibración (N2/N3) | P2 |
| B-14 | Country Packs LATAM (NSE, anclas, legal, expertos) | P2 |
| B-15 | PostgreSQL multi-tenant y auditoría externa | P2 |

### 17.3 KPIs

| Familia | KPI | Meta inicial (a ajustar) |
|---|---|---|
| **Calidad metodológica** | Estudios con gate de calibración aprobado | ≥ 80% |
| | Informes con 0 bloqueos del validador al publicar | 100% |
| | Informes con firma de analista | 100% |
| **Fidelidad** | EMA de anclas | ≤ 6 pp |
| | Acierto direccional en *backtesting* | Publicar y mejorar trimestre a trimestre |
| | Diferencia sintético vs. real (N2/N3) en ranking de objeciones | Reducir por versión |
| **Diversidad** | Cumplimiento de umbrales §8.6 | 100% de estudios |
| **Negocio** | Conversión N0→N1, N1→N2 | Medir línea base |
| | Satisfacción (NPS de clientes reales) | Medir línea base |
| | Costo por estudio vs. precio | Margen objetivo definido |
| **Cumplimiento** | Incidentes de datos personales | 0 |
| | Tiempo de respuesta a solicitudes del titular | Dentro del plazo legal |

### 17.4 Riesgos del proyecto Prospéctica

| Riesgo | Prob. | Impacto | Mitigación |
|---|---|---|---|
| Que clientes tomen el estudio como verdad absoluta | Alta | Alto | Semáforo, ficha, plan de validación, lenguaje del §14.6, contrato |
| Que la competencia señale la falta de rigor | Media | Alto | Transparencia, *backtesting* público, validación real |
| Cambio regulatorio (IA, datos, encuestas) | Media | Medio–Alto | Tablero legal trimestral; diseño preventivo |
| Sesgo y estereotipos en agentes | Media | Alto | Auditoría semestral, expertos locales, panel espejo |
| Fuga de información de clientes | Baja–Media | Muy alto | Aislamiento, minimización, DPA, seguridad, retención limitada |
| Contaminación de *backtesting* (el modelo «sabe» el resultado) | Media | Medio | Casos posteriores al corte o privados; pruebas de memoria |
| Dependencia de proveedores de modelos | Media | Medio | Multi-modelo, abstracción, contratos |
| Costos de modelos y *scraping* | Media | Medio | Presupuestos por estudio, *caching*, modelos más pequeños donde sea seguro |
| Usos indebidos (electoral, engaño a inversionistas) | Baja–Media | Alto | Categorías excluidas, términos de uso, terminación |
| Escalar a otros países sin calidad local | Media | Alto | Reglas del Country Pack (§6.4) |

### 17.5 Decisiones abiertas para la dirección
1. Figura jurídica y país de operación de «Prospéctica Inc.».
2. Proveedores de modelos y su política de datos (y si alguno permite procesamiento en la región).
3. Nivel de oferta con **validación humana propia** (panel propio vs. aliado).
4. Qué casos usar para el primer *backtesting*.
5. Estrategia de precios y primeras cifras comerciales (a validar con clientes reales).
6. Política de publicación del tablero de desempeño.

---

# ANEXOS

## ANEXO A — CUESTIONARIO DE INTAKE (BRIEF DEL CLIENTE)

| # | Sección | Pregunta | Obligatoria |
|---|---|---|:-:|
| A1 | Identidad | Nombre del proyecto/empresa, país, ciudad base, etapa (idea / prototipo / en operación / escalando) | ● |
| A2 | Identidad | Persona de contacto y rol; ¿quién toma la decisión final? | ● |
| A3 | Problema | ¿Qué problema resuelve y para quién? (en 3 frases) | ● |
| A4 | Problema | ¿Cómo lo resuelve hoy la gente? ¿Qué alternativas usa, incluso informales? | ● |
| A5 | Solución | Descripción del producto/servicio y funciones principales | ● |
| A6 | Solución | Qué lo hace diferente; ventaja defendible | ○ |
| A7 | Modelo de negocio | **Mecanismo de ingreso** (tarifa fija, suscripción, comisión %, freemium, uso, éxito, mixto) | ● |
| A8 | Modelo de negocio | Precio(s) o rango(s) que piensa cobrar y por qué | ● |
| A9 | Modelo de negocio | Costos variables por unidad y costos fijos mensuales aproximados | ○ |
| A10 | Cliente | Cliente objetivo: edad, ciudad, estrato/ingreso, ocupación, o tamaño y sector (B2B) | ● |
| A11 | Cliente | ¿Quién paga y quién usa? | ● |
| A12 | Mercado | Ciudades o regiones prioritarias y por qué | ● |
| A13 | Mercado | Competidores conocidos y enlaces | ○ |
| A14 | Canales | Canales previstos de adquisición (orgánico, pauta, referidos, alianzas, ventas directas) y presupuesto | ○ |
| A15 | Canales | Medios de pago a aceptar (Nequi, Daviplata, PSE, tarjeta, efectivo/Efecty, transferencia) | ○ |
| A16 | Tracción | Usuarios, ingresos, pilotos o conversaciones con clientes existentes | ○ |
| A17 | Hipótesis | Las 3–5 creencias más críticas que, si fallan, matan el negocio | ● |
| A18 | Decisión | ¿Qué decisión tomará con este estudio (construir, invertir, lanzar, cambiar precio, pivotar, levantar capital)? | ● |
| A19 | Legal | Permisos o licencias que cree necesarios; reguladores involucrados | ○ |
| A20 | Documentos | Documento de negocio (PDF/MD/TXT), *pitch deck*, repos autorizados | ○ |
| A21 | Restricciones | Presupuesto de validación real; plazos; sectores o temas que no se pueden tocar | ○ |
| A22 | Consentimientos | Aviso de privacidad aceptado; confirmación de que no se cargarán datos personales innecesarios; autorización de repos; aceptación del carácter sintético | ● |

---

## ANEXO B — ESQUEMA DE LA FICHA DE PERSONA (CAMPOS)

| Bloque | Campo | Tipo | Notas |
|---|---|---|---|
| Identidad técnica | `agent_id`, `seed`, `model_family`, `engine_version`, `created_at` | string/int | Trazabilidad |
| Demografía | `edad`, `sexo`, `ciudad`, `barrio_tipo`, `estrato`, `ingreso_hogar_rango`, `ocupacion`, `informalidad`, `educacion`, `hogar_composicion`, `vivienda_tenencia` | enum/rango | Muestreo conjunto desde microdatos |
| Vida digital | `dispositivo`, `plan_datos`, `uso_whatsapp`, `uso_redes`, `compras_online`, `nivel_digital` | enum | MinTIC/DANE |
| Financiero | `bancarizacion`, `billeteras`, `medios_pago`, `deudas`, `ahorro`, `experiencia_estafa` | enum | Superfinanciera/Findex |
| Psicografía | `confianza_interpersonal`, `confianza_instituciones`, `aversion_riesgo`, `sensibilidad_precio`, `apertura_novedad`, `alfabetizacion_financiera`, `locus_control`, `rasgos_personalidad` | escala/enum | LAPOP/Latinobarómetro |
| Estilo | `registro`, `tratamiento`, `regionalismos_nivel`, `longitud_media`, `ritmo`, `emojis`, `ortografia_whatsapp`, `nota_voz_disfluencias` | enum | Distribución por región/perfil |
| Historia | `eventos_vida[]` (tipo, año, efecto), `experiencias_sector[]`, `relaciones_confianza[]` | lista | Grafo causal |
| Sesgos | `aquiescencia`, `deseabilidad_social`, `sesgo_hipotetico`, `extremo_central`, `fatiga_umbral`, `prob_inconsistencia`, `prob_no_respuesta` | float | Parámetros calibrables |
| Contexto de respuesta | `momento`, `dispositivo_actual`, `atencion`, `animo`, `tiempo_disponible` | enum | Muestreado por interacción |
| Red social | `vinculos[]` (tipo, fuerza), `influencia`, `susceptibilidad` | lista | Simulación social |
| Trazas | `interacciones[]` con respuesta, modelo, semilla, prompt_hash, timestamp | lista | Auditoría |

---

## ANEXO C — BANCO DE ANCLAS DE CALIBRACIÓN (PLANTILLA Y SEMILLA)

### C.1 Campos de cada ancla
`ancla_id` · `indicador` · `definición exacta` · `población de referencia` · `valor real` · `periodo` · `fuente` · `enlace` · `fecha de consulta` · `tolerancia (pp)` · `segmentos disponibles (ciudad, estrato, edad, sexo)` · `aplicable a sectores`.

### C.2 Anclas candidatas para Colombia (sin valores; se completan con la fuente vigente)

| Ancla | Fuente típica |
|---|---|
| % de adultos con producto financiero (cuenta, billetera) | Superfinanciera / Banca de las Oportunidades |
| % de adultos que usan billeteras digitales (Nequi, Daviplata) con frecuencia | Reportes de inclusión financiera, estudios de pagos |
| % de hogares con acceso a internet y a celular | DANE / MinTIC |
| % de usuarios de internet que usan WhatsApp a diario | Estudios de uso de redes (TGI, otros) |
| % de personas que compraron en línea en los últimos 12 meses | Cámara Colombiana de Comercio Electrónico, DANE |
| Confianza interpersonal («se puede confiar en la mayoría») | LAPOP / Latinobarómetro |
| Confianza en empresas privadas / bancos | LAPOP / Latinobarómetro |
| % de personas que fueron víctimas de estafa o fraude en el último año | DANE (convivencia y seguridad) |
| Informalidad laboral por ciudad | DANE (GEIH) |
| Ingreso medio del hogar por estrato y ciudad | DANE (ECV / GEIH) |
| % de hogares con vehículo / motocicleta | DANE (ECV), RUNT |
| % de hogares en arriendo vs. vivienda propia | DANE (ECV) |
| Penetración de seguros (autos, SOAT, vida) | Fasecolda |
| Tasa de siniestralidad vial por ciudad (si aplica) | ANSV / Mintransporte |
| Tamaño y composición de micro, pequeñas y medianas empresas | Confecámaras (RUES) |
| Uso de herramientas SaaS/IA en pymes (si existe estudio local) | Gremios y estudios sectoriales |

> **Regla:** un ancla sin fuente vigente (≤24 meses o la más reciente disponible) no cuenta para el gate.

---

## ANEXO D — REGLAS DEL VALIDADOR (V-01 A V-45)

| ID | Familia | Regla | Severidad |
|---|---|---|---|
| V-01 | Muestra | Las cuotas generadas coinciden con las cuotas declaradas dentro de tolerancia | BLOQUEO |
| V-02 | Muestra | Ninguna ciudad objetivo bajo el mínimo de celda; ninguna ciudad supera el tope declarado | BLOQUEO |
| V-03 | Métricas | Una sola definición de NPS; no coexisten «NPS» y «NPS medio» del mismo constructo | BLOQUEO |
| V-04 | Métricas | CSAT/CES solo se reportan si hay experiencia de uso | ADVERTENCIA |
| V-05 | Precios | Existe conciliación precio→mix→ingreso por unidad; la diferencia con el precio recomendado está explicada | BLOQUEO |
| V-06 | Precios | El modelo de cobro evaluado coincide con el modelo confirmado en el StudyContext | BLOQUEO |
| V-07 | Finanzas | Si CAC > margen de contribución de la primera compra, se muestra recurrencia/LTV que lo justifique | BLOQUEO |
| V-08 | Finanzas | Se reportan LTV, razón LTV/CAC y payback con rangos | ADVERTENCIA |
| V-09 | Finanzas | El punto de equilibrio es coherente con costos fijos y margen de contribución | BLOQUEO |
| V-10 | Finanzas | La caja acumulada mensual coincide con ingresos y costos de cada mes | BLOQUEO |
| V-11 | Finanzas | Monte Carlo con ≥ corridas mínimas; percentiles ordenados P10 ≤ P50 ≤ P90 | BLOQUEO |
| V-12 | Embudo | Ninguna etapa intermedia al 100% si hay agentes con objeciones en esa etapa | BLOQUEO |
| V-13 | Embudo | La conversión final es consistente con la intención ajustada por sesgo hipotético | ADVERTENCIA |
| V-14 | Embudo | Las etapas son no crecientes y suman correctamente | BLOQUEO |
| V-15 | Embudo | Las tasas por canal tienen rango y fuente o supuesto etiquetado | ADVERTENCIA |
| V-16 | Precios | La curva de Gabor-Granger es monótona o se documenta la corrección | ADVERTENCIA |
| V-17 | Precios | Van Westendorp: orden coherente de puntos (PMC ≤ OPP ≤ IDP ≤ PME) o se explica la anomalía | ADVERTENCIA |
| V-18 | Precios | Se presentan intención cruda **y** ajustada | ADVERTENCIA |
| V-19 | Precios | El precio recomendado está dentro del rango de competidores o se justifica | ADVERTENCIA |
| V-20 | Texto | Ninguna apertura de 3 palabras supera el umbral de repetición | BLOQUEO |
| V-21 | Texto | La fricción por canal no es idéntica en más de 2 canales ni usa valores «redondos» repetidos | BLOQUEO |
| V-22 | Texto | Jerga regional dentro del tope | ADVERTENCIA |
| V-23 | Texto | Distribución de longitudes de mensaje comparable a datos reales de referencia | INFO |
| V-24 | Texto | Diversidad semántica dentro de umbral | ADVERTENCIA |
| V-25 | Sesgo | Complacencia: intención alta sin objeciones por encima del umbral | ADVERTENCIA (baja un grado) |
| V-26 | Calibración | Gate de calibración ejecutado | BLOQUEO |
| V-27 | Calibración | Si el gate no aprobó, el informe está rotulado nivel C y no emite «AVANZAR» | BLOQUEO |
| V-28 | Calibración | ≥15 anclas, de las cuales ≥5 del sector o geografía | BLOQUEO |
| V-29 | Calibración | Cada ancla con fuente y fecha vigente | BLOQUEO |
| V-30 | Réplicas | CV entre réplicas de métricas clave dentro de umbral | ADVERTENCIA (baja un grado) |
| V-31 | Datos reales | Si hay datos reales, se muestran lado a lado y prevalecen | BLOQUEO |
| V-32 | Evidencia | Cada cifra y afirmación lleva etiqueta de evidencia | BLOQUEO |
| V-33 | Fuentes | Mínimo de fuentes secundarias verificadas | BLOQUEO |
| V-34 | Fuentes | Ningún dato supera la antigüedad máxima sin justificación | ADVERTENCIA |
| V-35 | Fuentes | Toda cifra factual referencia un registro del Evidence Ledger | BLOQUEO |
| V-36 | Fuentes | Contradicciones entre fuentes declaradas, no promediadas en silencio | ADVERTENCIA |
| V-37 | Mercado | TAM top-down y bottom-up dentro de 3× o brecha explicada | ADVERTENCIA |
| V-38 | Reproducibilidad | El hash del bundle coincide con el del informe | BLOQUEO |
| V-39 | Reproducibilidad | Versiones, modelos, prompts y semillas registrados | BLOQUEO |
| V-40 | Lenguaje | Ausencia de lenguaje prohibido (garantías, «100%», «predice», «margen de error» en sintéticos, ESOMAR/ISO como cumplimiento) | BLOQUEO |
| V-41 | Transparencia | Ficha de Transparencia Sintética completa | BLOQUEO |
| V-42 | Exclusiones | No se detectan categorías excluidas (§14.7) | BLOQUEO |
| V-43 | Privacidad | Escaneo de datos personales: sin datos de personas reales en agentes ni entregables | BLOQUEO |
| V-44 | Legal | El capítulo legal incluye fecha de verificación y fuente por cada norma | ADVERTENCIA |
| V-45 | Gobernanza | Firma del analista presente y fechada | BLOQUEO |

---

## ANEXO E — CHECKLIST DE CALIDAD PRE-ENTREGA

**Contenido**
- [ ] Brief confirmado y hipótesis numeradas.
- [ ] TAM/SAM/SOM top-down y bottom-up con fuentes.
- [ ] Competencia con ≥8 alternativas (incluye «no hacer nada»).
- [ ] Modelo de cobro correcto y precios con corredor.
- [ ] Embudo con caída realista y CAC por canal.
- [ ] Economía unitaria, Monte Carlo y puntos de quiebre.
- [ ] Riesgos y marco legal del negocio del cliente.
- [ ] Veredicto con condiciones y qué lo cambiaría.
- [ ] Plan de validación real con umbrales.

**Rigor**
- [ ] Gate de calibración aprobado o informe en nivel C.
- [ ] Etiquetas de evidencia en todas las cifras.
- [ ] Validador sin bloqueos; advertencias explicadas.
- [ ] Réplicas y estabilidad reportadas.
- [ ] Lectura humana de ≥30 respuestas; sin estereotipos ni repeticiones.

**Legal y ética**
- [ ] Sin lenguaje prohibido (§14.6).
- [ ] Ficha de transparencia completa.
- [ ] Sin datos personales; sin categorías excluidas.
- [ ] Firma del analista.

**Entrega**
- [ ] PDF, PPTX, XLSX y ZIP generados y probados.
- [ ] Sesión de entrega agendada; política de errata comunicada.

---

## ANEXO F — TEXTOS Y CLÁUSULAS MODELO (PARA REVISIÓN DE UN ABOGADO)

**F.1 Aviso de naturaleza sintética (portada y pie de cada página del informe)**
> «Este documento es el resultado de una simulación con agentes sintéticos calibrados con fuentes públicas. **No es una encuesta a personas reales** ni permite inferencias estadísticas sobre la población. Sirve para generar hipótesis, priorizar riesgos y diseñar una validación real. Las decisiones de inversión o lanzamiento deben apoyarse además en evidencia obtenida de personas reales.»

**F.2 Cláusula de alcance y exclusión de garantías**
> «El Servicio consiste en un estudio de pre-validación basado en simulación con agentes sintéticos y en investigación de fuentes públicas. Prospéctica no garantiza resultados comerciales, niveles de demanda, rentabilidad ni obtención de financiación. El Cliente reconoce que el Informe contiene estimaciones con grados de confianza indicados y que debe validarlas con evidencia real antes de decisiones de alto impacto.»

**F.3 Cláusula de confidencialidad y no entrenamiento**
> «Prospéctica tratará como confidencial la información, documentos y repositorios del Cliente, los usará solo para prestar el Servicio y **no los utilizará para entrenar ni afinar modelos de inteligencia artificial** propios ni de terceros, ni los compartirá con otros clientes. Los proveedores de modelos serán contratados bajo condiciones que prohíban el uso de los datos para entrenamiento.»

**F.4 Cláusula de datos personales (encargo)**
> «En la medida en que Prospéctica trate datos personales por cuenta del Cliente, actuará como encargado del tratamiento, solo bajo sus instrucciones, con medidas de seguridad adecuadas, sin transferirlos a terceros ni al exterior salvo en las condiciones legales y contractuales aplicables, y los eliminará o devolverá al terminar el Servicio.»

**F.5 Cláusula de propiedad intelectual**
> «El Cliente conserva la titularidad de su información. Prospéctica conserva la titularidad de su software, metodologías, bancos de anclas y herramientas. Prospéctica concede al Cliente una licencia no exclusiva, intransferible y por el plazo acordado para usar el Informe con fines internos y de presentación a inversionistas, indicando su naturaleza sintética.»

**F.6 Cláusula de uso permitido y exclusiones**
> «El Cliente no usará el Servicio para estudios electorales o de opinión política, para engañar a terceros sobre el origen sintético de los resultados, ni para decisiones individuales sobre crédito, empleo o seguros. Prospéctica podrá suspender o terminar el Servicio ante usos indebidos.»

**F.7 Cláusula de correcciones**
> «Si el Informe contiene un error atribuible a Prospéctica, esta lo corregirá y, cuando corresponda, volverá a ejecutar el estudio sin costo adicional dentro del plazo acordado.»

**F.8 Consentimiento para panelistas reales (resumen)**
> «Participo voluntariamente. Entiendo para qué se usarán mis respuestas, quién es el responsable, que puedo retirarme y pedir eliminación de mis datos, que mis respuestas se anonimizarán y que no se me pedirán datos sensibles. Mayor de 18 años.»

**F.9 Aviso de privacidad (esquema)**
Responsable · finalidades · datos recolectados · derechos del titular (conocer, actualizar, rectificar, suprimir, revocar, quejarse ante la SIC) · canal de atención · política de tratamiento · transferencias internacionales · conservación.

---

## ANEXO G — PLANTILLAS DE PROMPTS BASE

### G.1 Agente-persona (una llamada por agente)
```
Eres {nombre_ficticio}, una persona sintética que vive en {ciudad}, Colombia. NO eres un asistente.
Responde como lo haría esta persona, con sus limitaciones, su presupuesto, su historia y su estilo.
FICHA: {ficha_json}
CONTEXTO AHORA: {contexto_respuesta}
REGLAS:
- No inventes datos que contradigan tu ficha. Si no sabes algo, dilo con tus propias palabras.
- No seas complaciente: si algo no te convence, dilo. Tu desacuerdo base es {desacuerdo}.
- Usa tu estilo ({registro}, {tratamiento}); regionalismos solo si encajan, máximo 1–2 y sin forzarlos.
- No empieces tus respuestas con muletillas repetidas; varía como lo haría una persona real.
- Responde con la longitud típica de tu perfil ({longitud_media}).
- Aplica tus sesgos activos de forma natural: {sesgos}.
ESTÍMULO: {pregunta_o_situacion}
```

### G.2 Moderador sintético (entrevistas y grupos)
```
Eres un moderador de investigación cualitativa. Sigue la guía {guion}. Sé neutral, no induzcas respuestas,
profundiza con «¿por qué?» y «cuéntame de la última vez que…», gestiona a quien domina y a quien calla,
registra objeciones textuales y cierra con resumen verificable. No opines sobre el producto.
```

### G.3 Investigador secundario (cite-or-drop)
```
Tarea: reunir hechos verificables sobre {tema} en {país}. Usa solo fuentes consultadas en esta sesión.
Para CADA dato entrega: valor, unidad, periodo, fuente, enlace, fecha de consulta y confiabilidad (1–5).
Si no hay dato confiable, escribe «sin dato confiable» y propone cómo obtenerlo. No completes con memoria.
Si dos fuentes difieren, muéstralas ambas con su método. No uses datos de otros países como si fueran locales.
```

### G.4 Analista-redactor (solo cifras del bundle)
```
Redacta el capítulo {n} usando EXCLUSIVAMENTE las cifras del archivo analytics_bundle.json y los registros
del Evidence Ledger adjuntos. No calcules ni inventes cifras. Etiqueta cada cifra con su tipo de evidencia.
No uses lenguaje de garantía, precisión estadística ni «representativo». Declara limitaciones específicas.
```

### G.5 Agente crítico / abogado del diablo
```
Revisa el informe como un inversionista escéptico. Lista: (1) las 5 afirmaciones más débiles y por qué,
(2) contradicciones internas, (3) hallazgos «demasiado buenos» y señales de complacencia, (4) qué evidencia
real cambiaría el veredicto, (5) riesgos legales o de lenguaje. Responde con referencias a capítulos y cifras.
```

---

## ANEXO H — FUENTES Y REFERENCIAS CONSULTADAS PARA ESTE DOCUMENTO

> Verificar y actualizar antes de usar. Consultadas el 26 de noviembre de 2026.

**Práctica profesional de estudios en Colombia**
- Declaración de aplicabilidad de Millward Brown Colombia / Kantar (NSE según reglas de la Secretaría Distrital de Planeación): https://www.kantar.com/declaracion-de-aplicabilidad-millward-brown-colombia-sas
- Ficha técnica Invamer Colombia Opina (muestreo probabilístico por etapas, 3.800 encuestas en 149 municipios): https://www.noticiascaracol.com/politica/elecciones-colombia/resultados-encuesta-invamer-intencion-de-voto-primera-vuelta-presidencial-rg10
- Ficha técnica Yanha (cumplimiento declarado de ISO 20252:2019 y Ley 2494 de 2025): https://www.valoraanalitik.com/wp-content/uploads/2026/02/Encuesta_Yanha_As_SA_260212.pdf
- Ficha técnica TGI Colombia (Kantar IBOPE Media): https://kantaribopemedia.com/colombia/wp-content/uploads/sites/6/2025/08/MED-CO-FO-TGI-0033-–-V.7-Ficha-Tecnica-del-Estudio-TGI-2025R1-.pdf
- Controversia metodológica y actuación del CNE sobre Invamer: https://www.semana.com/nacion/articulo/las-dudas-frente-a-la-metodologia-utilizada-en-la-encuesta-de-invamer-que-muestra-imbatible-a-ivan-cepeda/202640/ · https://www.minuto30.com/investigacion-cne-invamer-encuestas/1706991/
- Ficha de encuesta Datum (Perú, nivel socioeconómico APEIM): https://datum.com.pe/new_web_files/files/pdf/Encuesta DATUM - Diciembre 2025 - Informe Técnico_251218122123.pdf

**Datos sintéticos en investigación de mercados**
- Resumen de la guía de ESOMAR «20 Questions to Help Buyers of AI-Based Services» y enfoque de filtro, no sustituto: https://www.renascence.io/ae/en/trends/synthetic-customer-research
- Límites y diseño de métodos mixtos (ESOMAR: encuestados totalmente sintéticos como nivel de mayor riesgo): https://neuroflash.com/blog/validity/limitations-synthetic-market-research/
- Datos sintéticos: promesas y riesgos (Dynata): https://www.dynata.com/why-dynata/resources/blog/synthetic-data-in-market-research-promise-pitfalls-and-how-to-use-it-responsibly/
- Documento sobre fundamentos y validación contra resultados de mercado (Greenbook): https://greenbook.org/insights/focus-on-apac/synthetic-data-a-white-paper-on-fundamentals
- Synthetic Data Standard (guía de seis tipos y programa de auditoría, 4 de nov. de 2026): https://www.mrweb.com/drno/news40566.htm
- Estudio académico sobre límites de datos sociales sintéticos con LLM: https://arxiv.org/pdf/2510.19952

**Marco legal colombiano**
- Circular Externa 002 de 2024 (SIC), datos personales en sistemas de IA: https://sedeelectronica.sic.gov.co/sites/default/files/normativa/Circular%20Externa%20No.%20002%20del%2021%20de%20agosto%20de%202024.pdf
- Resumen de la Circular 002/2024 (Cuatrecasas): https://www.cuatrecasas.com/es/spain/tecnologia-medios-digitales/art/guia-uso-responsable-ia-datos-personales-colombia
- Ley 2494 de 2025 (encuestas): https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=263537
- Sentencia C-167 de 2026 (Corte Constitucional sobre la Ley 2494): https://www.corteconstitucional.gov.co/relatoria/2026/C-167-26.htm
- Proyecto de Ley 025 de 2026 Cámara (IA), ponencia primer debate: https://www.redjurista.com/Compilaciones2018/gacetasCongreso/2026/gc_1445_2026.pdf
- Análisis sobre el hundimiento del proyecto anterior de IA: https://razonpublica.com/pagara-colombia-el-precio-de-no-tener-una-ley-para-la-inteligencia-artificial/
- Fuentes oficiales a consultar directamente: DANE, MinTIC, Superfinanciera, SIC, Fasecolda, Confecámaras, DIAN, Banco de la República, Mintransporte/ANSV.

---

## ANEXO I — PLANTILLA DE COUNTRY PACK

| Bloque | Contenido requerido | Responsable | Criterio de aceptación |
|---|---|---|---|
| 1. Territorio | Divisiones oficiales, ciudades objetivo, regiones/arquetipos | Experto local | Códigos oficiales verificados |
| 2. Demografía | Microdatos o tablas oficiales, distribución por NSE, edad, sexo | Datos | Marginales reproducidos |
| 3. NSE | Definición local, mapeo a ingreso | Experto + datos | Documentado y validado |
| 4. Vida digital y financiera | Conectividad, redes, pagos, bancarización | Datos | Anclas incluidas |
| 5. Cultura y lenguaje | Corpus, registros, tratamientos, regionalismos y sus topes | Experto local | Revisión anti-estereotipos |
| 6. Anclas | ≥40 anclas con fuente y fecha | Metodología | Gate ejecutado en un piloto |
| 7. Legal | Datos personales, consumidor, publicidad, encuestas/opinión, IA, tributario | Abogado local | Informe de revisión firmado |
| 8. Competencia y precios | Benchmarks locales | Investigación | Fuentes citadas |
| 9. Moneda y calendario | Moneda, inflación, estacionalidad, festivos, impuestos al consumo | Finanzas | Verificado |
| 10. Validación | 3–5 casos de *backtesting* local | Metodología | Métricas publicadas |

---

## ANEXO J — GLOSARIO

| Término | Definición |
|---|---|
| **Agente sintético** | Entidad simulada por IA con rasgos, historia y estilo, que responde como una persona hipotética |
| **Ancla de calibración** | Indicador con valor real conocido usado para medir qué tanto se parece la población sintética a la real |
| **Backtesting** | Comparar predicciones del motor con resultados reales de casos pasados |
| **Evidence Ledger** | Registro de evidencias con fuente, fecha, hash y uso |
| **Gate de calibración** | Condición que debe cumplirse para que los hallazgos sintéticos alcancen cierto grado de confianza |
| **JTBD** | *Jobs to be done*: el «trabajo» que el cliente contrata al producto |
| **NSE** | Nivel socioeconómico; en Colombia se usa el estrato (clasificación de vivienda) y el ingreso del hogar |
| **NPS / CSAT / CES** | Indicadores de recomendación, satisfacción y esfuerzo |
| **Persona Engine** | Motor de generación de agentes por capas |
| **Take rate** | Porcentaje que la plataforma retiene sobre una transacción |
| **TAM / SAM / SOM** | Mercado total, alcanzable y obtenible |
| **Monte Carlo** | Simulación repetida con parámetros aleatorios para estimar distribuciones de resultados |
| **Semáforo de confianza** | Grado A–D asignado a cada hallazgo |
| **Sesgo hipotético** | Diferencia entre lo que la gente dice que haría y lo que hace |

---

## ANEXO K — PLANTILLA DEL PLAN DE VALIDACIÓN REAL (CAPÍTULO 17)

| Hipótesis | Experimento | Muestra / tamaño | Métrica | **Umbral AVANZAR** | **Umbral AJUSTAR** | **Umbral DETENER** | Plazo | Costo estimado |
|---|---|---|---|---|---|---|---|---|
| H1 El problema duele | 15–30 entrevistas a clientes objetivo | 15–30 | % que describe el problema sin inducción | [definir antes] | [definir] | [definir] | Sem. 1–3 | [..] |
| H2 Pagarían el precio X | Landing + preventa / lista de espera con pago simbólico | [n por tamaño mínimo] | Conversión a pago | [definir] | [definir] | [definir] | Sem. 3–6 | [..] |
| H3 El canal Y funciona | Campaña piloto con presupuesto mínimo | [n] | CPL y conversión por etapa | [definir] | [definir] | [definir] | Sem. 4–8 | [..] |
| H4 Confianza (p. ej., NIT, términos, medios de pago) | Prueba A/B de landing y flujo de pago | [n] | Abandono en pago | [definir] | [definir] | [definir] | Sem. 4–8 | [..] |
| H5 Unit economics | Cohorte piloto | [n] | MC, CAC, retención | [definir] | [definir] | [definir] | Sem. 8–12 | [..] |

**Reglas:** (1) umbrales **fijados antes** de ver resultados; (2) tamaños de muestra justificados por la precisión necesaria en la decisión; (3) se registra el resultado y se **recalibra el motor**; (4) las discrepancias con el estudio sintético se analizan en un informe comparativo.

---

*Fin del documento. Versión 3.0 — propuesta para implementación, sujeta a revisión legal y técnica.*
