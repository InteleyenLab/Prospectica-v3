"""Muestreador demográfico estratificado y anti-complacencia para Colombia/LATAM."""

from __future__ import annotations

import hashlib
import math
import random
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

from country_packs import get_country_pack
from country_packs.base_contracts import ArchetypeSpec, CityRecord, CountryPack, StratumItem

DYNAMIC_ROLES: List[str] = [
    "ConsumidorFinal",
    "CompradorFrecuente_Local",
    "DecisorB2B_Pyme",
    "Tendero_ComercianteBarrial",
    "CriticoDigital_Esceptico",
    "Regulador_Gremio_Opinion",
]

# Referencia histórica (descontinuada como cuota fija en BK-21); la actitud ahora emerge del modelo logístico
DEFAULT_ATTITUDE_MODEL: Dict[str, Any] = {
    "intercept": -0.15,
    "noise_sigma": 0.24,
    "outlier_window_min": 0.42,
    "outlier_window_max": 0.58,
    "outlier_prob": 0.14,
    "weights": {
        "income_norm": 0.85,
        "institutional_trust": 1.45,
        "digital_maturity": 0.70,
        "openness": 0.85,
        "risk_aversion": -0.95,
        "prior_scam_exposure": -1.10,
        "price_sensitivity": -0.75,
    },
    "thresholds": {
        "critico_hate_max": 0.28,
        "esceptico_max": 0.47,
        "neutral_max": 0.67,
    },
}

ATTITUDE_TO_STANCE: Dict[str, tuple[str, tuple[float, float]]] = {
    "promotor": ("supportive", (0.35, 0.85)),
    "neutral": ("neutral", (-0.15, 0.20)),
    "esceptico": ("opposing", (-0.65, -0.20)),
    "critico_hate": ("opposing", (-0.95, -0.45)),
    "outlier": ("observer", (-0.50, 0.50)),
}

CHANNELS_BY_STRATUM_TIER: Dict[int, List[str]] = {
    1: ["whatsapp_1on1", "street_survey", "facebook_groups", "radio"],
    2: ["whatsapp_1on1", "facebook_groups", "tiktok", "street_survey", "radio"],
    3: ["whatsapp_1on1", "instagram", "facebook_groups", "tiktok", "colombian_web"],
    4: ["whatsapp_1on1", "instagram", "colombian_web", "news_portals", "focus_group"],
    5: ["whatsapp_1on1", "colombian_web", "news_portals", "instagram", "focus_group"],
}

TRUST_BY_ATTITUDE: Dict[str, str] = {
    "promotor": "Media-Alta (valora soporte verificable y atención ágil)",
    "neutral": "Condicionada (pide pruebas, casos reales y precio claro)",
    "esceptico": "Baja (desconfía de promesas, verifica RUT, contrato y letra pequeña)",
    "critico_hate": "Muy Baja (asume posible estafa o trámite inútil hasta demostrar lo contrario)",
    "outlier": "Selectiva (solo confía en referido directo o gremio cercano)",
}


@dataclass
class DemographicAllocation:
    """Cuota sociodemográfica y conductual asignada a un agente sintético."""

    slot_index: int
    country_code: str
    country_name: str
    city_name: str
    divipola_code: str
    region_macro: str
    stratum_code: str
    wealth_tier_norm: int
    income_band_local: str
    static_archetype_code: str
    static_archetype_name: str
    controlled_slang: List[str] = field(default_factory=list)
    dynamic_study_role: str = "ConsumidorFinal"
    attitude_segment: str = "esceptico"
    stance: str = "opposing"
    sentiment_bias: float = -0.35
    activity_level: float = 0.55
    digital_trust_level: str = "Baja"
    preferred_channels: List[str] = field(default_factory=list)
    willingness_to_pay_band: str = "Medio"
    purchase_probability: float = 0.35
    mbti: str = ""
    age: int = 34
    gender: str = "male"
    income_cop: int = 1750000
    psychographic_traits: Dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class DemographicSampler:
    """Genera cuotas estratificadas sin sesgos chinos ni complacencia artificial."""

    def __init__(self, country_code: str = "co"):
        self.country_code = (country_code or "co").strip().lower()
        self.pack: CountryPack = get_country_pack(self.country_code)
        self.attitude_model = self._load_attitude_model(self.country_code)

    @staticmethod
    def _load_attitude_model(country_code: str) -> Dict[str, Any]:
        yaml_path = (
            Path(__file__).resolve().parents[2]
            / "country_packs"
            / country_code
            / "attitude_model.yaml"
        )
        if yaml_path.exists():
            try:
                loaded = yaml.safe_load(yaml_path.read_text(encoding="utf-8")) or {}
                if isinstance(loaded, dict) and isinstance(loaded.get("model"), dict):
                    return loaded["model"]
            except Exception:
                pass
        return DEFAULT_ATTITUDE_MODEL

    def sample_allocations(
        self,
        count: int,
        country_code: Optional[str] = None,
        target_cities: Optional[List[str]] = None,
        target_strata: Optional[List[str]] = None,
        entities: Optional[List[Any]] = None,
        seed: int = 42,
        max_city_share: Optional[float] = 0.35,
    ) -> List[DemographicAllocation]:
        """Construye exactamente `count` asignaciones estratificadas con actitudes derivadas de demografía y psicografía."""
        if count <= 0:
            return []

        resolved_code = (country_code or self.country_code).strip().lower()
        pack = get_country_pack(resolved_code)
        model_cfg = self.attitude_model if resolved_code == self.country_code else self._load_attitude_model(resolved_code)
        rng = random.Random(seed)

        cities = self._resolve_cities(pack, target_cities)
        strata = self._resolve_strata(pack, target_strata)

        city_slots = self._build_weighted_slots(
            items=cities,
            weights=[max(1, c.population_2026 or 100000) for c in cities],
            count=count,
            rng=rng,
            max_share=max_city_share,
        )
        stratum_slots = self._build_weighted_slots(
            items=strata,
            weights=[max(0.5, s.urban_weight_pct) for s in strata],
            count=count,
            rng=rng,
        )
        activity_levels = self._build_varied_activities(count, rng)

        archetypes_by_region = self._index_archetypes(pack)
        default_archetype = pack.archetypes[0]

        allocations: List[DemographicAllocation] = []
        for idx in range(count):
            city = city_slots[idx]
            stratum = stratum_slots[idx]
            entity = entities[idx] if entities and idx < len(entities) else None

            age = rng.randint(19, 68)
            gender = rng.choice(["male", "female"])
            income_cop, traits = self._derive_psychographic_traits(pack, city, stratum, age, rng)
            attitude = self._derive_attitude_from_traits(traits, model_cfg, rng)

            arch = archetypes_by_region.get(city.cultural_archetype_default) or archetypes_by_region.get(
                city.region_macro.lower(), default_archetype
            )
            role = self._infer_dynamic_role(entity, idx, attitude)
            stance, bias_range = ATTITUDE_TO_STANCE[attitude]
            sentiment_bias = round(rng.uniform(*bias_range), 2)

            income_band = self._format_income_band(pack, stratum)
            wtp_band, purchase_prob = self._compute_wtp_and_prob(stratum, attitude, rng)
            channels = list(CHANNELS_BY_STRATUM_TIER.get(stratum.wealth_tier_norm, ["whatsapp_1on1"]))

            allocations.append(
                DemographicAllocation(
                    slot_index=idx,
                    country_code=pack.country_code,
                    country_name=pack.country_name,
                    city_name=city.city_name,
                    divipola_code=city.divipola_code,
                    region_macro=city.region_macro,
                    stratum_code=stratum.code,
                    wealth_tier_norm=stratum.wealth_tier_norm,
                    income_band_local=income_band,
                    static_archetype_code=arch.code,
                    static_archetype_name=arch.name,
                    controlled_slang=list(arch.controlled_slang[:4]),
                    dynamic_study_role=role,
                    attitude_segment=attitude,
                    stance=stance,
                    sentiment_bias=sentiment_bias,
                    activity_level=activity_levels[idx],
                    digital_trust_level=TRUST_BY_ATTITUDE[attitude],
                    preferred_channels=channels,
                    willingness_to_pay_band=wtp_band,
                    purchase_probability=purchase_prob,
                    mbti="",
                    age=age,
                    gender=gender,
                    income_cop=income_cop,
                    psychographic_traits=traits,
                )
            )
        return allocations

    @staticmethod
    def _resolve_cities(pack: CountryPack, target_cities: Optional[List[str]]) -> List[CityRecord]:
        if target_cities:
            matched: List[CityRecord] = []
            for q in target_cities:
                c = pack.get_city_by_name_or_code(q)
                if c and c not in matched:
                    matched.append(c)
            if matched:
                return matched
        return pack.cities[:12]

    @staticmethod
    def _resolve_strata(pack: CountryPack, target_strata: Optional[List[str]]) -> List[StratumItem]:
        if target_strata:
            wanted = {str(s).strip().upper() for s in target_strata}
            matched = [
                s for s in pack.strata if s.code.upper() in wanted or s.code.upper().lstrip("E") in wanted
            ]
            if matched:
                return matched
        return pack.strata

    @staticmethod
    def _clip01(val: float) -> float:
        return round(max(0.05, min(0.95, float(val))), 4)

    @classmethod
    def _derive_psychographic_traits(
        cls,
        pack: CountryPack,
        city: CityRecord,
        stratum: StratumItem,
        age: int,
        rng: random.Random,
    ) -> tuple[int, Dict[str, float]]:
        low = int(round(stratum.income_smmlv_min * pack.min_wage_local))
        high = max(low + 100000, int(round(stratum.income_smmlv_max * pack.min_wage_local)))
        income_cop = int(round(rng.uniform(low, high)))
        tier = stratum.wealth_tier_norm
        income_norm = cls._clip01((tier - 1) / 4.0 * 0.72 + 0.12 + rng.uniform(-0.08, 0.08))

        age_youth = max(0.0, min(1.0, (55.0 - float(age)) / 37.0))
        city_digital = float(getattr(city, "internet_penetration", 0.72) or 0.72)
        if city_digital > 1.0:
            city_digital /= 100.0
        city_digital = max(0.35, min(0.95, city_digital))

        prior_scam = cls._clip01(0.56 - (tier - 1) * 0.06 + rng.uniform(-0.14, 0.14))
        inst_trust = cls._clip01(0.26 + (tier - 1) * 0.11 - 0.22 * (prior_scam - 0.45) + rng.uniform(-0.10, 0.10))
        price_sens = cls._clip01(0.88 - (tier - 1) * 0.16 + rng.uniform(-0.08, 0.08))
        digital_mat = cls._clip01(0.28 + 0.26 * (tier - 1) / 4.0 + 0.25 * age_youth + 0.15 * city_digital + rng.uniform(-0.08, 0.08))
        openness = cls._clip01(0.36 + 0.22 * age_youth + 0.18 * (tier - 1) / 4.0 + rng.uniform(-0.12, 0.12))
        risk_aversion = cls._clip01(0.45 + 0.24 * (1.0 - age_youth) + 0.18 * (prior_scam - 0.4) - 0.12 * (tier - 1) / 4.0 + rng.uniform(-0.10, 0.10))

        traits = {
            "income_norm": income_norm,
            "institutional_trust": inst_trust,
            "price_sensitivity": price_sens,
            "digital_maturity": digital_mat,
            "openness": openness,
            "risk_aversion": risk_aversion,
            "prior_scam_exposure": prior_scam,
        }
        return income_cop, traits

    @staticmethod
    def _derive_attitude_from_traits(
        traits: Dict[str, float],
        model_cfg: Dict[str, Any],
        rng: random.Random,
    ) -> str:
        weights = model_cfg.get("weights") or DEFAULT_ATTITUDE_MODEL["weights"]
        intercept = float(model_cfg.get("intercept", -0.15))
        noise_sigma = float(model_cfg.get("noise_sigma", 0.24))
        z = intercept
        for k, w in weights.items():
            z += float(w) * (float(traits.get(k, 0.5)) - 0.5)
        z += rng.gauss(0.0, noise_sigma)
        score = 1.0 / (1.0 + math.exp(-max(-10.0, min(10.0, z))))

        win_min = float(model_cfg.get("outlier_window_min", 0.42))
        win_max = float(model_cfg.get("outlier_window_max", 0.58))
        out_prob = float(model_cfg.get("outlier_prob", 0.14))
        if win_min <= score <= win_max and rng.random() < out_prob:
            return "outlier"

        th = model_cfg.get("thresholds") or DEFAULT_ATTITUDE_MODEL["thresholds"]
        if score <= float(th.get("critico_hate_max", 0.28)):
            return "critico_hate"
        if score <= float(th.get("esceptico_max", 0.47)):
            return "esceptico"
        if score <= float(th.get("neutral_max", 0.67)):
            return "neutral"
        return "promotor"

    @staticmethod
    def _cap_weights(weights: List[float], max_share: float) -> List[float]:
        """Recorta iterativamente pesos relativos para que ningún ítem supere `max_share` (water-filling)."""
        n = len(weights)
        if n <= 1 or max_share >= 1.0:
            return list(weights)
        cap = max(float(max_share), 1.0 / n)
        raw = [max(1e-6, float(w)) for w in weights]
        total = sum(raw)
        shares = [w / total for w in raw]

        for _ in range(n):
            excess = sum(s - cap for s in shares if s > cap)
            if excess <= 1e-9:
                break
            under = [i for i, s in enumerate(shares) if s < cap - 1e-9]
            if not under:
                break
            under_sum = sum(shares[i] for i in under)
            new_shares = list(shares)
            for i in range(n):
                if shares[i] > cap:
                    new_shares[i] = cap
                elif under_sum > 0:
                    new_shares[i] = shares[i] + excess * (shares[i] / under_sum)
            shares = new_shares
        return shares

    @classmethod
    def _build_weighted_slots(
        cls,
        items: List[Any],
        weights: List[float],
        count: int,
        rng: random.Random,
        max_share: Optional[float] = None,
    ) -> List[Any]:
        if not items:
            return []
        if len(items) == 1:
            return [items[0]] * count

        eff_weights = list(weights)
        eff_cap: Optional[float] = None
        if max_share is not None and 0.0 < float(max_share) < 1.0:
            eff_cap = max(float(max_share), 1.0 / len(items))
            eff_weights = cls._cap_weights(eff_weights, eff_cap)

        chosen = rng.choices(items, weights=eff_weights, k=count)
        # Asegurar cobertura mínima de los primeros elementos cuando count >= len(items)
        if count >= len(items):
            for idx, item in enumerate(items):
                chosen[idx] = item

        # Si hay tope estricto, balancear cualquier excedente hacia ítems por debajo del tope
        if eff_cap is not None and count >= len(items):
            max_allowed = max(1, math.floor(count * eff_cap))
            counts = [0] * len(items)
            item_indices = []
            id_to_idx = {id(it): idx for idx, it in enumerate(items)}
            for ch in chosen:
                idx = id_to_idx[id(ch)]
                item_indices.append(idx)
                counts[idx] += 1

            for pos, idx in enumerate(item_indices):
                if counts[idx] > max_allowed:
                    under = [i for i, c in enumerate(counts) if c < max_allowed]
                    if not under:
                        break
                    target = min(under, key=lambda i: counts[i] / max(1e-6, eff_weights[i]))
                    counts[idx] -= 1
                    counts[target] += 1
                    item_indices[pos] = target
            chosen = [items[i] for i in item_indices]

        rng.shuffle(chosen)
        return chosen

    @staticmethod
    def _build_varied_activities(count: int, rng: random.Random) -> List[float]:
        bands = [0.22, 0.38, 0.54, 0.68, 0.84, 0.92]
        values = [round(bands[i % len(bands)] + rng.uniform(-0.04, 0.04), 2) for i in range(count)]
        rng.shuffle(values)
        return [min(0.98, max(0.10, v)) for v in values]

    @staticmethod
    def _index_archetypes(pack: CountryPack) -> Dict[str, ArchetypeSpec]:
        idx: Dict[str, ArchetypeSpec] = {}
        for a in pack.archetypes:
            idx[a.code] = a
            idx[a.region_macro.lower()] = a
            for city in a.cities:
                idx[city.lower()] = a
        return idx

    @staticmethod
    def _infer_dynamic_role(entity: Optional[Any], idx: int, attitude: str) -> str:
        if entity is not None:
            etype = (getattr(entity, "get_entity_type", lambda: "")() or "").lower()
            ename = (getattr(entity, "name", "") or "").lower()
            if any(k in etype or k in ename for k in ("regulat", "superfinanc", "abog", "gremio", "fasecolda")):
                return "Regulador_Gremio_Opinion"
            if any(k in etype or k in ename for k in ("moto", "conduct", "taxi", "transp")):
                return "Conductor_Movilidad"
            if any(k in etype or k in ename for k in ("comerc", "tender", "taller", "pyme", "negoc", "empresa", "organization")):
                return "DecisorB2B_Pyme" if idx % 2 == 0 else "Tendero_ComercianteBarrial"
        if attitude == "critico_hate":
            return "CriticoDigital_Esceptico"
        return DYNAMIC_ROLES[idx % len(DYNAMIC_ROLES)]

    @staticmethod
    def _format_income_band(pack: CountryPack, stratum: StratumItem) -> str:
        low = int(round(stratum.income_smmlv_min * pack.min_wage_local))
        high = int(round(stratum.income_smmlv_max * pack.min_wage_local))
        return f"{pack.currency} {low:,} - {high:,} ({stratum.income_smmlv_min}-{stratum.income_smmlv_max} SMMLV)"

    @staticmethod
    def _compute_wtp_and_prob(stratum: StratumItem, attitude: str, rng: random.Random) -> tuple[str, float]:
        base_prob = {
            "promotor": 0.72,
            "neutral": 0.42,
            "esceptico": 0.22,
            "critico_hate": 0.08,
            "outlier": 0.30,
        }[attitude]
        tier_boost = (stratum.wealth_tier_norm - 3) * 0.04
        prob = round(min(0.95, max(0.03, base_prob + tier_boost + rng.uniform(-0.05, 0.05))), 2)
        wtp = {
            1: "Muy Sensible (< $40.000 COP / pago hito)",
            2: "Sensible ($40.000 - $70.000 COP con validación)",
            3: "Moderado ($70.000 - $150.000 COP si muestra valor)",
            4: "Medio-Alto ($150.000 - $400.000 COP / tarifa fija)",
            5: "Alto (> $400.000 COP priorizando ahorro de tiempo)",
        }[stratum.wealth_tier_norm]
        return wtp, prob

    @staticmethod
    def stable_seed_for_entities(project_id: str, entities: List[Any]) -> int:
        raw = f"{project_id}:{len(entities)}"
        return int(hashlib.sha256(raw.encode("utf-8")).hexdigest()[:8], 16)

    @staticmethod
    def summarize_profiles(profiles: List[Any]) -> Dict[str, Any]:
        """Genera resumen auditable de distribución por ciudad, estrato y postura."""
        cities: Dict[str, int] = {}
        strata: Dict[str, int] = {}
        attitudes: Dict[str, int] = {}
        istj_count = 0
        for p in profiles:
            city = getattr(p, "city_name", None) or (p.get("city_name") if isinstance(p, dict) else None) or "Sin especificar"
            stratum = getattr(p, "stratum_code", None) or (p.get("stratum_code") if isinstance(p, dict) else None) or "N/D"
            att = getattr(p, "attitude_segment", None) or (p.get("attitude_segment") if isinstance(p, dict) else None) or "neutral"
            mbti = getattr(p, "mbti", None) or (p.get("mbti") if isinstance(p, dict) else None) or ""
            cities[city] = cities.get(city, 0) + 1
            strata[stratum] = strata.get(stratum, 0) + 1
            attitudes[att] = attitudes.get(att, 0) + 1
            if str(mbti).upper() == "ISTJ":
                istj_count += 1
        total = max(1, len(profiles))
        skeptic_pct = round(100.0 * (attitudes.get("esceptico", 0) + attitudes.get("critico_hate", 0)) / total, 1)
        return {
            "total": len(profiles),
            "by_city": cities,
            "by_stratum": strata,
            "by_attitude": attitudes,
            "skeptic_critical_pct": skeptic_pct,
            "istj_pct": round(100.0 * istj_count / total, 1),
        }
