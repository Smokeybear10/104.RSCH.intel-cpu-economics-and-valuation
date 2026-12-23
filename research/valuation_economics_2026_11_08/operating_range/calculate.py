import copy
import hashlib
import json
import math
import sys
from itertools import product
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
from intel_research.model import apv, close_cash, delivery_rows, load_inputs


def main() -> None:
    policy = json.loads((HERE / "policy.json").read_text())
    inputs, hashes = load_inputs(ROOT / "data")
    active = inputs["active_case"]
    base = {int(y): row for y, row in active["annual_rows"].items()}
    anchor = policy["base_2026"]
    q4_other = anchor["Q3_Other_DCAI_B"] * (1 + anchor["assumed_Q4_Other_DCAI_sequential_growth"])
    q4_dcai = anchor["Q3_DCAI_B"] * (1 + anchor["assumed_Q4_DCAI_sequential_growth"])
    cpu26 = anchor["YTD_DCAI_B"] - anchor["YTD_Other_DCAI_B"] + q4_dcai - q4_other
    other26 = anchor["YTD_Other_DCAI_B"] + q4_other
    client26 = anchor["YTD_client_B"] + anchor["Q3_CCPG_B"] * (1 + anchor["assumed_Q4_CCPG_sequential_growth"]) - anchor["assumed_Q4_Other_CCPG_B"]
    other_ccpg26 = anchor["YTD_CCPG_B"] - anchor["YTD_client_B"] + anchor["assumed_Q4_Other_CCPG_B"]
    common = policy["common_cash_and_continuation_policy"]
    holding_years = (date(2030, 12, 31) - date(2026, 11, 6)).days / 365.25
    cases = {}
    reproduction = {str(rate): {str(endpoint): apv(base, active, rate, endpoint) for endpoint in [2026, 2030]} for rate in common["rates"]}
    assert abs(reproduction["0.10625"]["2026"]["price_USD"] - active["values"]["2026"]["price_USD"]) < 1e-9
    assert abs(reproduction["0.10625"]["2030"]["price_USD"] - active["values"]["2030"]["price_USD"]) < 1e-9
    for name, spec in policy["cases"].items():
        versions = {}
        for turnover in common["turnover_grid"]:
            rows = copy.deepcopy(base)
            cpu, other, client, other_ccpg = cpu26, other26, client26, other_ccpg26
            share = anchor["global_Intel_CPU_shipment_share"]
            previous_revenue_difference = 0.0
            accumulated_capex_difference = 0.0
            for year in range(2027, 2042):
                row = rows[year]
                if year <= 2030:
                    i = year - 2027
                    unit_multiplier = (1 + spec["market_CPU_unit_growth"][i]) * spec["Intel_CPU_shipment_share"][i] / share
                    cpu *= unit_multiplier * (1 + spec["Intel_CPU_ASP_growth"][i])
                    share = spec["Intel_CPU_shipment_share"][i]
                    other *= 1 + spec["Other_DCAI_growth"][i]
                    client *= ((1 + spec["client_2027_market_units"]) * (1 + spec["client_2027_relative_share_change"]) * (1 + spec["client_2027_ASP_growth"])) if i == 0 else 1 + spec["client_growth_after2027"][i - 1]
                    other_ccpg *= 1 + spec["Other_CCPG_growth"]
                    external = spec["external_foundry_including_packaging_B"][i]
                    cpu_margin, ccpg_margin = spec["CPU_margin"][i], spec["CCPG_margin"][i]
                    foundry_profit = spec["whole_Foundry_EBIT_including_packaging_B"][i]
                    row["physical_capex_B"] = spec["gross_cash_PPE_B"][i]
                    capex_difference = row["physical_capex_B"] - base[year]["physical_capex_B"]
                    row["DA_B"] = base[year]["DA_B"] + accumulated_capex_difference / 8 + capex_difference / 16
                    accumulated_capex_difference += capex_difference
                    row["Intel_CPU_unit_growth"] = unit_multiplier - 1
                    row["Intel_CPU_shipment_share"] = share
                    row["CPU_ASP_growth"] = spec["Intel_CPU_ASP_growth"][i]
                else:
                    phase = min((year - 2031) / 9, 1)
                    margin_phase = min((year - 2030) / 10, 1)
                    growth = lambda first: first + phase * (0.03 - first)
                    dcai_growth = growth(spec["post2030_first_growth_CPU_and_Other_DCAI"])
                    ccpg_growth = growth(spec["post2030_first_growth_CCPG"])
                    cpu *= 1 + dcai_growth
                    other *= 1 + dcai_growth
                    client *= 1 + ccpg_growth
                    other_ccpg *= 1 + ccpg_growth
                    external *= 1 + growth(spec["post2030_first_growth_external_foundry"])
                    cpu_margin = spec["CPU_margin"][-1] + margin_phase * (spec["CPU_margin_2040"] - spec["CPU_margin"][-1])
                    ccpg_margin = spec["CCPG_margin"][-1] + margin_phase * (spec["CCPG_margin_2040"] - spec["CCPG_margin"][-1])
                    initial_ratio = rows[2030]["Foundry_profit_B"] / rows[2030]["Products_revenue_B"]
                    foundry_ratio = initial_ratio + margin_phase * (spec["Foundry_profit_fraction_Products_2040"] - initial_ratio)
                    foundry_profit = foundry_ratio * (cpu + other + client + other_ccpg)
                net_other = common["net_other_revenue_B"] * (1.03 ** max(year - 2030, 0))
                row.update({
                    "CPU_revenue_B": cpu, "Other_DCAI_B": other,
                    "client_revenue_B": client, "Other_CCPG_B": other_ccpg,
                    "DCAI_revenue_B": cpu + other, "CCPG_revenue_B": client + other_ccpg,
                    "Products_revenue_B": cpu + other + client + other_ccpg,
                    "external_foundry_including_packaging_B": external,
                    "legacy_external_Foundry_B": external,
                    "gross_new_packaging_B": 0.0, "shadow_packaging_B": 0.0,
                    "net_new_packaging_B": 0.0, "net_packaging_profit_B": 0.0,
                    "net_All_Other_B": net_other, "All_Other_gross_B": net_other,
                    "All_Other_internal_B": 0.0,
                    "CPU_margin": cpu_margin, "Other_DCAI_margin": spec["Other_DCAI_margin"],
                    "CCPG_margin": ccpg_margin, "Foundry_profit_B": foundry_profit,
                    "Other_profit_less_corporate_B": common["Other_profit_less_corporate_2027_B"] * (1 + common["Other_profit_less_corporate_growth"]) ** (year - 2027),
                })
                row["consolidated_revenue_B"] = row["Products_revenue_B"] + external + net_other
                row["host_capital_revenue_B"] = row["consolidated_revenue_B"]
                row["DCAI_profit_B"] = cpu * cpu_margin + other * spec["Other_DCAI_margin"]
                row["CCPG_profit_B"] = row["CCPG_revenue_B"] * ccpg_margin
                row["DCAI_margin"] = row["DCAI_profit_B"] / row["DCAI_revenue_B"]
                row["EBIT_B"] = sum(row[k] for k in ["DCAI_profit_B", "CCPG_profit_B", "Foundry_profit_B", "Other_profit_less_corporate_B"])
                if year <= 2030:
                    difference = row["consolidated_revenue_B"] - base[year]["consolidated_revenue_B"]
                    row["WC_cash_use_B"] = base[year]["WC_cash_use_B"] + 0.1 * (difference - previous_revenue_difference)
                    previous_revenue_difference = difference
                else:
                    sales_change = row["consolidated_revenue_B"] - rows[year - 1]["consolidated_revenue_B"]
                    row["DA_B"] = 0.2 * row["consolidated_revenue_B"]
                    row["WC_cash_use_B"] = 0.1 * sales_change
                    row["physical_capex_B"] = row["DA_B"] + sales_change / turnover - row["WC_cash_use_B"]
                prior_capex_ratio = min(rows[year - 1]["physical_capex_B"] / base[year - 1]["physical_capex_B"], 1) if year > 2027 else 1
                row["new_credit_collection_B"] = base[year]["new_credit_collection_B"] * prior_capex_ratio
                row["credit_basis_loss_tax_B"] = base[year]["credit_basis_loss_tax_B"] * min(row["physical_capex_B"] / base[year]["physical_capex_B"], 1)
                close_cash(row)
                row["normalized_parent_operating_cash_B"] = row["parent_unlevered_cash_B"] - row["old_credit_collection_B"] - row["new_credit_collection_B"] + row["credit_basis_loss_tax_B"]
                assert row["physical_capex_B"] > 0
                assert abs(row["consolidated_revenue_B"] - row["Products_revenue_B"] - external - net_other) < 1e-9
            cash = active["values"]["2026"]["cash_B"]
            treasury = []
            for year in range(2027, 2031):
                fund = active["treasury"][str(year)]
                owner = fund["owner_cash_B"] + rows[year]["parent_unlevered_cash_B"] - base[year]["parent_unlevered_cash_B"]
                cash += owner + fund["escrow_cash_B"] - fund["Classiq_cash_B"] - fund["principal_B"]
                treasury.append({"year": year, "ending_cash_B": cash, "owner_cash_B": owner})
            values = {}
            for rate in common["rates"]:
                value26, value30 = apv(rows, active, rate, 2026), apv(rows, active, rate, 2030)
                assert abs(cash - value30["cash_B"]) < 1e-8
                values[str(rate)] = {
                    "Dec2026": value26, "Dec2030": value30,
                    "long_price_CAGR_from_Nov6_2026": (value30["price_USD"] / policy["reference_price_USD"]) ** (1 / holding_years) - 1,
                    "price_change_from_Nov6_2026": value30["price_USD"] / policy["reference_price_USD"] - 1,
                    "short_initial_notional_profit_fraction_before_costs": 1 - value30["price_USD"] / policy["reference_price_USD"],
                }
            versions[str(turnover)] = {"annual_rows": rows, "values": values, "annual_treasury": treasury,
                "minimum_annual_cash_B": min(r["ending_cash_B"] for r in treasury),
                "near_term_capex_B": sum(rows[y]["physical_capex_B"] for y in range(2027, 2031)),
                "terminal_implied_return_on_net_investment": 0.03 * rows[2041]["NOPAT_B"] / rows[2041]["net_operating_investment_B"]}
        cases[name] = versions
    source_cpu_base = inputs["cpu_ramp"]["runrate_bridge"]["FY2026E_CPU_B"]
    diagnostic = {
        "independent_2026_CPU_B": cpu26, "independent_2026_Other_DCAI_B": other26,
        "independent_2026_client_B": client26, "independent_2026_Other_CCPG_B": other_ccpg26,
        "independent_Q4_DCAI_B": q4_dcai, "independent_Q4_Other_DCAI_B": q4_other,
        "independent_Q4_CPU_B": q4_dcai - q4_other,
        "incumbent_2026_CPU_B": source_cpu_base,
        "implied_2027_Intel_unit_growth_at_TrendForce40pct_and_50to42share": 1.4 * 0.42 / 0.5 - 1,
        "required_2027_ASP_growth_for_incumbent_CPU_on_incumbent_base": base[2027]["CPU_revenue_B"] / source_cpu_base / 1.176 - 1,
        "required_2027_ASP_growth_for_incumbent_CPU_on_independent_base": base[2027]["CPU_revenue_B"] / cpu26 / 1.176 - 1,
        "independent_anchor_range_CPU_B": [18.632 - 3.3 + 7.318 * 1.13 - 1.4 * 1.5, 18.632 - 3.3 + 7.318 * 1.17 - 1.4 * 1.2],
    }
    summary = []
    for name, versions in cases.items():
        case = versions["0.8"]
        row30 = case["annual_rows"][2030]
        summary.append({"case": name, "CPU_2027_B": case["annual_rows"][2027]["CPU_revenue_B"],
            "sales_2028_B": case["annual_rows"][2028]["consolidated_revenue_B"],
            "CPU_2030_B": row30["CPU_revenue_B"], "sales_2030_B": row30["consolidated_revenue_B"],
            "EBIT_2030_B": row30["EBIT_B"], "EBIT_margin_2030": row30["EBIT_B"] / row30["consolidated_revenue_B"],
            "owner_operating_cash_before_credits_2030_B": row30["normalized_parent_operating_cash_B"],
            "capex_2027_2030_B": case["near_term_capex_B"],
            "minimum_annual_cash_B": case["minimum_annual_cash_B"],
            "values": {rate: {"Dec2026_USD": vals["Dec2026"]["price_USD"], "Dec2030_USD": vals["Dec2030"]["price_USD"], "long_CAGR": vals["long_price_CAGR_from_Nov6_2026"]} for rate, vals in case["values"].items()}})
    reference = policy["cases"]["slowing_market_reference"]
    reference_rows = cases["slowing_market_reference"]["0.8"]["annual_rows"]
    share_identity = {
        "all_years_reference_market_and_ASP_core_revenue_implied_share": {
            str(year): base[year]["CPU_revenue_B"] / reference_rows[year]["CPU_revenue_B"] * reference["Intel_CPU_shipment_share"][year - 2027]
            for year in range(2027, 2031)
        },
        "scope": "Conditional inference only: same market units and ASP make revenue proportional to shipment share. The full-path inference also changes the2027 ASP comparison. The cleaner second calculation starts at incumbent2027 CPU sales and assumes42%2027 share, then applies only2028-30 reference market/ASP growth.",
    }
    market_asp_growth = math.prod((1 + reference["market_CPU_unit_growth"][i]) * (1 + reference["Intel_CPU_ASP_growth"][i]) for i in range(1, 4))
    share_identity["core_2027_revenue_and42pct_share_then_reference_market_ASP_implied2030_share"] = 0.42 * base[2030]["CPU_revenue_B"] / base[2027]["CPU_revenue_B"] / market_asp_growth
    share_identity["core_2030_CPU_requires_revenue_multiplier_above_reference_2030"] = base[2030]["CPU_revenue_B"] / reference_rows[2030]["CPU_revenue_B"]
    share_identity["three_year_ASP_hurdle_from_incumbent2027_and42pctshare"] = [
        {"2030_shipment_share": share,
         "required_annual_ASP_growth_2028to2030": (base[2030]["CPU_revenue_B"] / (base[2027]["CPU_revenue_B"] * 1.3 * 1.2 * 1.1 * share / 0.42)) ** (1 / 3) - 1}
        for share in [0.30, 0.33, 0.36, 0.40]
    ]
    host = {r["year"]: r for r in inputs["host_policy"]["annual_rows"]}
    packaging = {r["year"]: r for r in inputs["packaging_policy"]["annual_rows"]}
    isolated = {}
    for name, asps in {"continued_share_loss_reference_ASP": reference["Intel_CPU_ASP_growth"],
                       "continued_share_loss_incumbent_2028to2030_ASP": [0, 0.08, 0.04, 0.02]}.items():
        annual_cpu = {2027: base[2027]["CPU_revenue_B"]}
        for year in range(2028, 2031):
            i = year - 2027
            annual_cpu[year] = annual_cpu[year - 1] * (1 + reference["market_CPU_unit_growth"][i]) * reference["Intel_CPU_shipment_share"][i] / reference["Intel_CPU_shipment_share"][i - 1] * (1 + asps[i])
        for year in range(2031, 2042):
            annual_cpu[year] = base[year]["CPU_revenue_B"] * annual_cpu[2030] / base[2030]["CPU_revenue_B"]
        isolated_rows = delivery_rows(base, annual_cpu, host, packaging)
        for year, row in isolated_rows.items():
            row["CPU_margin"] = base[year]["CPU_margin"]
            row["DCAI_profit_B"] = row["CPU_revenue_B"] * row["CPU_margin"] + row["Other_DCAI_B"] * row["Other_DCAI_margin"]
            row["Foundry_profit_B"] = base[year]["Foundry_profit_B"]
            row["EBIT_B"] = sum(row[k] for k in ["DCAI_profit_B", "CCPG_profit_B", "Foundry_profit_B", "net_packaging_profit_B", "Other_profit_less_corporate_B"])
            row["DCAI_margin"] = row["DCAI_profit_B"] / row["DCAI_revenue_B"]
            close_cash(row)
        isolated[name] = {
            "annual_rows": isolated_rows,
            "CPU_annual_2027to2030": {str(y): annual_cpu[y] for y in range(2027, 2031)},
            "2030_CPU_difference_vs_core_B": annual_cpu[2030] - base[2030]["CPU_revenue_B"],
            "2030_EBIT_B": isolated_rows[2030]["EBIT_B"],
            "values": {str(rate): {str(endpoint): apv(isolated_rows, active, rate, endpoint) for endpoint in [2026, 2030]} for rate in common["rates"]},
            "scope": "2027 incumbent CPU retained. Shipment share falls42/39/36/33 through2030 with reference market units. CPU margins, all other operating profit,124.5B near-term capex and incumbent post2030 CPU growth rates retained. Post2030 CPU level shortfall persists; investment re-closes under existingdelivery engine. This isolates extra share loss, not an independently rebuilt complete expected case.",
        }
    factorial = {}
    for cpu_factor, operations_factor, continuation_factor in product([0, 1], repeat=3):
        selected = copy.deepcopy(base)
        for year in range(2027, 2042):
            row = selected[year]
            operations = reference_rows[year] if operations_factor else base[year]
            if year <= 2030:
                cpu = reference_rows[year]["CPU_revenue_B"] if cpu_factor else base[year]["CPU_revenue_B"]
            else:
                continuation = reference_rows if continuation_factor else base
                cpu = selected[2030]["CPU_revenue_B"] * continuation[year]["CPU_revenue_B"] / continuation[2030]["CPU_revenue_B"]
            non_cpu_revenue = operations["consolidated_revenue_B"] - operations["CPU_revenue_B"]
            row["CPU_revenue_B"] = cpu
            row["consolidated_revenue_B"] = non_cpu_revenue + cpu
            row["EBIT_B"] = operations["EBIT_B"] + (cpu - operations["CPU_revenue_B"]) * operations["CPU_margin"]
            if year <= 2030:
                investment_case = reference_rows if continuation_factor else base
                row["physical_capex_B"] = investment_case[year]["physical_capex_B"]
                row["DA_B"] = investment_case[year]["DA_B"]
                prior_difference = (selected[year - 1]["consolidated_revenue_B"] - base[year - 1]["consolidated_revenue_B"]) if year > 2027 else 0
                row["WC_cash_use_B"] = base[year]["WC_cash_use_B"] + 0.1 * (row["consolidated_revenue_B"] - base[year]["consolidated_revenue_B"] - prior_difference)
            else:
                sales_change = row["consolidated_revenue_B"] - selected[year - 1]["consolidated_revenue_B"]
                base_change = base[year]["consolidated_revenue_B"] - base[year - 1]["consolidated_revenue_B"]
                net_investment = sales_change / 0.8 if continuation_factor else base[year]["net_operating_investment_B"] + (sales_change - base_change) / 0.8
                row["DA_B"] = 0.2 * row["consolidated_revenue_B"] if continuation_factor else base[year]["DA_B"]
                row["WC_cash_use_B"] = 0.1 * sales_change if continuation_factor else base[year]["WC_cash_use_B"] + 0.1 * (sales_change - base_change)
                row["physical_capex_B"] = row["DA_B"] + net_investment - row["WC_cash_use_B"]
            if continuation_factor:
                prior_ratio = min(selected[year - 1]["physical_capex_B"] / base[year - 1]["physical_capex_B"], 1) if year > 2027 else 1
                row["new_credit_collection_B"] = base[year]["new_credit_collection_B"] * prior_ratio
                row["credit_basis_loss_tax_B"] = base[year]["credit_basis_loss_tax_B"] * min(row["physical_capex_B"] / base[year]["physical_capex_B"], 1)
            close_cash(row)
        factorial[(cpu_factor, operations_factor, continuation_factor)] = {
            str(rate): {str(endpoint): apv(selected, active, rate, endpoint)["price_USD"] for endpoint in [2026, 2030]}
            for rate in common["rates"]
        }
    attribution = {}
    for rate in common["rates"]:
        assert abs(factorial[(0, 0, 0)][str(rate)]["2030"] - reproduction[str(rate)]["2030"]["price_USD"]) < 1e-8
        assert abs(factorial[(1, 1, 1)][str(rate)]["2030"] - cases["slowing_market_reference"]["0.8"]["values"][str(rate)]["Dec2030"]["price_USD"]) < 1e-8
        contributions = []
        for factor in range(3):
            contribution = 0.0
            for bits in product([0, 1], repeat=3):
                if bits[factor]:
                    continue
                count = sum(bits)
                weight = math.factorial(count) * math.factorial(2 - count) / math.factorial(3)
                with_factor = list(bits)
                with_factor[factor] = 1
                contribution += weight * (factorial[tuple(with_factor)][str(rate)]["2030"] - factorial[bits][str(rate)]["2030"])
            contributions.append(contribution)
        start = factorial[(0, 0, 0)][str(rate)]["2030"]
        end = factorial[(1, 1, 1)][str(rate)]["2030"]
        assert abs(start + sum(contributions) - end) < 1e-8
        attribution[str(rate)] = {"incumbent_target2030": start, "reference_target2030": end,
            "per_share_attribution": dict(zip(["near_CPU_path_with_persistent_level", "margins_Foundry_nonCPU_including_their_continuations", "post2030_CPU_growth_and_investment_policy"], contributions)),
            "method": "Three-factor Shapley average across all8 combinations, allocation identity not empirical causality. CPU factor changes2027-30 path and its future level. Operations factor changes allnonCPU paths and allmargins/Foundry profits, including their continuation. Continuation factor changespost2030CPU growth and cashinvestment conventions. Alternatecombinations fund incremental sales under the stated0.8 convention."}
    short_costs = {}
    for name in cases:
        target = cases[name]["0.8"]["values"]["0.10625"]["Dec2030"]["price_USD"]
        gross = 1 - target / policy["reference_price_USD"]
        short_costs[name] = {"gross_profit_initial_notional_fraction": gross,
            "linear_price_path_marked_borrow_sensitivities": [{"annual_borrow_rate": fee,
                "total_fee_initial_notional_fraction": fee * holding_years * (1 + target / policy["reference_price_USD"]) / 2,
                "profit_after_borrow_initial_notional_fraction": gross - fee * holding_years * (1 + target / policy["reference_price_USD"]) / 2} for fee in [0.01, 0.02, 0.05]],
            "linear_price_path_break_even_annual_borrow_rate": gross / (holding_years * (1 + target / policy["reference_price_USD"]) / 2),
            "scope": "Sensitivity only, no brokerborrowquote or locate. Constant annualfee on linearly changing markedshortnotional. Excludes collateralinterest/rebate, marginfunding, dividends, commissions, recalls and taxes. Interimprice spikes create larger exposure and fees. Negative grossreturn cannot be repaired by positiveborrowcost."}
    result = {"policy": policy, "input_sha256": hashes,
        "policy_sha256": hashlib.sha256((HERE / "policy.json").read_bytes()).hexdigest(),
        "holding_period_years": holding_years, "anchors": diagnostic,
        "incumbent_reproduced": reproduction, "cases": cases, "summary": summary,
        "share_identity": share_identity, "isolated_share_controls": isolated,
        "reference_target_attribution": attribution, "short_cost_sensitivities": short_costs,
        "limitations": ["All scenario weights remain unassigned; these prices are conditional, not new fair-value findings.",
            "The price outputs omit costs of changes to financing and cash interest, and are not liquidity-approved targets.",
            "Annual minimum cash does not resolve quarterly funding timing.",
            "The standalone externalFoundry line includes packaging, so its categories must not be merged with incumbent packaging rows.",
            "Reference market growth, share loss and future margins are explicit judgments; no source forecasts their exact joint path."]}
    (HERE / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"anchors": diagnostic, "summary": summary}, indent=2))


if __name__ == "__main__":
    main()
