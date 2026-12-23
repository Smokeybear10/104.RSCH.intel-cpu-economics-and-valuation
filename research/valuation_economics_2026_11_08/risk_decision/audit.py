import copy
import hashlib
import json
import math
from datetime import date, datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
FILES = {
    "active_case": ROOT / "data/active_case.json",
    "decision_policy": ROOT / "data/decision_policy.json",
    "claims_policy": ROOT / "research/history/intel_competition_screen_2026_11_04/financial_claims_and_treasury_policy_2026_11_04.json",
    "execution_policy": ROOT / "research/history/intel_competition_screen_2026_11_04/root_valuation_execution_policy_v2.json",
}
HASHES = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in FILES.items()}
ACTIVE, POLICY, CLAIMS, EXECUTION = [json.loads(path.read_text()) for path in FILES.values()]
ROWS = {int(y): row for y, row in ACTIVE["annual_rows"].items()}
TREASURY = {int(y): row for y, row in ACTIVE["treasury"].items()}
SHARES, G, OTHER = 5.51, 0.03, 4.502
QUOTE = POLICY["new_reference_price_USD"]
HORIZON = (date.fromisoformat(POLICY["target_date"]) - date.fromisoformat(POLICY["new_reference_date"])).days / 365.25


def balance(year: int) -> tuple[float, float]:
    if year == 2026:
        return ACTIVE["values"]["2026"]["cash_B"], ACTIVE["values"]["2026"]["debt_B"]
    return TREASURY[year]["ending_cash_B"], TREASURY[year]["ending_debt_B"]


def value(year: int, rate: float, rows: dict | None = None) -> dict:
    rows = rows or ROWS
    operating = math.fsum(rows[y]["parent_unlevered_cash_B"] / (1 + rate) ** (y - year) for y in range(year + 1, 2041))
    terminal = rows[2041]["parent_unlevered_cash_B"] / (rate - G) / (1 + rate) ** (2040 - year)
    shield = math.fsum(rows[y]["financing_shield_B"] / (1 + rate) ** (y - year) for y in range(year + 1, 2041))
    shield += rows[2041]["financing_shield_B"] / rate / (1 + rate) ** (2040 - year)
    escrow = math.fsum(TREASURY[y]["escrow_cash_B"] / (1 + rate) ** (y - year) for y in range(year + 1, 2031))
    acquisition = math.fsum(TREASURY[y]["Classiq_cash_B"] / (1 + rate) ** (y - year) for y in range(year + 1, 2031))
    cash, debt = balance(year)
    if rows is not ROWS:
        cash += math.fsum(rows[y]["parent_unlevered_cash_B"] - ROWS[y]["parent_unlevered_cash_B"] for y in range(2027, year + 1))
    risky_pv = operating + terminal + shield + escrow - acquisition
    equity = risky_pv + cash - debt + OTHER
    return {"year": year, "operating_B": operating + terminal, "terminal_B": terminal,
            "shield_B": shield, "net_future_escrow_acquisition_B": escrow - acquisition,
            "risky_PV_B": risky_pv, "cash_B": cash, "debt_B": debt,
            "other_B": OTHER, "equity_B": equity, "price_USD": equity / SHARES}


def carry(rate: float) -> dict:
    values = [value(y, rate) for y in range(2026, 2031)]
    annual = []
    for previous, current in zip(values, values[1:]):
        y = current["year"]
        treasury = TREASURY[y]
        interest = treasury["ordinary_interest_B"] + treasury["capitalized_interest_B"]
        income = treasury["cash_income_B"] * (1 - ROWS[y]["tax_rate"])
        implied_gain = rate * previous["risky_PV_B"] - interest + income
        actual_gain = current["equity_B"] - previous["equity_B"]
        error = actual_gain - implied_gain
        assert abs(error) < 1e-10
        annual.append({"year": y, "opening_equity_B": previous["equity_B"],
                       "opening_risky_PV_B": previous["risky_PV_B"],
                       "risky_value_carry_B": rate * previous["risky_PV_B"],
                       "gross_interest_B": interest, "after_tax_cash_income_B": income,
                       "equity_gain_B": actual_gain, "identity_error_B": error,
                       "implied_equity_price_carry": actual_gain / previous["equity_B"],
                       "cash_gross_income_over_opening_cash": treasury["cash_income_B"] / previous["cash_B"],
                       "interest_over_opening_carrying_debt": interest / previous["debt_B"]})
    opening, closing = values[0], values[-1]
    return {"asset_rate": rate, "annual_values": values, "annual_carry": annual,
            "same_date_fair_value_four_year_CAGR": (closing["price_USD"] / opening["price_USD"]) ** 0.25 - 1,
            "same_date_quote_four_year_CAGR_diagnostic": (closing["price_USD"] / QUOTE) ** 0.25 - 1,
            "actual_quote_date_to_2030_CAGR": (closing["price_USD"] / QUOTE) ** (1 / HORIZON) - 1,
            "quote_over_Dec2026_value": QUOTE / opening["price_USD"] - 1,
            "current_PV_gap_at_Dec2026_boundary_B": QUOTE * SHARES - opening["equity_B"]}


rates = {"core": carry(0.10625), "higher_rate": carry(0.11555)}
credit = {}
for name, r in (("core", 0.10625), ("higher_rate", 0.11555)):
    at_dates = {}
    for endpoint in (2026, 2030):
        finite = math.fsum((ROWS[y]["old_credit_collection_B"] + ROWS[y]["new_credit_collection_B"] - ROWS[y]["credit_basis_loss_tax_B"]) / (1 + r) ** (y - endpoint) for y in range(endpoint + 1, 2042))
        basis = math.fsum(ROWS[y]["credit_basis_loss_tax_B"] / (1 + r) ** (y - endpoint) for y in range(endpoint + 1, 2042))
        at_dates[str(endpoint)] = {"net_future_finite_credit_PV_B": finite,
                                  "net_future_finite_credit_PV_USD_per_share": finite / SHARES,
                                  "remaining_basis_loss_PV_B": basis,
                                  "zero_remaining_basis_loss_ceiling_USD_per_share": basis / SHARES}
    credit[name] = at_dates

terminal_credit = sum(ROWS[2041][k] for k in ("old_credit_collection_B", "new_credit_collection_B", "credit_basis_loss_tax_B"))
assert terminal_credit == 0
assert all(ROWS[y]["old_credit_collection_B"] == ROWS[y]["new_credit_collection_B"] == ROWS[y]["credit_basis_loss_tax_B"] == 0 for y in range(2034, 2042))
shield_errors = []
for year, row in ROWS.items():
    ordinary = 1.6 if year <= 2030 else 0.052 * ACTIVE["values"]["2030"]["debt_B"] - 1
    deduction = min(max(year - 2027, 0), 8) / 8
    expected_shield = row["tax_rate"] * (ordinary + deduction)
    shield_errors.append(abs(expected_shield - row["financing_shield_B"]))
assert max(shield_errors) < 1e-10

# Attribution at one fixed valuation date, not a price target or an expected outcome.
reverse = []
for name, r in (("core", 0.10625), ("higher_rate", 0.11555)):
    current = value(2026, r)
    post2030 = math.fsum(ROWS[y]["parent_unlevered_cash_B"] / (1 + r) ** (y - 2026) for y in range(2031, 2041)) + current["terminal_B"]
    needed = QUOTE * SHARES - current["equity_B"]
    reverse.append({"method": name, "current_value_USD": current["price_USD"],
                    "cash_PV_gap_B": needed,
                    "additional_post2030_cash_fraction_to_equal_quote_at_Dec2026": needed / post2030,
                    "post2030_cash_PV_B": post2030})

low, high = 0.04, 0.20
for _ in range(100):
    mid = (low + high) / 2
    if value(2026, mid)["price_USD"] > QUOTE:
        low = mid
    else:
        high = mid
break_even_rate = (low + high) / 2

output = {
    "created_utc": datetime.now(timezone.utc).isoformat(),
    "scope": "Independent economic identities and disclosure checks; no production input/artifact edits or new expected-case probabilities.",
    "reference_price_USD": QUOTE, "horizon_ACT36525": HORIZON,
    "planning_lag_days": (date(2026, 12, 31) - date.fromisoformat(POLICY["new_reference_date"])).days,
    "rate_cases": rates,
    "identity": "E_t-E_(t-1)=r*[E_(t-1)-C_(t-1)+D_(t-1)-N]-I_t+Y_t*(1-tax_t), with all risky PV components using r, fixed N, no payouts and constant planning shares.",
    "return_interpretation": "CAGR is a conditional price path. At each method's own fair starting value it is valuation carry, not excess return. This identity is an arithmetic consistency check, not proof forecasts are unbiased expectations or that treasury book/face marks satisfy a complete market-consistent equity risk model.",
    "finite_credits": credit,
    "terminal_credit_cash_B": terminal_credit,
    "shield_reconstruction_max_error_B": max(shield_errors),
    "shield_policy": "1.6B ordinary annual interest through2030 plus eight-year recovery of new1B/year capitalized interest; after2030 gross coupon5.2% on37.097B remaining debt, of which1B is capitalized. Level debt and level fully phased financing shield are assumed in perpetuity.",
    "reverse_cash_PV_requirements": reverse,
    "flat_asset_rate_equating_Dec2026_value_to_Nov6_quote": break_even_rate,
    "reverse_requirement_warning": "Different dates. These are conditional mechanical attribution controls, not present fair-value thresholds, required operating forecasts, adopted risk rates or a margin-of-safety policy.",
    "shares": {"planning_B": SHARES, "formula_unrounded_B": 5.315 + 0.132 + (0.063 - 0.005),
               "employee_other_weighted_net_proxy_B": 0.058,
               "one_percent_claim_increase_core_2030_target_USD": rates["core"]["annual_values"][-1]["price_USD"] / 1.01,
               "limit": "58M is weighted treasury-stock-method dilution. The filing does not identify grant-level strike/service/vesting and current moneyness needed to price legacy awards at each date. Fixed5.51B is a disclosed approximation, not a source-verified exact dilution count."},
    "genuine_quantified_new_correction_USD": 0,
    "shared_production_files_changed": False,
    "inputs_unchanged": all(hashlib.sha256(path.read_bytes()).hexdigest() == HASHES[name] for name, path in FILES.items()),
    "input_sha256": HASHES,
}
(OUT / "results.json").write_text(json.dumps(output, indent=2) + "\n")
print(json.dumps({"rates": {name: {k: v for k, v in case.items() if k not in ("annual_values", "annual_carry")} for name, case in rates.items()},
                  "annual_core_carry": rates["core"]["annual_carry"], "credits": credit,
                  "reverse": reverse, "break_even_rate": break_even_rate,
                  "shield_error": max(shield_errors), "inputs_unchanged": output["inputs_unchanged"]}, indent=2))
