# Reauditoría Técnica — Fase 6 (Prospéctica V3)

**Fecha:** 2026-12-01 / 2026-12-02 UTC  
**Rama:** `main`  
**Commit de código y pruebas auditado:** `91c9a3c` (construido sobre la línea base `2d1887f` mediante los commits `399207f`, `5a157ee`, `91c9a3c`)  
**Caso de regresión principal:** Estudio COFRE (`sim_3aa3263fbedd`, `report_a72fd1347075`)

---

## 1. Resumen Ejecutivo y Veredicto

La reparación integral por fases (Fases 0 a 6) corrigió las fallas estructurales de **integridad de datos, consistencia financiera, validación bloqueante, trazabilidad epistemológica y regresión automatizada** del generador de informes de Prospéctica V3:

- El sistema **ya no permite que un informe con contradicciones pase como publicable ni silenciosamente imprima `n=0` / `COP 0` / `déficit 0.0%`**.
- El caso de regresión COFRE congelado (`FREEZE-COFRE-20261201-sim_3aa3263fbedd`) fue regenerado y validado con PyMuPDF y convertido en un **fixture hermético ejecutable en CI** (`backend/tests/fixtures/cofre_regression_snapshot.json`), donde el validador (`V-01..V-52`) bloquea explícitamente las contradicciones originales (`status=BLOCKED`, `can_publish=False`).
- Aunque la confiabilidad y honestidad del generador están reparadas y verificadas, **el producto completo todavía conserva limitaciones pendientes de evidencia empírica y alcance operativo** (Sección 6) que no deben ocultarse ni declararse resueltas.

---

## 2. Resultados Reales de la Suite Completa (Regla 18)

Todas las ejecuciones siguientes se realizaron tras el último cambio de código (`91c9a3c`):

| Suite | Comando ejecutado | Resultado exacto | Duración | Estado |
| :--- | :--- | :--- | :--- | :--- |
| **Backend CI (hermética)** | `uv run pytest -m "not local_data" --tb=short -q` | **345 passed, 26 deselected, 0 failed** | 351.42 s | PASS |
| **Backend Fase 6 (nueva)** | `uv run pytest tests/test_phase6_unit_integration_regression.py -v --tb=short` | **7 passed, 0 failed** | 4.25 s | PASS |
| **Backend `local_data`** | `uv run pytest -m local_data --tb=short -q` | **4 passed, 22 failed, 345 deselected** | 75.86 s | PARCIAL (ver §2.1) |
| **Frontend unitario** | `npm test` (`vitest run`) | **7 archivos, 13 tests passed, 0 failed** | 4.11 s | PASS |
| **Frontend compilación** | `npm run build` (`vite build`) | Compilación limpia (`dist/` generado) | 24.24 s | PASS |

### 2.1 Desglose honesto de los fallos en `pytest -m local_data` (22 failed / 4 passed)

Los 26 tests marcados como `local_data` están excluidos del flujo de CI porque dependen de archivos binarios o carpetas históricas en `backend/uploads/` (directorio ignorado por Git):

- **4 pruebas pasaron:** `test_live_llm_smoke_10_profiles_under_60s`, `test_channels_api_legacy_sim_345b78a4490f`, `test_live_llm_survey_smoke_n30_under_180s`, `test_analytics_bundle_legacy_sim_345b78a4490f`.
- **22 pruebas fallaron** exclusivamente por ausencia local en `backend/uploads/` de artefactos históricos ya depurados:
  - 14 pruebas en `tests/e2e_prospectica/` (`test_tier1_features.py`, `test_tier3_combinations.py`, `test_tier4_scenarios.py`): `AssertionError: Missing COFRE reference PDF: ...\backend\uploads\projects\proj_9972d0d47dbc\files\d5165656.pdf`.
  - 2 pruebas en `tests/test_phase0_multimodal_extractor.py`: ausencia de `proj_047fbadfa161/files/da66e131.pdf` y `fe5cd7ba.pdf`.
  - 6 pruebas históricas (`test_phase0_regression_legacy.py`, `test_phase2_profiles.py`, `test_phase5_orkas_swarm.py`, `test_phase5_report_12ch.py`, `test_phase6_e2e_prospectica.py`): HTTP `404` / `profiles_count == 0` / `FileNotFoundError` por ausencia de `proj_047fbadfa161`, `sim_345b78a4490f` y `report_6d4a2701feb3`.
- Para eliminar esta ceguera en CI sin depender de archivos efímeros locales, Fase 6 incorporó el fixture hermético `backend/tests/fixtures/cofre_regression_snapshot.json` y la integración E2E SQLite -> PDF en `backend/tests/test_phase6_unit_integration_regression.py`.

### 2.2 Pruebas heredadas actualizadas con autorización explícita

Se actualizaron 10 aserciones heredadas de suites previas que reflejaban contratos anteriores a Fases 1–3, manteniendo intacto el rigor de validación:
1. **7 pruebas de nombre de archivo de descarga** (`test_tier1_features.py`, `test_tier2_boundaries.py`, `test_tier4_scenarios.py`): ahora verifican el sufijo `_BORRADOR_BLOQUEADO.md` cuando `validation_report.can_publish` es `False` y `.md` cuando es `True`.
2. **`test_tier3_combinations.py` (`test_t3_15`)**: verifica cobertura cualitativa real `0.0 < corpus_coverage_pct <= 100.0` y conciliación exacta `total_texts_indexed + excluded_records == reference_total_records` en lugar de `== 100.0` fijo.
3. **`test_v3_fase_b_acceptance.py`**: actualiza `sec["verified_sources_count"] = len(sec["evidence_ledger"])` al simular fuentes verificadas para cumplir `V-50`.
4. **`test_v3_phase0.py`**: actualiza el conteo total de reglas de `46` a `52` tras la incorporación de `V-47..V-52`.

---

## 3. Verificación del Caso de Regresión COFRE (Antes vs. Después)

| Dimensión | Antes (paquete congelado `FREEZE-COFRE-20261201`) | Después (Fases 1–6 en `91c9a3c`) |
| :--- | :--- | :--- |
| **Conciliación de muestra** | Cap 06 imprimía `([0.0%, 0.0%], n=0)` pese a existir 68 encuestas | `surveys=68/72` (`4` excluidas con motivo), Wilson `n=68`, `0` menciones de `n=0` |
| **Cobertura cualitativa** | Marcaba `100.0%` sin denominador verificable | Definición formal de unidad textual y cálculo real por tabla |
| **Escenarios y Monte Carlo** | Ruta paralela divergía en ingresos (`conservador` `111.2M` > `base` `31.4M`) y Cap 04/11 mostraban `COP 0` | Escenarios extraídos de `run_index` único en `(5000, 24)`, `0.00 COP` de deriva; Cap 04/11/12/13 conciliados |
| **Probabilidad de déficit** | Reporte imprimía `déficit 0.0%` con `prob_negative_ending_cash = 1.0` | Imprime `100.0%` exacto (`prob_negative_cash == prob_negative_ending_cash`) |
| **Validación y exportación** | 46 reglas; no bloqueaba inconsistencias financieras/estadísticas ni marcaba el exportado | **52 reglas** (`V-47..V-52`); COFRE queda `BLOCKED` (9 bloqueos), con sufijo `_BORRADOR_BLOQUEADO` y banner rojo en UI |
| **Trazabilidad epistemológica** | `git_commit="unknown"`, texto truncado `"... en"`, glifo roto `■` en PDF | `_resolve_git_commit()` resuelve commit real (`91c9a3c`), leyenda `[OBSERVADO]/[ESTIMADO]/[ASUMIDO]/[SIMULADO]`, sin truncamientos |

---

## 4. Verificación del Artefacto Desplegado vs. Código Auditado

- **Backend en ejecución (`http://127.0.0.1:5001`):**
  - `GET /health` -> `200 {"service":"Prospéctica Inc. Backend","status":"ok"}`
  - `GET /api/version` -> `200 {"build_hash":"abe85dcc9f05","engine_version":"Prospéctica-V3.1-91c9a3c","git_commit":"91c9a3c","status":"ok"}`
- **Resolución de versión en informes (`ReportBuilderV3._resolve_git_commit()`):** devuelve `"91c9a3c"` y queda estampado en `manifest.json["provenance_metadata"]["git_commit"]` y en el PDF exportado.
- Se corrigió el defecto por el cual `/api/version` devolvía `"unknown"` en entornos Windows sin `git.exe` en el `PATH`, unificándolo con `_resolve_git_commit()`.

---

## 5. Cambios en Esta Fase 6

- `backend/app/__init__.py`: `api_version()` reutiliza `_resolve_git_commit()` para identificar con certeza la versión desplegada.
- `backend/app/services/validators.py`: blindaje `isinstance(..., dict)` al leer `business_model_template` / `business_model` cuando este último viene como string (`"B2C"`).
- `backend/tests/fixtures/cofre_regression_snapshot.json`: fixture hermético derivado exclusivamente de los artefactos congelados reales de COFRE.
- `backend/tests/test_phase6_unit_integration_regression.py`: 7 pruebas nuevas (estadística, finanzas, integración E2E SQLite->PDF, regresión hermética COFRE y `/api/version`).
- `.gitignore`: exclusión de `frozen_runs/` para evitar subir SQLite/PDFs locales pesados al repositorio.

---

## 6. Limitaciones Pendientes y Alcance Honesto

Las siguientes capacidades continúan **pendientes / fuera del alcance de esta reparación del generador** y requieren trabajo posterior dedicado antes de presentar la plataforma como validación empírica de producción:

1. **Validación empírica real en modo `llm_agent`:** En el caso COFRE el gate de calibración permanece en `NO APROBADO` (7 de 16 anclas fuera de tolerancia, brechas hasta `38.75 pp`). Falta ejecutar y aprobar hold-out real con el motor LLM conectado y trazado (`prompt_hash` real).
2. **Backtesting empírico (`>= 10` casos):** El módulo mantiene `DEFAULT_BACKTEST_CASES = []` y devuelve `sin_casos_verificados` (no hay datos reales históricos curados por humano todavía).
3. **Microdatos oficiales y cobertura regional:** Reemplazo progresivo de distribuciones paramétricas por microdatos DANE y creación de *country packs* para otros mercados LATAM (`mx`, `pe`, `cl`) además de Colombia (`co`).
4. **Operación empresarial multiusuario:** Pendientes RBAC, aislamiento multi-tenant estricto y MFA.
5. **Dependencia de `uploads/` en 22 pruebas `local_data`:** Queda documentada como limitación de datos históricos locales no versionados; las pruebas de CI herméticas cubren ya los flujos equivalentes sin requerir `backend/uploads/`.
