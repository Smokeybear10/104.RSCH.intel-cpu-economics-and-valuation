import copy
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from intel_research.model import apv, calculate, close_cash, load_inputs

HERE = Path(__file__).resolve().parent
inputs, hashes = load_inputs(ROOT / 'data')
active = inputs['active_case']
rows = {int(y): copy.deepcopy(r) for y, r in active['annual_rows'].items()}
analysis = calculate(inputs, hashes)
years = analysis['horizon_years']
quote = inputs['decision_policy']['new_reference_price_USD']


def solve(fn, value, low, high):
    increasing = fn(high) > fn(low)
    assert min(fn(low), fn(high)) <= value <= max(fn(low), fn(high))
    for _ in range(100):
        mid = (low + high) / 2
        if (fn(mid) < value) == increasing:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def cpu_margin_case(increase):
    case = copy.deepcopy(rows)
    for r in case.values():
        r['EBIT_B'] += increase * r['CPU_revenue_B']
        close_cash(r)
    return case


def post2030_cash_case(increase):
    case = copy.deepcopy(rows)
    for y, r in case.items():
        if y > 2030:
            r['parent_unlevered_cash_B'] *= 1 + increase
    return case


def time_varying_value(initial_rate, annual_reduction, endpoint):
    def rate(y):
        return initial_rate - annual_reduction * min(max(y - 2030, 0), 10)

    def discount(y):
        return math.prod(1 + rate(t) for t in range(endpoint + 1, y + 1))

    operating = math.fsum(rows[y]['parent_unlevered_cash_B'] / discount(y) for y in range(endpoint + 1, 2041))
    operating += rows[2041]['parent_unlevered_cash_B'] / (rate(2041) - .03) / discount(2040)
    shield = math.fsum(rows[y]['financing_shield_B'] / discount(y) for y in range(endpoint + 1, 2041))
    shield += rows[2041]['financing_shield_B'] / rate(2041) / discount(2040)
    frozen = active['values'][str(endpoint)]
    escrow = math.fsum(active['treasury'][str(y)]['escrow_cash_B'] / discount(y) for y in range(endpoint + 1, 2031))
    acquisition = math.fsum(active['treasury'][str(y)]['Classiq_cash_B'] / discount(y) for y in range(endpoint + 1, 2031))
    return (operating + shield + frozen['cash_B'] - frozen['debt_B'] + 4.502 + escrow - acquisition) / 5.51


core = apv(rows, active, .10625, 2030)['price_USD']
higher = apv(rows, active, .11555, 2030)['price_USD']
joint = analysis['cases']['selected_joint']['funded_target_USD']
required = []
for return_requirement in [.10, .12, .15]:
    target = quote * (1 + return_requirement) ** years
    lower_rate = solve(lambda r: apv(rows, active, r, 2030)['price_USD'], target, .04, .20)
    margin_add = solve(lambda a: apv(cpu_margin_case(a), active, .10625, 2030)['price_USD'], target, -.20, .30)
    cash_add = solve(lambda a: apv(post2030_cash_case(a), active, .10625, 2030)['price_USD'], target, -.50, 1.0)
    required.append({
        'annual_price_return': return_requirement,
        'required_Dec2030_target_USD': target,
        'increase_over_core_target_USD': target - core,
        'increase_over_core_target_fraction': target / core - 1,
        'flat_asset_rate_that_mechanically_matches': lower_rate,
        'CPU_margin_increase_each_year_2027_2041_fraction': margin_add,
        'resulting_2030_CPU_margin': rows[2030]['CPU_margin'] + margin_add,
        'post2030_parent_cash_increase_fraction': cash_add,
    })
terminal_zero = copy.deepcopy(rows)
terminal_zero[2041]['physical_capex_B'] -= terminal_zero[2041]['net_operating_investment_B']
close_cash(terminal_zero[2041])
core_terminal_ceiling = apv(terminal_zero, active, .10625, 2030)['price_USD']
term_structures = []
for rate in [.10625, .11555]:
    for fade in [0, .005, .01, .015]:
        planning = time_varying_value(rate, fade / 10, 2026)
        target = time_varying_value(rate, fade / 10, 2030)
        if not fade:
            assert abs(target - apv(rows, active, rate, 2030)['price_USD']) < 1e-9
        term_structures.append({
            'asset_rate_through2030': rate,
            'total_rate_reduction_2031_2040': fade,
            'asset_rate_2040_on': rate - fade,
            'planning_Dec2026_USD': planning,
            'target_Dec2030_USD': target,
            'annual_price_return': (target / quote) ** (1 / years) - 1,
        })
result = {
    'audited_utc': datetime.now(timezone.utc).isoformat(),
    'reference_price_USD': quote,
    'horizon_years': years,
    'core_Dec2026_value_USD': apv(rows, active, .10625, 2026)['price_USD'],
    'core_Dec2030_target_USD': core,
    'higher_rate_Dec2030_target_USD': higher,
    'selected_funded_joint_Dec2030_target_USD': joint,
    'annual_price_returns': {'core': (core / quote) ** (1 / years) - 1, 'higher_rate': (higher / quote) ** (1 / years) - 1, 'selected_joint': (joint / quote) ** (1 / years) - 1},
    'entry_derivation': {
        'higher_rate_core_at15pct': higher / 1.15 ** years,
        'selected_funded_joint_at12pct': joint / 1.12 ** years,
        'adopted_rounded_price': 40,
        'source': 'data/decision_policy.json, selected_entry_rule',
        'status': 'Discretionary investor requirements selected after scenario outputs, not intrinsic value or M37 requirements.',
    },
    'reverse_requirements': required,
    'terminal_only_zero_investment_ceiling': {
        'target_USD': core_terminal_ceiling,
        'annual_return': (core_terminal_ceiling / quote) ** (1 / years) - 1,
        'note': 'Mathematical limit with zero terminal net operating investment and unchanged 3% growth, 2041 earnings and earlier cash. Not economically adopted.',
    },
    'time_varying_rate_controls': term_structures,
    'time_varying_rate_interpretation': [
        'Rates remain unchanged through 2030, then fall evenly over ten years. Discount each annual cash flow using the product of one-year discount factors, and use the mature rate in the terminal denominator.',
        'Both planning value and exit value use the same future rate curve. Applying lower rates only at exit would otherwise introduce a future rerating assumption, not merely passage of time.',
        'A lower asset rate requires lower systematic business risk or different market risk pricing. Successful execution alone does not establish lower market beta; manufacturing cyclicality and fixed costs remain.',
        'The pre-existing higher-rate 150bp fade is supported as an explicit sensitivity, not a source-established future rate. Starting from the already lower ERP and adding the same fade compounds two favorable valuation judgments.',
    ],
    'lease_accounting_trace': {
        'operating_rent': 'Already included in EBIT; no separate operating-rent addback or deduction identified.',
        'lease_cash_B': 'Modeled finance-lease/supplier-capacity cash, with lease-asset depreciation inside D&A and lease liabilities not deducted separately.',
        'primary_archived_policy': 'research/history/intel_competition_screen_2026_11_04/cash_conversion_policy_2026_11_04.json',
        'prior_source_review': 'research/history/intel_valuation_resolution_2026_11_06/claims/source_ledger.json',
        'remaining_scope_limit': 'After2030 D&A cancels inside derived capex; aggregate normalization cannot independently identify which lease assets are excluded from physical replacement capex. No asset-level depreciation path supports a quantified correction.',
        'verdict': 'No proven duplicate rent charge. Do not remove the capacity cash allowance merely to raise valuation.',
    },
    'source_case_history': {
        'active_case_name': active['metadata']['case_name'],
        'policy_selection': 'research/history/intel_market_share_thesis_2026_11_06/root/decision_policy.json',
        'risk_method_review': 'research/history/intel_two_hour_completion_2026_11_06/risk_policy/risk_policy_decision_review.json',
        'claims_audit': 'research/history/intel_valuation_resolution_2026_11_06/claims/source_ledger.json',
    },
    'audit_conclusions': [
        'No arithmetic discrepancy found in existing core or funded-scenario calculations; see verification.json.',
        'The selected entry policy is stricter than demonstrating positive expected return and has no empirical calibration. Removing it is a policy change, not a new source of intrinsic upside.',
        'The core target implies a positive 9.64% annual price return but December 2026 APV is essentially equal to the November quote. This is approximately a fair-price long forecast, not demonstrated alpha or margin of safety.',
        'The core forecast was previously called favorable; promotion was a disclosed judgment after seeing outputs. Do not describe it as a statistically expected forecast.',
        'The core 10.625% rate uses a lower pre-existing market ERP methodology than the 11.555% alternative. Both are sourced, but combining favorable operations and favorable market-rate method should be visible.',
        'December 2026 planning value is 55 days after the reference quote and is not contemporaneous intrinsic value. Exact adjustment needs intraquarter cash/timing, not blindly discounting all equity at the asset rate.',
        'The reverse cash and CPU-margin controls quantify requirements; they are not independently supported forecasts, complete operating scenarios or recommendations.',
        'Finding insufficient prospective long return does not establish a profitable short, particularly with a future core target above the entry quote.',
    ],
    'policy_change_does_not_modify_forecast': True,
    'production_inputs_or_artifacts_changed': False,
    'input_sha256': hashes,
}
(HERE / 'audit_results.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({k: v for k, v in result.items() if k not in ('input_sha256', 'audit_conclusions')}, indent=2))
