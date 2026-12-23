import json
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
ORIGINAL = Path("/Users/thomasou/Documents/Codex/2026-11-02/lo/work/three_hour/active_research/intel_competition_screen_2026_11_04")
active = json.loads((ROOT / "data/active_case.json").read_text())
cash_policy = json.loads((ORIGINAL / "cash_conversion_policy_2026_11_04.json").read_text())
rows = active["annual_rows"]
treasury = active["treasury"]
shares = 5.51
price = 56.28
rate = 0.10625
growth = 0.03
years = (date(2030, 12, 31) - date(2026, 11, 6)).days / 365.25
base_target = active["values"]["2030"]["price_USD"]


def interest_projection(annual_yield: float) -> dict:
    delta = 0.0
    projection = []
    for year in range(2027, 2031):
        original = treasury[str(year)]
        tax = rows[str(year)]["tax_rate"]
        opening = original["opening_cash_B"] + delta
        closing_without_interest = original["ending_cash_B"] + delta - (1 - tax)
        income = annual_yield * (opening + closing_without_interest) / 2 / (1 - annual_yield * (1 - tax) / 2)
        closing = closing_without_interest + income * (1 - tax)
        delta = closing - original["ending_cash_B"]
        projection.append({"year": year, "interest_income_B": income, "closing_economic_cash_B": closing})
    return {
        "annual_yield": annual_yield,
        "annual_projection": projection,
        "2030_cash_delta_B": delta,
        "2030_target_delta_USD": delta / shares,
        "2030_target_USD": base_target + delta / shares,
        "annualized_return": ((base_target + delta / shares) / price) ** (1 / years) - 1,
        "2026_DCF_increment_credited_USD": 0,
    }


requirements = []
for hurdle in (0.12, 0.15):
    target = price * (1 + hurdle) ** years
    gap = (target - base_target) * shares
    cash31 = gap * (rate - growth)
    examples = []
    for margin in (0.20, 0.25, 0.30):
        cash_margin = margin * (1 - 0.18) - growth / 0.8
        value_per_revenue = cash_margin * (1 + growth) / (rate - growth)
        examples.append({
            "incremental_consolidated_EBIT_margin": margin,
            "tax_rate": 0.18,
            "sales_to_net_investment": 0.8,
            "2030_sales_needed_if_no_incremental_upfront_funding_B": gap / value_per_revenue,
            "2030_sales_needed_if_net_capital_equals_sales_divided_by_0_8_B": gap / (value_per_revenue - 1 / 0.8),
            "2030_target_gain_per10B_sales_with_full_incremental_net_capital_USD": 10 * (value_per_revenue - 1 / 0.8) / shares,
        })
    requirements.append({
        "annualized_return": hurdle,
        "2030_price_needed_USD": target,
        "incremental2030_equity_needed_B": gap,
        "incremental2031_recurring_cash_if_no_upfront_cost_B": cash31,
        "illustrative_business_requirements": examples,
    })

results = {
    "reference_date": "2026-11-06",
    "reference_price_USD": price,
    "years_to_2030": years,
    "base_2030_target_USD": base_target,
    "base_annualized_return": (base_target / price) ** (1 / years) - 1,
    "cash_interest": {
        "disclosed_Q3_2026_income_B": 0.461,
        "annualized_Q3_income_B": 0.461 * 4,
        "original_projection_annual_income_B": 1,
        "fixed_annualized_Q3_income_2030_target_delta_USD": sum((0.461 * 4 - 1) * (1 - rows[str(y)]["tax_rate"]) for y in range(2027, 2031)) / shares,
        "yield_diagnostics": [interest_projection(y) for y in (0.03, 0.035, 0.04)],
        "interpretation": "A treasury projection sensitivity, not additional present value: starting cash is already valued at par. Forecast yield is not fixed by one quarter of interest income. No revision adopted.",
    },
    "capital": {
        "management2026gross_capex_B": 20,
        "model2027gross_capex_B": rows["2027"]["physical_capex_B"],
        "model2027gross_capex_growth": rows["2027"]["physical_capex_B"] / 20 - 1,
        "model2027through2030gross_capex_B": sum(rows[str(y)]["physical_capex_B"] for y in range(2027, 2031)),
        "interpretation": "The existing model already increases 2027 capital spending 52.5%. Management's qualitative 'up strongly' does not establish a different numerical budget. New external wafer production cannot receive free incremental capacity.",
    },
    "substrate_commitment_reconciliation": {
        "issuer_funding_requirement_B": [5.3, 6.1],
        "issuer_payments_by_end2027_B": 3.3,
        "original_WC_envelope_2027through2030_B": cash_policy["USD_B_assumptions"]["cash_working_capital_use_including_supplier_advance_program"],
        "original_policy_boundary": cash_policy["judgments_and_boundaries"]["working_capital"],
        "active_WC_envelope_2027through2030_B": [rows[str(y)]["WC_cash_use_B"] for y in range(2027, 2031)],
        "active_total_WC_envelope_B": sum(rows[str(y)]["WC_cash_use_B"] for y in range(2027, 2031)),
        "classification": "Already included explicitly in the analyst supplier/working-capital envelope, with any owned-PPE part inside the combined capital budget. Not a newly omitted expense. Actual contract-level sufficiency and timing remain unidentifiable from public terms.",
        "additional_cash_deduction_adopted_B": 0,
        "important_boundary": "Do not compare the entire funding commitment only with annual working-capital change and declare it uncovered: timing of prepayment amortization, inventories, payables and cash PPE matters. Conversely, the existence of a large aggregate budget is not proof of supplier-by-supplier coverage. The existing source policy explicitly reserves it once; the filing does not quantify an overrun.",
        "original_policy_path": str(ORIGINAL / "cash_conversion_policy_2026_11_04.json"),
    },
    "external_foundry_requirement": {
        "rate": rate,
        "long_run_growth": growth,
        "no_forecast_claim": "Illustrative break-even valuation algebra, not management guidance, an assigned probability, or a new central case. All revenue and cash must be incremental after eliminating internal sales, duplicated existing packaging profit, incremental corporate cost, and any displaced internal production. Pre2031 ramp profits are assumed zero in the funded diagnostic; actual contracted economics would replace this simplification.",
        "requirements": requirements,
    },
    "conclusion": "No fresh, source-supported cash-flow revision establishes material current mispricing. Interest-income improvement is too small. A genuinely new external-foundry thesis needs contract revenue, margins, required investment and timing that the reviewed disclosures do not supply. Do not use this analysis to relabel Intel as a high-conviction long or short.",
    "shared_model_modified": False,
}
(OUT / "results.json").write_text(json.dumps(results, indent=2) + "\n")
print(json.dumps(results, indent=2))
