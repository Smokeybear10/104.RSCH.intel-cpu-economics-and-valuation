import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from intel_research.model import apv, close_cash

HERE = Path(__file__).resolve().parent
active = json.loads((ROOT / 'data/active_case.json').read_text())
rows = {int(year): row for year, row in active['annual_rows'].items()}
core_return = .03 * rows[2041]['NOPAT_B'] / rows[2041]['net_operating_investment_B']
grid = []
for rate in [.095, .10625, .11555, .125]:
    for terminal_return in [.10625, .15, .20, core_return]:
        case = copy.deepcopy(rows)
        terminal = case[2041]
        required_investment = .03 * terminal['NOPAT_B'] / terminal_return
        terminal['physical_capex_B'] += required_investment - terminal['net_operating_investment_B']
        close_cash(terminal)
        planning = apv(case, active, rate, 2026)
        target = apv(case, active, rate, 2030)
        grid.append({
            'operating_rate': rate, 'terminal_modeled_return': terminal_return,
            'terminal_net_investment_B': terminal['net_operating_investment_B'],
            'terminal_parent_cash_B': terminal['parent_unlevered_cash_B'],
            'planning_value': planning['price_USD'], 'target2030': target['price_USD'],
        })
assert abs(grid[7]['planning_value'] - active['values']['2026']['price_USD']) < 1e-9
assert abs(grid[7]['target2030'] - active['values']['2030']['price_USD']) < 1e-9
for i in range(0, 16, 4):
    assert all(grid[j]['target2030'] < grid[j+1]['target2030'] for j in range(i, i+3))
for j in range(4):
    assert all(grid[i+j]['target2030'] > grid[i+j+4]['target2030'] for i in [0,4,8])

products = json.loads((HERE / 'products/intel_amd_comparison.json').read_text())
foundry = json.loads((HERE / 'foundry/foundry_comps_audit.json').read_text())
packaging = json.loads((HERE / 'packaging/packaging_comps_audit.json').read_text())
peers = []
for ticker, company in products['companies'].items():
    balance = company['balance_sheet']
    periods = [company['raw_periods'][p] for p in ['FY2025', '9M2026', '9M2025']]
    peers.append({
        'ticker': ticker, 'name': 'Intel' if ticker == 'INTC' else 'AMD',
        'group': 'Integrated chips' if ticker == 'INTC' else 'Fabless CPU / GPU',
        'price': company['price']['usd'], 'ordinary_shares_m': company['shares']['common_outstanding_million'],
        'adr': 1, 'fx': 1, 'currency': 'USD',
        'debt_m': balance['short_term_debt'] + balance['long_term_debt'],
        'cash_m': balance['cash_and_equivalents'] + balance['short_term_investments'],
        'nci_m': balance['noncontrolling_interests_book'],
        'eps2027': company['consensus']['FY2027_adjusted_EPS_usd'],
        'eps_eligible': 1, 'ev_eligible': 1,
        'shares_date': company['shares']['as_of'], 'ttm_end': company['derived_TTM']['period_end'],
        'consensus_date': company['consensus']['provider_last_updated'],
        'bridges': {key: [sum(p[f] for f in fields) for p in periods] for key, fields in {
            'revenue': ['revenue'], 'ebit': ['GAAP_operating_income'],
            'da': ['depreciation_CF', 'amortization_CF'], 'cfo': ['CFO'],
            'capex': ['capex_investing_cash_outflow', 'capex_financing_cash_outflow'],
        }.items()},
        'bridge_basis': 'FY2025 + 9M2026 - 9M2025; continuing operations',
        'notes': ' '.join(company['limitations']),
        'sources': [products['sources'][s] for s in [f'{ticker.lower()}_q3_2026_10q', f'{ticker.lower()}_fy2025_10k', f'{ticker.lower()}_price', f'{ticker.lower()}_consensus']],
        'expected_ev_m': company['derived_valuation']['EV_with_book_NCI_usd_million'],
    })
for company in foundry['companies']:
    inp = company['inputs']
    ticker = company['ticker']
    value = lambda field: inp[field]['value']
    peers.append({
        'ticker': ticker, 'name': {'TSM': 'TSMC', 'GFS': 'GlobalFoundries', 'UMC': 'UMC'}[ticker],
        'group': {'TSM': 'Leading-edge foundry', 'GFS': 'Specialty foundry', 'UMC': 'Mature-node foundry'}[ticker],
        'price': company['quote']['value'], 'ordinary_shares_m': company['ordinary_shares_m'],
        'adr': company['ordinary_shares_per_listed_security'], 'fx': company['fx_reporting_currency_per_usd'],
        'currency': company['financial_currency'], 'debt_m': value('interest_bearing_debt_m'),
        'cash_m': value('cash_m') + value('marketable_securities_deducted_m'), 'nci_m': value('book_nci_m'),
        'eps2027': value('eps_2027'), 'eps_eligible': int(ticker != 'UMC'), 'ev_eligible': 1,
        'shares_date': company['shares_audit']['date'], 'ttm_end': company['ttm_period_end'],
        'consensus_date': company['forward_2027']['provider_last_updated'],
        'bridges': {key: [value(f'q4_2025_{key}_m'), value(f'nine_month_{key}_m'), 0] for key in ['revenue', 'ebit', 'da']},
        'bridge_basis': 'Q4 2025 + 9M2026; subtractor is zero because Q4 is used, not FY2025',
        'notes': ' '.join(company['caveats']) + ' ' + ' '.join(company['balance_audit'].values()) + (' FY2027 consensus was last updated July 2026 and is excluded from headline P/E.' if ticker == 'UMC' else ''),
        'sources': [foundry['sources'][s] for s in dict.fromkeys([*company['quote']['source_ids'], *company['shares_audit']['source_ids'], *[sid for item in inp.values() for sid in item['source_ids']], 'fx'])],
        'expected_ev_m': company['derived']['enterprise_value_usdm'],
    })
for ticker in ['AMKR', 'ASX']:
    company = packaging['companies'][ticker]
    inp = company['inputs']
    value = lambda field: inp[field]['value']
    ase = ticker == 'ASX'
    factor = 1 if ase else .001
    peers.append({
        'ticker': ticker, 'name': 'ASE' if ase else 'Amkor',
        'group': 'Packaging / EMS' if ase else 'Packaging / test',
        'price': value('price_usd'),
        'ordinary_shares_m': (value('issued_shares_including_subsidiary_treasury') - value('last_verified_subsidiary_treasury_shares')) / 1e6 if ase else value('shares_outstanding') / 1e6,
        'adr': 2 if ase else 1, 'fx': 32.768 if ase else 1, 'currency': 'TWD' if ase else 'USD',
        'debt_m': sum(value(f) for f in (['st_borrowings', 'current_long_debt', 'bonds', 'lt_borrowings'] if ase else ['current_debt', 'long_debt'])) * factor,
        'cash_m': (value('cash') if ase else value('cash') + value('st_investments')) * factor,
        'nci_m': value('nci') * factor, 'eps2027': None, 'eps_eligible': 0, 'ev_eligible': int(not ase),
        'shares_date': '2026-09-30 issued less assumed unchanged 2026-03-31 treasury' if ase else inp['shares_outstanding']['period'],
        'ttm_end': '2026-09-30', 'consensus_date': '2027 estimate not publicly visible',
        'bridges': {key: [value(f'{period}_{field}') * factor for period in ['fy2025', 'ytd2026', 'ytd2025']] for key, field in {
            'revenue': 'revenue', 'ebit': 'ebit_comparable_management' if ase else 'ebit',
            'da': 'da', 'cfo': 'cfo', 'capex': 'net_ppe_cash' if ase else 'gross_ppe_cash',
        }.items()},
        'bridge_basis': 'FY2025 + 9M2026 - 9M2025; ASE EBIT is management-summary basis, capex net of disposals' if ase else 'FY2025 + 9M2026 - 9M2025; reported operating EBIT and gross PP&E cash',
        'notes': ' '.join(company['audit_observations']) + ' ' + company['forward_exclusion'],
        'sources': [packaging['sources'][s] for s in dict.fromkeys([item['source_id'] for item in inp.values()] + [f'{ticker.lower()}_forecast'])],
        'expected_ev_m': (company['conditional_metrics']['conditional_cash_only_ev_ex_leases_usd_bn'] if ase else company['metrics']['simple_ev_ex_leases_usd_bn']) * 1000,
    })
for peer in peers:
    peer['market_cap_m'] = peer['price'] * peer['ordinary_shares_m'] / peer['adr']
    peer['ev_m'] = peer['market_cap_m'] + (peer['debt_m'] + peer['nci_m'] - peer['cash_m']) / peer['fx']
    assert abs(peer['ev_m'] - peer['expected_ev_m']) < 1e-6
    peer['ttm_usdm'] = {key: (v[0] + v[1] - v[2]) / peer['fx'] for key, v in peer['bridges'].items()}
    peer['ev_sales'] = peer['ev_m'] / peer['ttm_usdm']['revenue']
    peer['ev_ebit_da'] = peer['ev_m'] / (peer['ttm_usdm']['ebit'] + peer['ttm_usdm']['da'])
    peer['pe2027'] = peer['price'] / (peer['eps2027'] * peer['adr'] / peer['fx']) if peer['eps_eligible'] else None
result = {
    'as_of': '2026-11-08', 'price_date': '2026-11-06',
    'core_terminal_modeled_return': core_return,
    'DCF_sensitivity': grid,
    'DCF_method': 'Change operating discount rate and the return on modeled terminal net investment only. Hold operating forecasts through 2040, 3% terminal growth, 2041 NOPAT, leases, minorities and financing policy fixed. Set 2041 net investment = growth * NOPAT / terminal modeled return. Not fully capitalized economic ROIC: R&D is expensed. No Foundry delay or financing stress is added to this grid.',
    'product_comparison': products['comparison'],
    'peers': peers,
    'checks': {'core_reproduced': True, 'rate_monotonicity': True, 'return_monotonicity': True},
}
(HERE / 'valuation_results.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({'core_terminal_modeled_return': core_return, 'sensitivity_rows': len(grid), 'checks': result['checks']}))
