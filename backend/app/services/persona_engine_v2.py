"""Motor de Personas Sintéticas V2 (Esquema 7 Capas, MicrodataSampler GEIH/ECV, Imperfecciones Humanas y Estilo)."""

from __future__ import annotations

import csv
import hashlib
import random
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional

from .demographic_sampler import DemographicAllocation, DemographicSampler

MODEL_FAMILIES: List[str] = ["nvidia_nemotron", "minimax", "freellm_router"]

# Distribución etaria urbana adulta Colombia (DANE CNPV/proyecciones 18-80 años)
URBAN_AGE_BANDS: List[tuple[tuple[int, int], float]] = [
    ((18, 25), 0.20),
    ((26, 39), 0.34),
    ((40, 54), 0.27),
    ((55, 62), 0.11),
    ((63, 78), 0.08),
]

REGIONAL_OPENINGS: Dict[str, List[str]] = {
    "Andina": [
        "En Bogotá la verdad uno mira primero",
        "Acá en el día a día nos toca comparar",
        "Si le soy sincero, antes de pagar prefiero",
        "Por experiencia en la ciudad le digo que",
        "Pues mire, con tantos cobros ocultos uno",
        "A mí me interesa pero siempre reviso",
        "Desde mi trabajo veo que el problema es",
        "Honestamente, si no muestran respaldo claro",
        "Para uno que maneja gastos apretados",
        "Lo que más pesa en mi decisión es",
    ],
    "Caribe": [
        "Acá en la costa uno pregunta primero quién",
        "Oye, si el trámite es rápido por WhatsApp",
        "La verdad es que en Barranquilla la gente",
        "No te voy a mentir, si toca pagar por adelantado",
        "Con el calor y las vueltas uno prefiere",
        "Si tiene buen respaldo y precio justo",
        "Aquí todo se mueve por recomendación de",
        "Me llama la atención pero quiero ver",
    ],
    "Pacífico": [
        "En Cali uno valora que le hablen claro",
        "Vea, si me ahorra tiempo y filas yo",
        "Por mi barrio primero miramos si algún vecino",
        "La desconfianza viene cuando cobran antes de",
        "Para el negocio familiar nos serviría si",
        "De entrada suena bien, aunque me genera duda",
    ],
    "Antioquia": [
        "Pues hombre, en Medellín si da rentabilidad",
        "Vea pues, yo hago cuentas primero de cuánto",
        "Aquí el que no muestra números claros no",
        "Si me garantiza cumplimiento y buen servicio",
        "A nosotros los comerciantes nos importa mucho",
        "De una le digo que por ese valor lo pienso",
    ],
    "Orinoquía": [
        "Por acá en el llano valoramos que funcione",
        "A veces la señal falla, entonces necesito",
        "Si se puede resolver directo sin tanta vuelta",
        "Con que cumplan lo prometido y den soporte",
    ],
    "Amazonía": [
        "En esta zona todo llega más caro, así que",
        "Lo clave aquí es que no exijan trámites",
        "Si funciona bien con datos móviles básicos",
    ],
}

HUMAN_IMPERFECTIONS: List[str] = [
    "contradiccion_precio_calidad",
    "fatiga_onboarding",
    "escepticismo_inicial_costo",
    "apego_canal_tradicional",
    "decision_postergada_fin_de_mes",
    "influencia_familiar_externa",
]


class MicrodataSampler:
    """Cargador y muestreador conjunto sobre microdatos GEIH/ECV con degradación explícita si faltan."""

    def __init__(
        self,
        geih_path: Optional[Path] = None,
        ecv_path: Optional[Path] = None,
        country_code: str = "co",
    ):
        self.country_code = (country_code or "co").strip().lower()
        default_dir = Path(__file__).resolve().parents[2] / "country_packs" / self.country_code / "microdata"
        self.geih_path = Path(geih_path) if geih_path else (default_dir / "geih.csv")
        self.ecv_path = Path(ecv_path) if ecv_path else (default_dir / "ecv.csv")
        self._records: List[Dict[str, Any]] = []
        self._load_available()

    def _load_available(self) -> None:
        for fpath in (self.geih_path, self.ecv_path):
            if fpath and fpath.exists() and fpath.is_file():
                try:
                    if fpath.suffix.lower() == ".csv":
                        with fpath.open("r", encoding="utf-8") as fh:
                            for row in csv.DictReader(fh):
                                if row:
                                    self._records.append(dict(row))
                    elif fpath.suffix.lower() == ".parquet":
                        import pandas as pd  # type: ignore

                        df = pd.read_parquet(fpath)
                        self._records.extend(df.to_dict(orient="records"))
                except Exception:
                    continue

    @property
    def microdata_available(self) -> bool:
        return len(self._records) > 0

    @property
    def confidence_ceiling(self) -> str:
        # Maestro §8 / R-09: sin microdatos reales GEIH/ECV, el techo máximo es nivel C
        return "A" if self.microdata_available else "C"

    @property
    def status_label(self) -> str:
        return "microdatos_cargados" if self.microdata_available else "sin_microdatos"

    def sample_joint(
        self,
        n: int,
        city_divipola: Optional[str] = None,
        target_strata: Optional[List[str]] = None,
        seed: int = 42,
    ) -> List[Dict[str, Any]]:
        """Muestrea conjuntamente N registros ponderados por `expansion_weight`."""
        if n <= 0 or not self._records:
            return []
        pool = list(self._records)
        if city_divipola:
            filtered = [r for r in pool if str(r.get("city_divipola") or "").strip() == str(city_divipola).strip()]
            if filtered:
                pool = filtered
        if target_strata:
            wanted = {str(s).strip().upper() for s in target_strata}
            filtered_s = [r for r in pool if str(r.get("stratum_code") or "").strip().upper() in wanted]
            if filtered_s:
                pool = filtered_s
        weights = [max(0.01, float(r.get("expansion_weight") or 1.0)) for r in pool]
        rng = random.Random(seed)
        return [dict(item) for item in rng.choices(pool, weights=weights, k=n)]


class PersonaEngineV2:
    """Genera personas sintéticas de 7 capas con marginales alineados y sin MBTI."""

    def __init__(
        self,
        country_code: str = "co",
        geih_path: Optional[Path] = None,
        ecv_path: Optional[Path] = None,
    ):
        self.country_code = (country_code or "co").strip().lower()
        self.sampler = DemographicSampler(country_code=self.country_code)
        self.microdata = MicrodataSampler(
            geih_path=geih_path,
            ecv_path=ecv_path,
            country_code=self.country_code,
        )

    @staticmethod
    def _balanced_gender_pool(count: int, rng: random.Random) -> List[str]:
        n_female = count // 2
        pool = ["female"] * n_female + ["male"] * (count - n_female)
        rng.shuffle(pool)
        return pool

    @staticmethod
    def _balanced_age_pool(count: int, rng: random.Random) -> List[int]:
        ages: List[int] = []
        for (low, high), weight in URBAN_AGE_BANDS:
            qty = max(1 if count >= 10 else 0, int(round(count * weight)))
            for _ in range(qty):
                ages.append(rng.randint(low, high))
        while len(ages) < count:
            ages.append(rng.randint(24, 52))
        ages = ages[:count]
        rng.shuffle(ages)
        return ages

    @staticmethod
    def _city_formality_adjustment(city_name: str, region_macro: str) -> float:
        """Ajuste estructural de formalidad laboral según estructura productiva de la ciudad."""
        city_low = (city_name or "").lower()
        reg_low = (region_macro or "").lower()
        if "bogot" in city_low or "tunja" in city_low or "manizales" in city_low:
            return 0.16
        if "medell" in city_low or "pereira" in city_low or "bucaramanga" in city_low:
            return 0.12
        if "cali" in city_low or "popay" in city_low or "pasto" in city_low:
            return 0.02
        if "barranquilla" in city_low or "cartagena" in city_low or "caribe" in reg_low:
            return -0.09
        return -0.04

    @classmethod
    def _education_and_occupation_for_tier(
        cls,
        tier: int,
        age: int,
        rng: random.Random,
        city_name: str = "",
        region_macro: str = "",
    ) -> tuple[str, str, str]:
        """Asigna educación, ocupación y formalidad condicionadas a estrato, edad y estructura urbana."""
        roll = rng.random()
        base_formal_by_tier = {
            1: 0.22,
            2: 0.36,
            3: 0.56,
            4: 0.74,
            5: 0.85,
        }
        city_adj = cls._city_formality_adjustment(city_name, region_macro)
        age_adj = -0.06 if (age <= 22 or age >= 60) else 0.02
        formal_prob = max(0.08, min(0.94, base_formal_by_tier.get(tier, 0.50) + city_adj + age_adj))

        if tier >= 5:
            edu = "Posgrado" if roll < 0.48 else ("Profesional" if roll < 0.90 else "Técnico/Tecnólogo")
            occ = rng.choice(["Directivo / Gerente", "Profesional Independiente", "Empresario"])
        elif tier == 4:
            edu = "Profesional" if roll < 0.58 else ("Posgrado" if roll < 0.80 else "Técnico/Tecnólogo")
            occ = rng.choice(["Profesional / Analista", "Comerciante Consolidado", "Empleado Sector Servicios"])
        elif tier == 3:
            edu = "Técnico/Tecnólogo" if roll < 0.45 else ("Profesional" if roll < 0.78 else "Bachiller")
            occ = rng.choice(["Técnico Operativo", "Empleado Administrativo", "Comerciante Pyme"])
        elif tier == 2:
            edu = "Bachiller" if roll < 0.52 else ("Técnico/Tecnólogo" if roll < 0.82 else "Primaria/Secundaria")
            occ = rng.choice(["Operario / Logística", "Comerciante de Barrio", "Trabajador Independiente"])
        else:
            edu = "Primaria/Secundaria" if roll < 0.50 else ("Bachiller" if roll < 0.88 else "Técnico/Tecnólogo")
            occ = rng.choice(["Oficios Varios / Informal", "Vendedor Ambulante / Tienda", "Servicios Generales"])

        emp = "formal" if rng.random() < formal_prob else "independiente_o_informal"

        if age >= 65 and rng.random() < 0.45:
            occ = "Pensionado / Hogar"
        return edu, occ, emp

    def build_persona(
        self,
        alloc: DemographicAllocation,
        study_context: Optional[Dict[str, Any]] = None,
        seed: int = 2026,
        micro_row: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Construye una persona sintética completa de 7 capas (Anexo B / BK-22, sin MBTI)."""
        sctx = study_context or {}
        agent_seed = seed + alloc.slot_index * 7919
        rng = random.Random(agent_seed)
        model_family = MODEL_FAMILIES[alloc.slot_index % len(MODEL_FAMILIES)]

        tier = int(alloc.wealth_tier_norm)
        monthly_income = int(getattr(alloc, "income_cop", 0) or 0)
        if micro_row and micro_row.get("monthly_income_cop"):
            monthly_income = int(float(micro_row["monthly_income_cop"]))
        elif monthly_income <= 0:
            income_ranges = {
                1: (700_000, 1_550_000),
                2: (1_550_000, 2_900_000),
                3: (2_900_000, 5_600_000),
                4: (5_600_000, 11_000_000),
                5: (11_000_000, 26_000_000),
            }
            inc_min, inc_max = income_ranges.get(tier, (2_000_000, 4_500_000))
            monthly_income = rng.randint(inc_min, inc_max)

        age = int(micro_row["age"]) if micro_row and micro_row.get("age") else int(alloc.age)
        gender = str(micro_row["gender"]) if micro_row and micro_row.get("gender") else str(alloc.gender)
        if micro_row and micro_row.get("education_level"):
            education_level = str(micro_row["education_level"])
            occupation = str(micro_row.get("occupation") or "Trabajador Urbano")
            emp_stability = "formal" if tier >= 3 else "independiente_o_informal"
        else:
            education_level, occupation, emp_stability = self._education_and_occupation_for_tier(
                tier, age, rng, city_name=alloc.city_name, region_macro=alloc.region_macro
            )

        traits = dict(getattr(alloc, "psychographic_traits", {}) or {})
        inst_trust = float(traits.get("institutional_trust", 0.42))
        interpersonal_trust = round(max(0.05, min(0.95, 0.14 + 0.12 * (tier - 1) / 4.0 + rng.uniform(-0.08, 0.12))), 3)
        risk_aversion = float(traits.get("risk_aversion", 0.55))
        price_sensitivity = float(traits.get("price_sensitivity", round(max(0.15, min(0.95, 0.92 - 0.16 * tier)), 3)))
        openness = float(traits.get("openness", 0.50))
        digital_mat = float(traits.get("digital_maturity", 0.58))
        scam_exp = float(traits.get("prior_scam_exposure", 0.45))
        financial_literacy = round(max(0.12, min(0.96, 0.25 + 0.55 * (tier - 1) / 4.0 + 0.15 * digital_mat + rng.uniform(-0.08, 0.08))), 3)

        # Variables digitales/financieras evaluables directamente por AnchorProbe (BK-24 / Frente 1)
        has_bank_account = rng.random() < min(0.98, 0.88 + 0.025 * tier)
        uses_digital_wallets = rng.random() < min(
            0.96,
            0.62 + 0.25 * digital_mat + (0.08 if age <= 45 else -0.09),
        )
        uses_pse = rng.random() < min(0.92, 0.22 + 0.14 * tier + 0.18 * digital_mat)
        home_internet = rng.random() < min(0.97, 0.35 + 0.14 * tier)
        has_smartphone = rng.random() < min(
            0.98,
            0.86 + 0.025 * tier + (0.04 if age <= 55 else -0.08),
        )

        # Tenencia de vivienda, movilidad y actividad PyME/comercial (atributos estructurales reales)
        rent_prob = max(
            0.15,
            min(0.72, 0.46 - 0.004 * max(0, age - 26) + (0.06 if tier in (2, 3) else -0.05)),
        )
        housing_tenure = "arriendo" if rng.random() < rent_prob else "propia_o_familiar"

        veh_prob = min(0.88, 0.28 + 0.11 * tier)
        vehicle_type = "ninguno"
        has_soat = False
        if rng.random() < veh_prob:
            base_moto_by_tier = {1: 0.86, 2: 0.78, 3: 0.56, 4: 0.25, 5: 0.10}.get(tier, 0.55)
            reg_low = (alloc.region_macro or "").lower()
            moto_climate_adj = 0.08 if ("caribe" in reg_low or "pac" in reg_low or "orinoq" in reg_low) else 0.0
            is_moto = rng.random() < min(0.95, base_moto_by_tier + moto_climate_adj)
            vehicle_type = "motocicleta" if is_moto else "automovil"
            if is_moto:
                soat_prob = min(0.85, 0.26 + 0.06 * tier + (0.12 if emp_stability == "formal" else 0.0))
            else:
                soat_prob = min(0.95, 0.72 + 0.04 * tier + (0.06 if emp_stability == "formal" else 0.0))
            has_soat = rng.random() < soat_prob

        occ_low = occupation.lower()
        operates_business = (
            any(tok in occ_low for tok in ("comerciante", "empresario", "tienda", "independiente", "directivo"))
            or alloc.dynamic_study_role in ("DecisorB2B_Pyme", "Tendero_ComercianteBarrial")
        )
        is_formal_business = operates_business and (emp_stability == "formal" or tier >= 4)
        micro_prob = 0.97 if tier <= 3 else (0.91 if tier == 4 else 0.78)
        business_size = ("microempresa" if rng.random() < micro_prob else "pequena_mediana") if operates_business else "no_aplica"
        if is_formal_business:
            biz_tool_prob = min(0.99, 0.92 + 0.06 * digital_mat + (0.02 if has_smartphone else 0.0))
        else:
            biz_tool_prob = min(0.85, 0.42 + 0.35 * digital_mat)
        uses_business_digital_tools = operates_business and (rng.random() < biz_tool_prob)
        reported_scam_prob = (
            min(0.12, 0.01 + 0.04 * scam_exp) if (has_smartphone or has_bank_account) else 0.008
        )
        reported_digital_scam_12m = rng.random() < reported_scam_prob

        pay_methods = ["Efectivo"]
        if uses_digital_wallets:
            pay_methods.append("Billetera digital")
        if uses_pse:
            pay_methods.append("PSE")
        if tier >= 4 and has_bank_account:
            pay_methods.append("Tarjeta de crédito")

        region = alloc.region_macro if alloc.region_macro in REGIONAL_OPENINGS else "Andina"
        openings = REGIONAL_OPENINGS[region]
        base_open = openings[alloc.slot_index % len(openings)]
        variant_tag = rng.choice(
            [
                f"como {alloc.dynamic_study_role.lower()}",
                f"en {alloc.city_name}",
                f"siendo estrato {alloc.stratum_code}",
                f"con {age} años",
            ]
        )

        uses_slang = rng.random() < 0.28
        imperfection = HUMAN_IMPERFECTIONS[rng.randrange(len(HUMAN_IMPERFECTIONS))]
        contradiction_flag = rng.random() < 0.18

        # Imperfecciones humanas cuantitativas (Maestro §8.4) aplicables en AgentSurveyRunner
        acquiescence = round(max(0.0, min(0.35, 0.14 - 0.02 * tier + (0.04 if age >= 55 else 0.0) + rng.uniform(-0.04, 0.04))), 3)
        social_desirability = round(max(0.0, min(0.30, 0.08 + 0.02 * tier + rng.uniform(-0.03, 0.04))), 3)
        fatigue_threshold = rng.randint(8, 22)
        inconsistency_prob = round(max(0.02, min(0.20, 0.05 + 0.08 * (1.0 - digital_mat) + rng.uniform(0.0, 0.04))), 3)
        non_response_prob = round(max(0.02, min(0.22, 0.04 + 0.10 * risk_aversion + (0.05 if alloc.attitude_segment == "critico_hate" else 0.0))), 3)

        life_events_memory = [
            f"Experiencia previa con compras digitales: {'tuvo demora o cobro inesperado' if scam_exp >= 0.52 else 'sin incidentes mayores'}",
            f"Situación laboral en {alloc.city_name}: {occupation} ({emp_stability})",
        ]

        sector = str(sctx.get("sector") or "servicios")
        risk_objs = list(sctx.get("domain_risks") or sctx.get("key_risks_objections") or ["Relación precio-valor frente a alternativas actuales"])
        dominant_obj = risk_objs[alloc.slot_index % len(risk_objs)]

        persona = {
            "persona_id": f"p2_{alloc.slot_index + 1:04d}",
            "seed": agent_seed,
            "model_family": model_family,
            "microdata_backed": bool(micro_row is not None),
            "layer_1_demographics": {
                "age": age,
                "gender": gender,
                "city_divipola": alloc.divipola_code,
                "city_name": alloc.city_name,
                "region_macro": region,
                "stratum_code": alloc.stratum_code,
                "household_size": rng.randint(1, 5),
                "education_level": education_level,
                "occupation": occupation,
            },
            "layer_2_socioeconomic": {
                "wealth_tier_norm": tier,
                "monthly_income_cop": monthly_income,
                "employment_stability": emp_stability,
                "is_informal": emp_stability != "formal",
                "has_bank_account": has_bank_account,
                "uses_digital_wallets": uses_digital_wallets,
                "uses_pse": uses_pse,
                "payment_methods": pay_methods,
                "price_sensitivity": round(price_sensitivity, 3),
                "financial_literacy": financial_literacy,
                "housing_tenure": housing_tenure,
                "vehicle_type": vehicle_type,
                "has_soat": has_soat,
                "operates_business": operates_business,
                "business_size": business_size,
                "is_formal_business": is_formal_business,
                "uses_business_digital_tools": uses_business_digital_tools,
            },
            "layer_3_psychographics": {
                "attitude_segment": alloc.attitude_segment,
                "institutional_trust": round(inst_trust, 3),
                "interpersonal_trust": interpersonal_trust,
                "risk_aversion": round(risk_aversion, 3),
                "innovation_openness": round(openness, 3),
                "prior_scam_exposure": round(scam_exp, 3),
                "reported_digital_scam_12m": reported_digital_scam_12m,
                "trust_baseline": round(inst_trust, 3),
            },
            "layer_4_behavioral": {
                "preferred_channels": list(alloc.preferred_channels or ["whatsapp_1on1"]),
                "purchase_probability_prior": round(alloc.purchase_probability, 3),
                "category_frequency_monthly": round(rng.uniform(0.5, 4.0), 2),
                "channel_friction_sensitivity": round(rng.uniform(0.20, 0.78), 3),
                "life_events_memory": life_events_memory,
            },
            "layer_5_digital_access": {
                "has_smartphone": has_smartphone,
                "home_internet": home_internet,
                "primary_device": "Smartphone Android gama media" if tier <= 3 else "Smartphone gama alta + PC",
                "connectivity": "Datos móviles" if not home_internet else "Internet hogar + datos",
                "digital_literacy": "alta" if digital_mat >= 0.65 else ("media" if digital_mat >= 0.40 else "baja"),
            },
            "layer_6_domain_context": {
                "sector": sector,
                "dynamic_study_role": alloc.dynamic_study_role,
                "project_name": str(sctx.get("project_name") or "Proyecto"),
                "dominant_objection": dominant_obj,
                "current_alternative": "Proceso tradicional / contacto directo sin plataforma",
            },
            "layer_7_human_imperfections": {
                "imperfection_trait": imperfection,
                "has_price_value_contradiction": contradiction_flag,
                "uses_regional_slang": uses_slang,
                "acquiescence": acquiescence,
                "social_desirability": social_desirability,
                "fatigue_threshold": fatigue_threshold,
                "inconsistency_prob": inconsistency_prob,
                "non_response_prob": non_response_prob,
                "opening_phrase": f"{variant_tag.capitalize()}, {base_open[0].lower() + base_open[1:]}",
                "hesitation_note": (
                    "Duda si el beneficio compensa cambiar su rutina actual."
                    if contradiction_flag
                    else "Pide evidencia verificable, soporte humano y condiciones claras."
                ),
            },
        }
        digest = hashlib.sha256(f"{persona['persona_id']}:{agent_seed}:{model_family}".encode("utf-8")).hexdigest()[:12]
        persona["persona_hash"] = digest
        return persona

    def generate_cohort(
        self,
        count: int = 100,
        study_context: Optional[Dict[str, Any]] = None,
        target_cities: Optional[List[str]] = None,
        target_strata: Optional[List[str]] = None,
        seed: int = 2026,
    ) -> Dict[str, Any]:
        """Genera una cohorte completa alineada a marginales DANE y métricas de diversidad (§8.6)."""
        rng = random.Random(seed)
        sctx_dict = study_context if isinstance(study_context, dict) else {}
        max_city_share = sctx_dict.get("city_cap", 0.35) if "city_cap" in sctx_dict else 0.35
        allocations = self.sampler.sample_allocations(
            count=count,
            country_code=self.country_code,
            target_cities=target_cities,
            target_strata=target_strata,
            seed=seed,
            max_city_share=max_city_share,
        )
        balanced_genders = self._balanced_gender_pool(count, rng)
        balanced_ages = self._balanced_age_pool(count, rng)

        micro_rows = (
            self.microdata.sample_joint(n=count, target_strata=target_strata, seed=seed)
            if self.microdata.microdata_available
            else []
        )

        personas: List[Dict[str, Any]] = []
        for idx, alloc in enumerate(allocations):
            alloc.gender = balanced_genders[idx]
            alloc.age = balanced_ages[idx]
            mrow = micro_rows[idx] if idx < len(micro_rows) else None
            personas.append(self.build_persona(alloc, study_context=study_context, seed=seed, micro_row=mrow))

        diversity = self.audit_diversity(personas)
        return {
            "persona_engine_version": "v2",
            "microdata_available": self.microdata.microdata_available,
            "microdata_status": self.microdata.status_label,
            "confidence_ceiling": self.microdata.confidence_ceiling,
            "count": len(personas),
            "personas": personas,
            "diversity_audit": diversity,
        }

    @staticmethod
    def audit_diversity(personas: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Verifica controles de diversidad: ≥2 familias de modelos, apertura variada y jerga acotada."""
        if not personas:
            return {"count": 0, "model_families_used": [], "max_3word_opening_share": 0.0, "slang_share": 0.0, "passed": False}

        families = sorted({str(p.get("model_family") or "unknown") for p in personas})
        openings = []
        slang_count = 0
        for p in personas:
            imp = p.get("layer_7_human_imperfections") or {}
            phrase = str(imp.get("opening_phrase") or "")
            words = phrase.split()
            if len(words) >= 3:
                openings.append(" ".join(words[:3]).lower())
            if imp.get("uses_regional_slang"):
                slang_count += 1

        max_share = (Counter(openings).most_common(1)[0][1] / max(1, len(openings))) if openings else 0.0
        slang_share = round(slang_count / len(personas), 4)
        return {
            "count": len(personas),
            "model_families_used": families,
            "model_families_count": len(families),
            "max_3word_opening_share": round(max_share, 4),
            "slang_share": slang_share,
            "passed": len(families) >= 2 and max_share <= 0.15 and slang_share <= 0.45,
        }
