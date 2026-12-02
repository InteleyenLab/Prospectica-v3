"""Motor financiero determinístico por rangos (min, probable, max), punto de equilibrio y proyección 24m."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional

import numpy as np

from country_packs import get_country_pack


@dataclass
class RangeEstimate:
    min: float
    probable: float
    max: float
    unit: str

    def __post_init__(self):
        ordered = sorted([float(self.min), float(self.probable), float(self.max)])
        self.min, self.probable, self.max = ordered[0], ordered[1], ordered[2]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class FunnelFinanceEngine:
    """Modela economía unitaria, punto de equilibrio y proyección a 24 meses sin inventar certezas puntuales."""

    @staticmethod
    def _simulate_24m(
        *,
        base_leads_m1: int,
        growth_monthly: float,
        eff_conv: float,
        attach_rate: float,
        ticket_prob: float,
        upsell_price: float,
        eff_cpl: float,
        var_cost_prob: float,
        upsell_var_cost: float,
        fixed_opex_prob: float,
        monthly_churn: float = 0.0,
    ) -> tuple[float, int, float, Optional[int], List[Dict[str, Any]]]:
        sc_cum = 0.0
        sc_cases_24m = 0
        sc_rev_24m = 0.0
        sc_be_month: Optional[int] = None
        sc_monthly_details: List[Dict[str, Any]] = []
        retained_customers = 0.0

        for m in range(1, 25):
            leads = int(round(base_leads_m1 * ((1.0 + growth_monthly) ** (m - 1))))
            new_cases = leads * eff_conv
            retained_customers = retained_customers * max(0.0, 1.0 - monthly_churn) + new_cases * 0.25
            cases_a_float = new_cases + max(0.0, retained_customers - new_cases * 0.25) * 0.15
            cases_a = int(round(cases_a_float))
            cases_b = int(round(cases_a * attach_rate))
            rev = cases_a * ticket_prob + cases_b * upsell_price
            mkt_spend = leads * eff_cpl
            op_var = cases_a * var_cost_prob + cases_b * upsell_var_cost
            ebitda = rev - mkt_spend - op_var - fixed_opex_prob
            sc_cum += ebitda
            sc_cases_24m += cases_a
            sc_rev_24m += rev
            if sc_be_month is None and ebitda >= 0:
                sc_be_month = m
            sc_monthly_details.append(
                {
                    "month": m,
                    "leads": leads,
                    "cases_a": cases_a,
                    "cases_b": cases_b,
                    "revenue": round(rev, 2),
                    "marketing_spend": round(mkt_spend, 2),
                    "ebitda": round(ebitda, 2),
                    "cumulative_cash": round(sc_cum, 2),
                }
            )
        return sc_cum, sc_cases_24m, sc_rev_24m, sc_be_month, sc_monthly_details

    @staticmethod
    def _triangular_ppf(u: np.ndarray, a: float, c: float, b: float) -> np.ndarray:
        """Transforma cuantiles uniformes U(0,1) a distribución triangular(a, c, b)."""
        if b <= a:
            return np.full_like(u, float(c), dtype=float)
        fc = (c - a) / (b - a)
        left = a + np.sqrt(np.clip(u * (b - a) * (c - a), 0.0, None))
        right = b - np.sqrt(np.clip((1.0 - u) * (b - a) * (b - c), 0.0, None))
        return np.where(u < fc, left, right)

    SCENARIOS = [
        {"name": "conservador", "probability_pct": 25.0, "percentile": 10},
        {"name": "base", "probability_pct": 50.0, "percentile": 50},
        {"name": "optimista", "probability_pct": 25.0, "percentile": 90},
    ]

    def analyze(
        self,
        country_code: str = "co",
        optimal_price_a: Optional[float] = None,
        conversion_rate_probable: float = 0.08,
        fixed_monthly_opex_cop: float = 4_200_000.0,
        unit_label: str = "transacciones/mes",
        unit_var_cost_cop: Optional[float] = None,
        upsell_offer: Optional[Dict[str, Any]] = None,
        monte_carlo_seed: int = 42,
        study_context: Optional[Dict[str, Any]] = None,
        price_source: Optional[str] = None,
        conversion_source: Optional[str] = None,
    ) -> Dict[str, Any]:
        pack = get_country_pack(country_code or "co")
        currency = pack.currency
        sctx_dict = study_context if isinstance(study_context, dict) else {}
        bm_tpl = (sctx_dict.get("business_model_template") or {}) if sctx_dict else {}
        ticket_a_prob = float(optimal_price_a) if optimal_price_a and optimal_price_a > 0 else 50_000.0
        opex_from_user = bool(bm_tpl.get("fixed_monthly_opex_cop") or sctx_dict.get("monthly_opex_cop"))
        if bm_tpl.get("fixed_monthly_opex_cop"):
            fixed_monthly_opex_cop = float(bm_tpl["fixed_monthly_opex_cop"])
        elif not opex_from_user and abs(float(fixed_monthly_opex_cop) - 4_200_000.0) > 1e-6:
            opex_from_user = True
        churn_from_user = bm_tpl.get("monthly_churn") is not None
        base_churn = float(bm_tpl.get("monthly_churn", 0.08) or 0.08)
        var_cost_from_user = bool(
            (unit_var_cost_cop and float(unit_var_cost_cop) > 0)
            or sctx_dict.get("unit_var_cost_cop")
            or bm_tpl.get("unit_var_cost_pct") is not None
        )
        base_var_cost_pct = float(bm_tpl.get("unit_var_cost_pct", 0.35) or 0.35)
        if bm_tpl.get("attach_rate") is not None:
            upsell_attach_override = float(bm_tpl["attach_rate"])
        else:
            upsell_attach_override = None

        # Escalar CPL según escala de ticket del proyecto (micro-comercio vs B2C vs B2B)
        if ticket_a_prob < 20_000:
            cpl = RangeEstimate(min=800.0, probable=1_800.0, max=3_500.0, unit=currency)
        elif ticket_a_prob > 250_000:
            cpl = RangeEstimate(min=18_000.0, probable=38_000.0, max=75_000.0, unit=currency)
        else:
            cpl = RangeEstimate(min=4_500.0, probable=8_500.0, max=16_000.0, unit=currency)

        conv = RangeEstimate(
            min=max(0.02, round(conversion_rate_probable * 0.55, 4)),
            probable=max(0.03, round(conversion_rate_probable, 4)),
            max=min(0.45, round(conversion_rate_probable * 1.55, 4)),
            unit="ratio",
        )
        cpa = RangeEstimate(
            min=round(cpl.min / conv.max, 2),
            probable=round(cpl.probable / conv.probable, 2),
            max=round(cpl.max / conv.min, 2),
            unit=currency,
        )
        ticket_a = RangeEstimate(
            min=round(ticket_a_prob * 0.75, 2),
            probable=round(ticket_a_prob, 2),
            max=round(ticket_a_prob * 1.40, 2),
            unit=currency,
        )
        vc_prob = (
            float(unit_var_cost_cop)
            if unit_var_cost_cop and unit_var_cost_cop > 0
            else round(ticket_a_prob * base_var_cost_pct, 2)
        )
        var_cost_a = RangeEstimate(
            min=round(vc_prob * 0.65, 2),
            probable=round(vc_prob, 2),
            max=round(vc_prob * 1.45, 2),
            unit=currency,
        )

        raw_upsell_price = (upsell_offer or {}).get("price_cop") or (upsell_offer or {}).get("estimated_price_cop")
        upsell_from_user = bool(raw_upsell_price and float(raw_upsell_price) > 0)
        upsell_price = float(raw_upsell_price) if upsell_from_user else round(ticket_a_prob * 2.5, 2)
        upsell_var_cost = round(upsell_price * base_var_cost_pct, 2)
        upsell_margin = max(0.0, upsell_price - upsell_var_cost)
        attach_rate = upsell_attach_override if upsell_attach_override is not None else (0.18 if upsell_offer else 0.12)

        blended_margin_prob = max(
            100.0,
            (ticket_a.probable - var_cost_a.probable) + attach_rate * upsell_margin - cpa.probable * 0.25,
        )
        contrib_margin = RangeEstimate(
            min=max(50.0, round((ticket_a.min - var_cost_a.max) + (attach_rate * 0.5) * upsell_margin, 2)),
            probable=round(blended_margin_prob, 2),
            max=round((ticket_a.max - var_cost_a.min) + (attach_rate * 1.5) * upsell_margin, 2),
            unit=currency,
        )

        fixed_opex = RangeEstimate(
            min=round(fixed_monthly_opex_cop * 0.80, 2),
            probable=float(fixed_monthly_opex_cop),
            max=round(fixed_monthly_opex_cop * 1.35, 2),
            unit=currency,
        )

        # Punto de equilibrio en la unidad del negocio
        clean_unit = unit_label or "transacciones/mes"
        be_cases_prob = math.ceil(fixed_opex.probable / max(100.0, contrib_margin.probable))
        be_cases_min = math.ceil(fixed_opex.min / max(100.0, contrib_margin.max))
        be_cases_max = math.ceil(fixed_opex.max / max(100.0, contrib_margin.min))
        break_even_cases = RangeEstimate(min=be_cases_min, probable=be_cases_prob, max=be_cases_max, unit=clean_unit)

        base_leads_m1 = 220 if ticket_a_prob < 20_000 else (80 if ticket_a_prob > 250_000 else 180)

        # Simulación Monte Carlo multivariable correlacionada (5,000 corridas, semilla configurable, BK-17)
        mc_runs = 5000
        seed_val = int(monte_carlo_seed)
        rng = np.random.default_rng(seed_val)

        # Cópula gaussiana para 8 variables con correlaciones declaradas
        corr_matrix = np.eye(8, dtype=float)
        # idx: 0=cpl, 1=conv, 2=ticket, 3=var_cost_pct, 4=opex, 5=attach, 6=churn, 7=growth
        corr_matrix[0, 1] = corr_matrix[1, 0] = -0.35  # mayor CPL -> menor conversión
        corr_matrix[2, 1] = corr_matrix[1, 2] = -0.30  # mayor ticket -> menor conversión
        corr_matrix[7, 6] = corr_matrix[6, 7] = -0.25  # mayor crecimiento orgánico -> menor churn
        chol = np.linalg.cholesky(corr_matrix)
        z_indep = rng.standard_normal((mc_runs, 8))
        z_corr = z_indep @ chol.T
        u_corr = 1.0 / (1.0 + np.exp(-1.702 * z_corr))

        cpl_samples = self._triangular_ppf(u_corr[:, 0], cpl.min, cpl.probable, cpl.max)
        conv_samples = self._triangular_ppf(u_corr[:, 1], conv.min, conv.probable, conv.max)
        ticket_samples = self._triangular_ppf(u_corr[:, 2], ticket_a.min, ticket_a.probable, ticket_a.max)
        var_pct_samples = self._triangular_ppf(
            u_corr[:, 3],
            max(0.08, base_var_cost_pct * 0.65),
            base_var_cost_pct,
            min(0.85, base_var_cost_pct * 1.45),
        )
        opex_samples = self._triangular_ppf(u_corr[:, 4], fixed_opex.min, fixed_opex.probable, fixed_opex.max)
        attach_samples = self._triangular_ppf(
            u_corr[:, 5],
            max(0.02, attach_rate * 0.50),
            attach_rate,
            min(0.65, attach_rate * 1.55),
        )
        churn_samples = self._triangular_ppf(
            u_corr[:, 6],
            max(0.01, base_churn * 0.50),
            base_churn,
            min(0.45, base_churn * 1.75),
        )
        growth_samples = self._triangular_ppf(u_corr[:, 7], 0.05, 0.11, 0.17)

        leads_paths = np.zeros((mc_runs, 24), dtype=int)
        cases_a_paths = np.zeros((mc_runs, 24), dtype=int)
        cases_b_paths = np.zeros((mc_runs, 24), dtype=int)
        rev_paths = np.zeros((mc_runs, 24), dtype=float)
        mkt_paths = np.zeros((mc_runs, 24), dtype=float)
        ebitda_paths = np.zeros((mc_runs, 24), dtype=float)
        cum_cash_paths = np.zeros((mc_runs, 24), dtype=float)
        rev_24m_samples = np.zeros(mc_runs, dtype=float)
        cases_24m_samples = np.zeros(mc_runs, dtype=float)
        be_month_samples = np.full(mc_runs, 99, dtype=int)

        running_cash = np.zeros(mc_runs, dtype=float)
        retained_vec = np.zeros(mc_runs, dtype=float)
        var_cost_vec = ticket_samples * var_pct_samples
        for m in range(1, 25):
            leads_m = np.rint(base_leads_m1 * ((1.0 + growth_samples) ** (m - 1)))
            new_cases_m = leads_m * conv_samples
            retained_vec = retained_vec * np.maximum(0.0, 1.0 - churn_samples) + new_cases_m * 0.25
            cases_a_m = np.rint(new_cases_m + np.maximum(0.0, retained_vec - new_cases_m * 0.25) * 0.15)
            cases_b_m = np.rint(cases_a_m * attach_samples)
            rev_m = cases_a_m * ticket_samples + cases_b_m * upsell_price
            mkt_m = leads_m * cpl_samples
            var_m = cases_a_m * var_cost_vec + cases_b_m * upsell_var_cost
            ebitda_m = rev_m - mkt_m - var_m - opex_samples
            running_cash = running_cash + ebitda_m

            leads_paths[:, m - 1] = leads_m.astype(int)
            cases_a_paths[:, m - 1] = cases_a_m.astype(int)
            cases_b_paths[:, m - 1] = cases_b_m.astype(int)
            rev_paths[:, m - 1] = rev_m
            mkt_paths[:, m - 1] = mkt_m
            ebitda_paths[:, m - 1] = ebitda_m
            cum_cash_paths[:, m - 1] = running_cash
            rev_24m_samples += rev_m
            cases_24m_samples += cases_a_m
            be_mask = (be_month_samples == 99) & (ebitda_m >= 0)
            be_month_samples[be_mask] = m

        ending_cash_arr = cum_cash_paths[:, -1]
        p10_target, p50_target, p90_target = [
            float(v) for v in np.percentile(ending_cash_arr, [10, 50, 90])
        ]

        # Derivar escenarios conservador / base / optimista directamente de la corrida Monte Carlo correspondiente (sin ruta paralela)
        scenario_summaries: List[Dict[str, Any]] = []
        base_monthly_details: List[Dict[str, Any]] = []
        monthly_rows: List[Dict[str, Any]] = []
        quarterly_rows: List[Dict[str, Any]] = []
        cum_cash = 0.0
        break_even_month: Optional[int] = None
        base_params: Dict[str, float] = {
            "growth": 0.11,
            "conv": conv.probable,
            "attach": attach_rate,
            "ticket": ticket_a.probable,
            "cpl": cpl.probable,
            "var_cost": var_cost_a.probable,
            "opex": fixed_opex.probable,
            "churn": base_churn,
        }

        def _extract_run_trajectory(run_idx: int) -> tuple[float, int, float, Optional[int], Optional[int], List[Dict[str, Any]]]:
            monthly_details: List[Dict[str, Any]] = []
            op_be_month: Optional[int] = None
            for m_idx in range(24):
                eb_val = round(float(ebitda_paths[run_idx, m_idx]), 2)
                cc_val = round(float(cum_cash_paths[run_idx, m_idx]), 2)
                if op_be_month is None and eb_val >= 0:
                    op_be_month = m_idx + 1
                monthly_details.append(
                    {
                        "month": m_idx + 1,
                        "leads": int(leads_paths[run_idx, m_idx]),
                        "cases_a": int(cases_a_paths[run_idx, m_idx]),
                        "cases_b": int(cases_b_paths[run_idx, m_idx]),
                        "revenue": round(float(rev_paths[run_idx, m_idx]), 2),
                        "marketing_spend": round(float(mkt_paths[run_idx, m_idx]), 2),
                        "ebitda": eb_val,
                        "cumulative_cash": cc_val,
                    }
                )
            cum_series = cum_cash_paths[run_idx, :]
            cum_be_month: Optional[int] = None
            if float(cum_series[-1]) >= 0:
                for m_idx in range(24):
                    if bool(np.all(cum_series[m_idx:] >= 0)):
                        cum_be_month = m_idx + 1
                        break
            end_cash = round(float(cum_series[-1]), 2)
            total_cases = int(np.sum(cases_a_paths[run_idx, :]))
            total_rev = round(float(np.sum(rev_paths[run_idx, :])), 2)
            return end_cash, total_cases, total_rev, op_be_month, cum_be_month, monthly_details

        for sc in self.SCENARIOS:
            target_val = {"conservador": p10_target, "base": p50_target, "optimista": p90_target}[sc["name"]]
            idx_rep = int(np.argmin(np.abs(ending_cash_arr - target_val)))
            sc_growth = float(growth_samples[idx_rep])
            sc_conv = float(conv_samples[idx_rep])
            sc_attach = float(attach_samples[idx_rep])
            sc_ticket = float(ticket_samples[idx_rep])
            sc_cpl = float(cpl_samples[idx_rep])
            sc_var_cost = float(var_cost_vec[idx_rep])
            sc_opex = float(opex_samples[idx_rep])
            sc_churn = float(churn_samples[idx_rep])

            sc_cum, sc_cases_24m, sc_rev_24m, sc_be_month, sc_cum_be_month, sc_monthly_details = _extract_run_trajectory(idx_rep)

            scenario_summaries.append(
                {
                    "scenario": sc["name"],
                    "percentile": sc["percentile"],
                    "probability_pct": sc["probability_pct"],
                    "run_index": idx_rep,
                    "total_cases_a_24m": sc_cases_24m,
                    "total_revenue_24m": sc_rev_24m,
                    "ending_cumulative_cash": sc_cum,
                    "break_even_month": sc_be_month,
                    "cumulative_break_even_month": sc_cum_be_month,
                }
            )

            if sc["name"] == "base":
                base_monthly_details = list(sc_monthly_details)
                monthly_rows = base_monthly_details[:12]
                cum_cash = sc_cum
                break_even_month = sc_be_month
                base_params = {
                    "growth": sc_growth,
                    "conv": sc_conv,
                    "attach": sc_attach,
                    "ticket": sc_ticket,
                    "cpl": sc_cpl,
                    "var_cost": sc_var_cost,
                    "opex": sc_opex,
                    "churn": sc_churn,
                }
                for q_idx in range(4):
                    start_m = 12 + q_idx * 3
                    chunk = sc_monthly_details[start_m : start_m + 3]
                    quarterly_rows.append(
                        {
                            "quarter": f"Q{5 + q_idx} (M{start_m + 1}-M{start_m + 3})",
                            "leads": sum(x["leads"] for x in chunk),
                            "cases_a": sum(x["cases_a"] for x in chunk),
                            "cases_b": sum(x["cases_b"] for x in chunk),
                            "revenue": round(sum(x["revenue"] for x in chunk), 2),
                            "marketing_spend": round(sum(x["marketing_spend"] for x in chunk), 2),
                            "ebitda": round(sum(x["ebitda"] for x in chunk), 2),
                            "ending_cumulative_cash": chunk[-1]["cumulative_cash"],
                        }
                    )

        # Sensibilidad determinística real (reejecutando el modelo de 24 meses desde los parámetros del escenario base P50)
        conv_shock_cash, _, _, _, _ = self._simulate_24m(
            base_leads_m1=base_leads_m1,
            growth_monthly=base_params["growth"],
            eff_conv=base_params["conv"] * 0.70,
            attach_rate=base_params["attach"],
            ticket_prob=base_params["ticket"],
            upsell_price=upsell_price,
            eff_cpl=base_params["cpl"],
            var_cost_prob=base_params["var_cost"],
            upsell_var_cost=upsell_var_cost,
            fixed_opex_prob=base_params["opex"],
            monthly_churn=base_params["churn"],
        )
        cpl_shock_cash, _, _, _, _ = self._simulate_24m(
            base_leads_m1=base_leads_m1,
            growth_monthly=base_params["growth"],
            eff_conv=base_params["conv"],
            attach_rate=base_params["attach"],
            ticket_prob=base_params["ticket"],
            upsell_price=upsell_price,
            eff_cpl=base_params["cpl"] * 1.50,
            var_cost_prob=base_params["var_cost"],
            upsell_var_cost=upsell_var_cost,
            fixed_opex_prob=base_params["opex"],
            monthly_churn=base_params["churn"],
        )
        opex_shock_cash, _, _, _, _ = self._simulate_24m(
            base_leads_m1=base_leads_m1,
            growth_monthly=base_params["growth"],
            eff_conv=base_params["conv"],
            attach_rate=base_params["attach"],
            ticket_prob=base_params["ticket"],
            upsell_price=upsell_price,
            eff_cpl=base_params["cpl"],
            var_cost_prob=base_params["var_cost"],
            upsell_var_cost=upsell_var_cost,
            fixed_opex_prob=base_params["opex"] * 1.20,
            monthly_churn=base_params["churn"],
        )
        sensitivity = [
            {
                "shock_name": "conversión -30%",
                "impact_factor": 0.70,
                "estimated_24m_cash": round(conv_shock_cash, 2),
                "severity": "alta",
            },
            {
                "shock_name": "CPL +50%",
                "impact_factor": 1.50,
                "estimated_24m_cash": round(cpl_shock_cash, 2),
                "severity": "media-alta",
            },
            {
                "shock_name": "OPEX +20% (estrés operativo y cumplimiento)",
                "impact_factor": 1.20,
                "estimated_24m_cash": round(opex_shock_cash, 2),
                "severity": "media",
            },
        ]

        regulatory_warnings = [
            {
                "code": "COL_CONSUMER_PROTECTION",
                "norm": "Ley 1480 de 2011 (Estatuto del Consumidor)",
                "warning": "Prohibida la publicidad engañosa o promesas no verificables; informar precios totales, comisiones, alcance, garantías y derecho de retracto de forma clara y por escrito.",
            },
            {
                "code": "COL_DATA_PROTECTION",
                "norm": "Ley Estatutaria 1581 de 2012 (Habeas Data)",
                "warning": "Autorización previa, expresa e informada del titular para el tratamiento de datos personales capturados por WhatsApp, formularios web o plataformas digitales.",
            },
            {
                "code": "COL_COMMERCIAL_FORMALIZATION",
                "norm": "Código de Comercio y Estatuto Tributario (NIT / RUT)",
                "warning": "Identificación comercial verificable (NIT visible), facturación o soporte formal de pago y términos y condiciones claros para mitigar desconfianza en el mercado colombiano.",
            },
            {
                "code": "COL_SECTOR_COMPLIANCE",
                "norm": "Cumplimiento Regulatorio Sectorial (SFC / SIC / Sector Aplicable)",
                "warning": "Validar requisitos específicos de la industria antes de escalar (ej. pasarelas de pago vigiladas si hay custodia de fondos de terceros, permisos sanitarios o habilitaciones profesionales).",
            },
        ]

        # LTV, CAC, Payback y Semáforo Financiero (V3 §11.4, V-07, V-08)
        monthly_repeat_rate = 1.6 if ticket_a_prob < 25_000 else (1.25 if attach_rate >= 0.15 else 1.0)
        expected_months_active = 6.0 if monthly_repeat_rate > 1.0 else 1.0
        first_order_mc = round(ticket_a.probable - var_cost_a.probable, 2)
        ltv_min = round(max(100.0, contrib_margin.min * max(1.0, expected_months_active * 0.65)), 2)
        ltv_prob = round(max(100.0, contrib_margin.probable * expected_months_active * monthly_repeat_rate * 0.75), 2)
        ltv_max = round(max(100.0, contrib_margin.max * expected_months_active * monthly_repeat_rate), 2)
        ltv_range = RangeEstimate(min=ltv_min, probable=ltv_prob, max=ltv_max, unit=currency)

        ltv_cac_prob = round(ltv_range.probable / max(1.0, cpa.probable), 2)
        ltv_cac_range = RangeEstimate(
            min=round(ltv_range.min / max(1.0, cpa.max), 2),
            probable=ltv_cac_prob,
            max=round(ltv_range.max / max(1.0, cpa.min), 2),
            unit="ratio",
        )
        monthly_mc_per_customer = max(1.0, contrib_margin.probable * monthly_repeat_rate)
        payback_months = RangeEstimate(
            min=round(cpa.min / max(1.0, contrib_margin.max * monthly_repeat_rate), 2),
            probable=round(cpa.probable / monthly_mc_per_customer, 2),
            max=round(cpa.max / max(1.0, contrib_margin.min), 2),
            unit="meses",
        )
        cac_exceeds_first_mc = cpa.probable > first_order_mc
        has_proven_recurrence = monthly_repeat_rate > 1.0
        if ltv_cac_prob >= 3.0 and payback_months.probable <= 12.0 and contrib_margin.probable > 0:
            financial_semaphore = "verde"
        elif ltv_cac_prob >= 1.0 and contrib_margin.probable > 0:
            financial_semaphore = "ambar"
        else:
            financial_semaphore = "rojo"

        # Tabla de conciliación precio -> mix -> ingreso por unidad -> CV -> MC (V3 §11.6, V-05)
        blended_rev_per_unit = round(ticket_a.probable + attach_rate * upsell_price, 2)
        blended_cv_per_unit = round(var_cost_a.probable + attach_rate * upsell_var_cost, 2)
        reconciliation_table = {
            "primary_price_cop": round(ticket_a.probable, 2),
            "upsell_attach_rate": attach_rate,
            "upsell_price_cop": round(upsell_price, 2),
            "blended_revenue_per_unit_cop": blended_rev_per_unit,
            "blended_variable_cost_per_unit_cop": blended_cv_per_unit,
            "contribution_margin_cop": round(contrib_margin.probable, 2),
            "mix_explanation": (
                f"Ingreso unitario combinado = oferta principal (COP {int(ticket_a.probable):,}) "
                f"+ {int(attach_rate * 100)}% de adopción en nivel extendido (COP {int(upsell_price):,})."
            ),
        }

        min_cash_p10 = float(np.percentile(np.min(cum_cash_paths, axis=1), 10))
        funding_need = round(max(0.0, -min_cash_p10) + 3.0 * fixed_opex.probable, 2)
        rev_p10, rev_p50, rev_p90 = [float(v) for v in np.percentile(rev_24m_samples, [10, 50, 90])]
        prob_neg_cash = round(float(np.mean(ending_cash_arr < 0)), 4)

        monte_carlo_summary = {
            "runs": mc_runs,
            "seed": seed_val,
            "sampled_variables": [
                "cpl",
                "conv_rate",
                "avg_ticket_cop",
                "variable_cost_pct",
                "fixed_opex_monthly_cop",
                "attach_rate",
                "monthly_churn",
                "organic_growth_rate",
            ],
            "correlations_applied": {
                "cpl_vs_conv": -0.35,
                "ticket_vs_conv": -0.30,
                "growth_vs_churn": -0.25,
            },
            "revenue_24m_percentiles": {
                "p10": round(rev_p10, 2),
                "p50": round(rev_p50, 2),
                "p90": round(rev_p90, 2),
            },
            "ending_cash_percentiles": {
                "p10": round(p10_target, 2),
                "p50": round(p50_target, 2),
                "p90": round(p90_target, 2),
            },
            "scenario_run_indices": {s["scenario"]: s["run_index"] for s in scenario_summaries},
            "prob_break_even_before_m24": round(float(np.mean(be_month_samples <= 24)), 4),
            "prob_negative_ending_cash": prob_neg_cash,
            "prob_negative_cash": prob_neg_cash,
            "funding_need_cop": funding_need,
            "break_even_thresholds": {
                "max_viable_cpa_cop": round(ltv_range.probable / 1.5, 2),
                "min_viable_conversion_rate": round(cpl.probable / max(1.0, ltv_range.probable / 1.5), 4),
            },
        }

        base_scenario = next(s for s in scenario_summaries if s["scenario"] == "base")
        min_cash_row = min(base_monthly_details, key=lambda r: r["cumulative_cash"])
        cac_and_margin = {
            "primary_price_cop": round(ticket_a.probable, 2),
            "variable_cost_service_a_cop": round(var_cost_a.probable, 2),
            "first_order_contribution_margin_cop": first_order_mc,
            "blended_contribution_margin_cop": round(contrib_margin.probable, 2),
            "cac_cop": round(cpa.probable, 2),
            "cac_exceeds_first_order_margin": cac_exceeds_first_mc,
            "cac_payback_months": round(payback_months.probable, 2),
            "payback_unit": "meses",
            "payback_definition": (
                f"Meses de margen de contribución recurrente ({monthly_repeat_rate}x/mes) "
                "necesarios para recuperar el CAC probable (CPA = CPL / conversión)."
            ),
            "ltv_cop": round(ltv_range.probable, 2),
            "ltv_cac_ratio": ltv_cac_prob,
        }
        monthly_operating_flow_summary = {
            "definition": "Flujo operativo mensual (EBITDA = Ingresos - Marketing - Costos Variables - OPEX Fijo)",
            "unit": f"{currency}/mes",
            "m1_ebitda_cop": base_monthly_details[0]["ebitda"],
            "m12_ebitda_cop": base_monthly_details[11]["ebitda"],
            "m24_ebitda_cop": base_monthly_details[23]["ebitda"],
            "min_monthly_ebitda_cop": min(r["ebitda"] for r in base_monthly_details),
            "max_monthly_ebitda_cop": max(r["ebitda"] for r in base_monthly_details),
        }
        cumulative_cash_summary = {
            "definition": "Saldo acumulado de caja desde Mes 1 hasta Mes 24 en la trayectoria base (P50)",
            "unit": currency,
            "m1_cash_cop": base_monthly_details[0]["cumulative_cash"],
            "m12_cash_cop": base_monthly_details[11]["cumulative_cash"],
            "m24_cash_cop": base_monthly_details[23]["cumulative_cash"],
            "min_cash_month": int(min_cash_row["month"]),
            "min_cash_cop": float(min_cash_row["cumulative_cash"]),
        }
        break_even_summary = {
            "monthly_operating_units": int(break_even_cases.probable),
            "monthly_operating_units_unit": clean_unit,
            "monthly_operating_break_even_month": break_even_month,
            "cumulative_cash_break_even_month": base_scenario["cumulative_break_even_month"],
            "monthly_definition": (
                f"Unidades mínimas mensuales ({clean_unit}) para que el margen de contribución cubra el OPEX fijo mensual."
            ),
            "cumulative_definition": (
                "Primer mes de la trayectoria base (P50) desde el cual la caja acumulada es >= 0 "
                "sin volver a caer en déficit (None si cierra M24 en negativo)."
            ),
        }

        price_src_resolved = price_source or (
            "observed_simulation" if (optimal_price_a and float(optimal_price_a) > 0) else "model_default"
        )
        conv_src_resolved = conversion_source or (
            "user_input" if bm_tpl.get("conversion_rate") is not None else "model_default"
        )
        cpl_src = "user_input" if bm_tpl.get("cpl_cop") is not None else "model_default"
        opex_src = "user_input" if opex_from_user else "model_default"
        var_src = "user_input" if var_cost_from_user else "model_default"
        recurrence_src = "user_input" if bm_tpl.get("monthly_repeat_rate") is not None else "model_default"
        churn_src = "user_input" if churn_from_user else "model_default"
        growth_src = "user_input" if bm_tpl.get("lead_growth_monthly") is not None else "model_default"
        upsell_src = "user_input" if upsell_from_user else "model_default"

        assumptions_provenance = [
            {
                "parameter": "precio_principal_cop",
                "value": round(ticket_a.probable, 2),
                "unit": currency,
                "source_type": price_src_resolved,
                "detail": "Óptimo económico de encuesta/econometría o referencia del proyecto.",
            },
            {
                "parameter": "conversion_embudo",
                "value": round(conv.probable, 4),
                "unit": "ratio",
                "source_type": conv_src_resolved,
                "detail": "Tasa global de conversión descubrimiento -> adopción usada como mediana.",
            },
            {
                "parameter": "cpl_referencia_cop",
                "value": round(cpl.probable, 2),
                "unit": f"{currency}/lead",
                "source_type": cpl_src,
                "detail": "Costo por lead parametrizado según banda de ticket.",
            },
            {
                "parameter": "opex_fijo_mensual_cop",
                "value": round(fixed_opex.probable, 2),
                "unit": f"{currency}/mes",
                "source_type": opex_src,
                "detail": "Gasto operativo fijo mensual del estudio o valor base por defecto.",
            },
            {
                "parameter": "costo_variable_unitario_cop",
                "value": round(var_cost_a.probable, 2),
                "unit": f"{currency}/unidad",
                "source_type": var_src,
                "detail": "Costo variable directo unitario o porcentaje paramétrico sobre ticket.",
            },
            {
                "parameter": "recurrencia_mensual_esperada",
                "value": round(monthly_repeat_rate, 2),
                "unit": "x/mes",
                "source_type": recurrence_src,
                "detail": "Multiplicador de recompra mensual empleado para LTV y Payback.",
            },
            {
                "parameter": "churn_mensual",
                "value": round(base_churn, 4),
                "unit": "ratio/mes",
                "source_type": churn_src,
                "detail": "Tasa mensual de pérdida de cohorte retenida.",
            },
            {
                "parameter": "crecimiento_leads_mensual",
                "value": 0.11,
                "unit": "ratio/mes",
                "source_type": growth_src,
                "detail": "Tasa mensual de expansión de leads en simulación M1–M24 (triangular 5%/11%/17%).",
            },
            {
                "parameter": "upsell_precio_cop",
                "value": round(upsell_price, 2),
                "unit": f"{currency} (attach {round(attach_rate * 100, 1)}%)",
                "source_type": upsell_src,
                "detail": "Precio de oferta complementaria y tasa de adopción adjunta.",
            },
        ]

        return {
            "status": "ok",
            "currency": currency,
            "financial_semaphore": financial_semaphore,
            "cac_exceeds_first_margin": cac_exceeds_first_mc,
            "has_provenance": True,
            "has_proven_recurrence": has_proven_recurrence,
            "reconciliation_table": reconciliation_table,
            "cac_and_margin": cac_and_margin,
            "monthly_operating_flow_summary": monthly_operating_flow_summary,
            "cumulative_cash_summary": cumulative_cash_summary,
            "break_even_summary": break_even_summary,
            "assumptions_provenance": assumptions_provenance,
            "monte_carlo": monte_carlo_summary,
            "unit_economics_ranges": {
                "cpl": cpl.to_dict(),
                "conversion_rate": conv.to_dict(),
                "cpa": cpa.to_dict(),
                "ltv": ltv_range.to_dict(),
                "ltv_cac_ratio": ltv_cac_range.to_dict(),
                "payback_months": payback_months.to_dict(),
                "ticket_service_a": ticket_a.to_dict(),
                "variable_cost_service_a": var_cost_a.to_dict(),
                "contribution_margin_blended": contrib_margin.to_dict(),
                "fixed_monthly_opex": fixed_opex.to_dict(),
                "break_even_cases": break_even_cases.to_dict(),
                "break_even_cases_per_month": break_even_cases.to_dict(),
                "break_even_month_base": break_even_month,
            },
            "scenarios": scenario_summaries,
            "scenario_probabilities_sum_pct": sum(s["probability_pct"] for s in scenario_summaries),
            "projection_24m": {
                "monthly_m1_m12": monthly_rows,
                "monthly_m1_m24": base_monthly_details,
                "quarterly_m13_m24": quarterly_rows,
                "base_ending_cumulative_cash": round(cum_cash, 2),
            },
            "sensitivity_analysis": sensitivity,
            "regulatory_and_legal_warnings": regulatory_warnings,
        }
