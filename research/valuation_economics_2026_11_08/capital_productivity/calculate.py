import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from intel_research.model import CORE_RATE, SHARES_B, apv, close_cash


def calculate() -> dict:
    active = json.loads((ROOT / "data/active_case.json").read_text())
    base = {int(k): v for k, v in active["annual_rows"].items()}
    source_inputs = json.loads((OUT / "source_inputs.json").read_text())
    periods = {}
    stock = source_inputs["intel_Q3_2026"]["net_PPE_B"]
    stock_rows = []
    for y, row in base.items():
        stock += row["physical_capex_B"] - row["DA_B"]
        stock_rows.append({"year": y, "net_fixed_stock_proxy_B": stock,
                           "external_revenue_to_net_fixed_stock_proxy": row["consolidated_revenue_B"] / stock})
    for first, last in [(2027, 2030), (2031, 2034), (2031, 2040)]:
        periods[f"{first}_{last}"] = {
            key: sum(base[y][key] for y in range(first, last + 1))
            for key in ["physical_capex_B", "DA_B", "WC_cash_use_B", "net_operating_investment_B"]
        }
        periods[f"{first}_{last}"]["net_fixed_investment_B"] = (
            periods[f"{first}_{last}"]["physical_capex_B"] - periods[f"{first}_{last}"]["DA_B"])

    cohorts = []
    for equipment_share in [0.6, 0.8]:
        for equipment_life in [5, 8]:
            for facility_life in [20, 25]:
                residuals = {}
                for endpoint in [2030, 2031, 2035, 2040]:
                    equipment = facility = 0.0
                    for y in range(2027, 2031):
                        capex = base[y]["physical_capex_B"]
                        age = endpoint - y + 0.5
                        equipment += capex * equipment_share * max(1 - age / equipment_life, 0)
                        facility += capex * (1 - equipment_share) * max(1 - age / facility_life, 0)
                    residuals[str(endpoint)] = {"equipment_net_book_B": equipment,
                                                "facility_net_book_B": facility,
                                                "total_net_book_B": equipment + facility}
                cohorts.append({"equipment_share": equipment_share, "equipment_life": equipment_life,
                                "facility_life": facility_life, "residuals": residuals})

    sensitivities = []
    cases = [
        ("capital_heavy_060_through2040", 0.6, 2040),
        ("finite_reserve_100_through2034", 1.0, 2034),
        ("better_productivity_100_through2040", 1.0, 2040),
        ("stretch_120_through2040", 1.2, 2040),
        ("physical_growth_zero_through2040_not_investable", 10.0, 2040),
        ("net_growth_zero_through2040_invalid_upper_bound", None, 2040),
        ("permanent_100_separate_hypothesis", 1.0, 2041),
        ("permanent_120_separate_hypothesis", 1.2, 2041),
    ]
    for name, turnover, last in cases:
        rows = copy.deepcopy(base)
        savings = {}
        for y in range(2031, last + 1):
            growth = rows[y]["host_capital_revenue_B"] - rows[y - 1]["host_capital_revenue_B"]
            savings[y] = growth * (1 / 0.8 - (1 / turnover if turnover else 0))
            rows[y]["physical_capex_B"] -= savings[y]
            close_cash(rows[y])
        result = {"name": name, "host_turnover": turnover, "last_changed_year": last,
                  "annual_capex_savings_B": savings,
                  "finite_2031_2040_savings_B": sum(v for y, v in savings.items() if y <= 2040),
                  "capex_2031_B": rows[2031]["physical_capex_B"],
                  "capex_2040_B": rows[2040]["physical_capex_B"],
                  "terminal_implied_incremental_return_not_capitalized_RD_ROIC":
                  0.03 * rows[2041]["NOPAT_B"] / rows[2041]["net_operating_investment_B"]}
        for endpoint in [2026, 2030]:
            value = apv(rows, active, CORE_RATE, endpoint)
            result[f"dec{endpoint}_price_USD"] = value["price_USD"]
            result[f"dec{endpoint}_change_USD"] = value["price_USD"] - active["values"][str(endpoint)]["price_USD"]
        if last <= 2040:
            direct = sum(s / (1 + CORE_RATE) ** (y - 2026) for y, s in savings.items()) / SHARES_B
            assert abs(result["dec2026_change_USD"] - direct) < 1e-10
            assert rows[2041] == base[2041]
        assert all(rows[y] == base[y] for y in range(2027, 2031))
        assert all(row["physical_capex_B"] > 0 for row in rows.values())
        sensitivities.append(result)

    peers = {}
    for company, r in source_inputs["manufacturer_2025"].items():
        peers[company] = {
            "revenue_to_net_PPE": r["revenue"] / r["net_PPE"],
            "revenue_to_in_service_net_PPE": r["revenue"] / (r["net_PPE"] - r["net_CIP"]),
            "net_CIP_to_net_PPE": r["net_CIP"] / r["net_PPE"],
            "revenue_to_in_service_gross_PPE": r["revenue"] / (r["gross_PPE"] - r["gross_CIP"]),
        }
    history = source_inputs["intel_2020_historical"]
    net_flow = sum(history["cash_capex_including_NAND_B"]) - sum(history["physical_depreciation_B"]) + sum(history["selected_WC_cash_use_B"])
    historical_capital = {
        y: r["equity_B"] + r["debt_B"] - r["cash_short_and_trading_B"]
        for y, r in history["balance_sheet"].items()
    }
    historical_operating_capital = {
        y: v - history["balance_sheet"][y]["equity_and_other_longterm_investments_B"]
        for y, v in historical_capital.items()
    }
    nopat = history["EBIT_2020_B"] * 0.82
    historical = {
        "2017_2020_sales_growth_B": history["revenue_B"]["2020"] - history["revenue_B"]["2017"],
        "2018_2020_net_fixed_plus_selected_WC_B": net_flow,
        "flow_turnover": (history["revenue_B"]["2020"] - history["revenue_B"]["2017"]) / net_flow,
        "flow_turnover_with_acquisitions": (history["revenue_B"]["2020"] - history["revenue_B"]["2017"]) / (net_flow + sum(history["acquisitions_net_cash_B"])),
        "annual_revenue_to_net_PPE": {y: rev / history["net_PPE_including_NAND_held_for_sale_B"][y] for y, rev in history["revenue_B"].items()},
        "normalized_2020_NOPAT_at18pct_B": nopat,
        "2019_2020_average_equity_plus_debt_minus_liquid_B": sum(historical_capital.values()) / 2,
        "2019_2020_average_also_subtract_nonoperating_investments_B": sum(historical_operating_capital.values()) / 2,
        "NOPAT_on_first_capital_proxy": nopat / (sum(historical_capital.values()) / 2),
        "NOPAT_on_second_capital_proxy": nopat / (sum(historical_operating_capital.values()) / 2),
        "scope": "Book-capital return controls, not fully reconstructed operating ROIC: R&D expensed; goodwill included; lease/pension/tax/operating-cash classifications are not separately reconstructed. Uniform 18% ordinary tax is an analyst normalization, not actual reported tax."
    }
    capital_step = {
        "capex_change_B": base[2031]["physical_capex_B"] - base[2030]["physical_capex_B"],
        "DA_change_B": base[2031]["DA_B"] - base[2030]["DA_B"],
        "net_investment_change_B": base[2031]["net_operating_investment_B"] - base[2030]["net_operating_investment_B"],
        "less_WC_change_B": base[2030]["WC_cash_use_B"] - base[2031]["WC_cash_use_B"],
        "2030_total_incremental_sales_to_net_investment": (base[2030]["consolidated_revenue_B"] - base[2029]["consolidated_revenue_B"]) / base[2030]["net_operating_investment_B"],
        "2031_total_incremental_sales_to_net_investment": (base[2031]["consolidated_revenue_B"] - base[2030]["consolidated_revenue_B"]) / base[2031]["net_operating_investment_B"],
    }
    capital_step["one_year_2031_level_capex_PV26_per_share"] = capital_step["capex_change_B"] / (1 + CORE_RATE) ** 5 / SHARES_B
    return {
        "date": "2026-11-08", "unit": "USD billions unless stated; TSMC peer stock inputs are NTD billions",
        "input_hashes": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in
                         [ROOT / "data/active_case.json", ROOT / "src/intel_research/model.py", OUT / "source_inputs.json"]},
        "period_totals": periods, "stock_proxy_rows": stock_rows,
        "stock_proxy_caveat": "September 2026 starting balance; Q4 2026 omitted. Cash physical capex minus total D&A is not GAAP PP&E additions minus depreciation. Not a reconstructed balance sheet or spare-capacity estimate.",
        "cohort_assumptions": "Illustrative 2027–30 physical capex enters service midyear; 60–80% equipment, 5–8-year equipment lives, 20–25-year facility lives. No claim these mixes or service dates are observed. Zero net book value does not imply zero remaining useful physical capacity.",
        "cohort_results": cohorts,
        "cohort_ranges": {str(y): {"min_total_net_book_B": min(x["residuals"][str(y)]["total_net_book_B"] for x in cohorts),
                                    "max_total_net_book_B": max(x["residuals"][str(y)]["total_net_book_B"] for x in cohorts)}
                          for y in [2030, 2031, 2035, 2040]},
        "peer_stock_ratios_not_marginal_coefficients": peers,
        "intel_historical_capital_controls": historical,
        "2030_2031_capex_step_bridge": capital_step,
        "sensitivity_convention": "Change host capital only. Packaging, revenues, EBIT, D&A, working capital, minorities, leases and claims unchanged. Finite qualifying project basis of $5B/$2B in 2031/32 is preserved inside the remaining capex budget; no extra credit. These are marginal cash controls, not fully re-estimated economic scenarios.",
        "sensitivities": sensitivities,
        "checks": {"shared_model_modified": False, "base_values_reproduced": all(abs(apv(base, active, CORE_RATE, y)["price_USD"] - active["values"][str(y)]["price_USD"]) < 1e-10 for y in [2026, 2030]),
                   "finite_PV_changes_independently_reconciled": True, "all_finite_cases_terminal_unchanged": True},
    }


if __name__ == "__main__":
    result = calculate()
    (OUT / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"period_totals": result["period_totals"], "cohort_ranges": result["cohort_ranges"],
                      "checks": result["checks"]}, indent=2))
