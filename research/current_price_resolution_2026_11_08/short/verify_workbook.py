from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile
import hashlib
import json
import re
import xml.etree.ElementTree as ET


ROOT = Path('/Users/thomasou/Github/intel-investment-research')
RUN = ROOT / 'research/current_price_resolution_2026_11_08/short'
BEFORE = RUN / 'workbook_before_recommendation.xlsx'
AFTER = ROOT / 'artifacts/intel_revenue_to_cash_model.xlsx'
ORIGINAL = Path('/Users/thomasou/Documents/Codex/2026-11-02/lo/outputs/01a19d70-cbad-7e23-b996-11dc618014aa/intel_revenue_to_cash_model.xlsx')
NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}


def read(path: Path) -> tuple[dict, dict, bytes]:
    with ZipFile(path) as archive:
        book = ET.fromstring(archive.read('xl/workbook.xml'))
        relationships = ET.fromstring(archive.read('xl/_rels/workbook.xml.rels'))
        targets = {r.attrib['Id']: r.attrib['Target'] for r in relationships}
        sheets, features = {}, {}
        for sheet in book.find('m:sheets', NS):
            rel_id = sheet.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']
            target = targets[rel_id]
            target = target.lstrip('/') if target.startswith('/') else f'xl/{target}'
            xml = ET.fromstring(archive.read(target))
            cells = {}
            for cell in xml.findall('.//m:c', NS):
                value, formula = cell.find('m:v', NS), cell.find('m:f', NS)
                if value is not None or formula is not None:
                    cells[cell.attrib['r']] = {
                        'value': value.text if value is not None else None,
                        'formula': formula.text if formula is not None else None,
                        'type': cell.attrib.get('t'),
                        'style': cell.attrib.get('s'),
                    }
            sheets[sheet.attrib['name']] = cells
            features[sheet.attrib['name']] = {
                'features': [ET.tostring(x).decode() for x in xml if x.tag.rsplit('}', 1)[-1] != 'sheetData'],
                'rows': [r.attrib for r in xml.findall('.//m:row', NS)],
            }
        return sheets, features, archive.read('xl/styles.xml')


before, before_features, before_styles = read(BEFORE)
after, after_features, after_styles = read(AFTER)
assert list(before) == list(after) and len(after) == 10
changed, formulas, numeric, errors, style_changes = [], 0, 0, [], []
for sheet, cells in before.items():
    assert set(cells) == set(after[sheet]), sheet
    for address, cell in cells.items():
        output = after[sheet][address]
        assert cell['formula'] == output['formula'], (sheet, address, 'formula')
        if cell['formula']:
            formulas += 1
        if cell['type'] not in ['str', 's', 'inlineStr', 'e'] and cell['value'] is not None:
            numeric += 1
            assert cell['value'] == output['value'], (sheet, address, 'number', cell, output)
        if cell['value'] != output['value']:
            changed.append({'sheet': sheet, 'cell': address, 'before': cell['value'], 'after': output['value']})
        if cell['style'] != output['style']:
            style_changes.append((sheet, address, cell['style'], output['style']))
        if output['type'] == 'e':
            errors.append((sheet, address, output['value']))
assert before_features == after_features, 'Sheet features or row dimensions changed'
assert before_styles == after_styles, 'Styles changed'
assert not style_changes and not errors
stale = []
for sheet, cells in after.items():
    for address, cell in cells.items():
        if cell['type'] == 'str' and re.search(r'conditional LONG|No new position|proposed entry|adopted entry policy|Entry rule:', cell['value'] or '', re.I):
            stale.append((sheet, address, cell['value']))
assert not stale, stale
assert ORIGINAL.read_bytes() == AFTER.read_bytes(), 'Original and repository copies differ'
result = {
    'verified_utc': datetime.now(timezone.utc).isoformat(),
    'output': str(AFTER),
    'sha256': hashlib.sha256(AFTER.read_bytes()).hexdigest(),
    'before_sha256': hashlib.sha256(BEFORE.read_bytes()).hexdigest(),
    'sheets': 10,
    'all_formulas_unchanged': True,
    'formula_cells_compared': formulas,
    'all_numeric_values_unchanged': True,
    'numeric_cells_compared': numeric,
    'changed_text_cells': len(changed),
    'all_styles_unchanged': True,
    'native_sheet_features_and_row_dimensions_unchanged': True,
    'cached_formula_errors': errors,
    'stale_active_entry_labels': stale,
    'visual_qa': 'PASS',
    'visually_reviewed': ['Valuation top and former policy', 'Assumptions judgment', 'Sources chronology', 'Research checks 12% sensitivity', 'Peer valuation historical $40', 'DCF values and notes'],
    'native_Excel_UI_tested': False,
    'edit_scope': 'Recommendation labels and historical entry-policy descriptions only; financial model unchanged.',
    'changed_cells': changed,
}
(RUN / 'workbook_validation.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({key: value for key, value in result.items() if key != 'changed_cells'}, indent=2))
