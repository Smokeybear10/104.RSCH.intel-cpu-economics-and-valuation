import fs from 'node:fs/promises';
import path from 'node:path';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';

const repo = '/Users/thomasou/Github/intel-investment-research';
const run = path.join(repo, 'research/current_price_resolution_2026_11_08/short');
const source = path.join(repo, 'artifacts/intel_revenue_to_cash_model.xlsx');
const backup = path.join(run, 'workbook_before_recommendation.xlsx');
const original = '/Users/thomasou/Documents/Codex/2026-11-02/lo/outputs/01a19d70-cbad-7e23-b996-11dc618014aa/intel_revenue_to_cash_model.xlsx';
const inspectOnly = process.argv.includes('--inspect');
if (inspectOnly) await fs.copyFile(source, backup, fs.constants.COPYFILE_EXCL);
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(backup));
const inspections = [];
for (const [sheet, range] of [['Valuation', 'C3:K9'], ['Valuation', 'C38:K44'], ['Assumptions', 'C26:F31'], ['Sources', 'C78:I80'], ['Research checks', 'C3:K30'], ['Peer valuation', 'C25:J34'], ['DCF cross-checks', 'C44:J46']]) {
  const result = await wb.inspect({kind: 'table', sheetId: sheet, range, include: 'values,formulas', tableMaxRows: 30, tableMaxCols: 10, maxChars: 15000});
  inspections.push({sheet, range, ndjson: result.ndjson, values: wb.worksheets.getItem(sheet).getRange(range).values, formulas: wb.worksheets.getItem(sheet).getRange(range).formulas});
}
await fs.writeFile(path.join(run, 'input_workbook_inspect.json'), JSON.stringify(inspections, null, 2));
if (inspectOnly) {
  for (const [sheetName, range, name] of [['Valuation', 'C2:K10', 'valuation_top'], ['Valuation', 'C38:K44', 'valuation_policy'], ['Peer valuation', 'C25:J34', 'peer_entry']]) {
    const png = await wb.render({sheetName, range, scale: 1.3});
    await fs.writeFile(path.join(run, `before_${name}.png`), new Uint8Array(await png.arrayBuffer()));
  }
  console.log(JSON.stringify({backup, inspection: path.join(run, 'input_workbook_inspect.json')}));
  process.exit(0);
}

const edits = [];
const set = (sheetName, range, text) => {
  const cell = wb.worksheets.getItem(sheetName).getRange(range);
  if (cell.formulas.some(row => row.some(Boolean))) throw new Error(`Refusing to replace a formula: ${sheetName}!${range}`);
  edits.push({sheet: sheetName, range, before: cell.values, after: text});
  cell.values = [[text]];
};
for (const sheet of ['Valuation', 'Assumptions', 'Annual model', 'Quarterly model', 'Sources', 'Checks']) {
  set(sheet, 'C3', '06 Nov 2026 reference | $ billions unless stated | LONG at $56.28; modest conviction');
}
set('Valuation', 'F6', 'Estimated 9.6% annual price return to Dec 2030. Limited valuation cushion.');
set('Valuation', 'F8', 'The former 15% core / 12% stress hurdles are historical sensitivities, not buy gates.');
set('Valuation', 'C43', 'Core: 12% return sensitivity ($)');
set('Valuation', 'C44', 'Joint: 12% return sensitivity ($)');
set('Valuation', 'F43', 'Historical $40 limit: 15% core / 12% stress hurdles. It is no longer the recommendation.');
set('Assumptions', 'D30', 'LONG at $56.28; modest conviction');
set('Sources', 'C80', 'Former entry policy');
set('Sources', 'F80', 'Replaced 08 Nov 2026 by a modest-conviction LONG at $56.28. Forecast and target unchanged.');
set('Research checks', 'C5', '12% return sensitivity (former policy)');
set('Research checks', 'C10', 'Illustrative annual price return');
set('Research checks', 'C11', 'Price required for this test ($)');
set('Research checks', 'C17', 'Price uplift for this test ($)');
set('Research checks', 'C20', '2031 cash for this test ($B)');
set('Research checks', 'C24', 'This tests a 12% annual return assumption. It is not the adopted investment decision.');
set('Research checks', 'C27', 'Packaging margin sensitivity');
set('Peer valuation', 'G31', 'Test price ($)');
set('Peer valuation', 'C32:E32', 'Intel P/E at historical $40 entry');
set('Peer valuation', 'C33:E33', 'Discount to AMD at historical $40');
set('Peer valuation', 'G33:J34', '$40 is a historical sensitivity. $82.47 remains the Dec 2030 APV target; peer multiples are not applied to 2030 earnings.');
set('DCF cross-checks', 'H18:J22', 'The core value is $56.14. At an 11.555% asset rate and 15% terminal return, value falls to $46.71. The lowest displayed value is $39.22.');
set('DCF cross-checks', 'C46:J46', 'Text uses frozen reference inputs. Formulas recalculate when blue inputs change. Recommendation: LONG at $56.28, modest conviction.');
wb.recalculate();
const close = (actual, expected, label) => {
  if (Math.abs(actual - expected) > 1e-8) throw new Error(`${label}: ${actual} vs ${expected}`);
};
const valuation = wb.worksheets.getItem('Valuation');
close(valuation.getRange('D40').values[0][0], 56.13928584556836, 'Planning value');
close(valuation.getRange('E40').values[0][0], 82.47015162680005, '2030 target');
close(valuation.getRange('D43').values[0][0], 51.52444996033094, 'Historical core12% sensitivity');
close(valuation.getRange('D44').values[0][0], 40.445931591445024, 'Historical stress12% sensitivity');
const scan = await wb.inspect({kind: 'match', searchTerm: '#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!', options: {useRegex: true, maxResults: 100}, maxChars: 3000});
await fs.writeFile(path.join(run, 'workbook_formula_scan.json'), JSON.stringify({ndjson: scan.ndjson, ...scan}, null, 2));
for (const [sheetName, range, name] of [
  ['Valuation', 'C2:O12', 'valuation_top'],
  ['Valuation', 'C38:O44', 'valuation_policy'],
  ['Assumptions', 'C28:L31', 'assumptions'],
  ['Sources', 'C78:O81', 'sources'],
  ['Research checks', 'C5:K27', 'research_checks'],
  ['Peer valuation', 'C25:J34', 'peer_entry'],
  ['DCF cross-checks', 'C16:J22', 'dcf_values'],
  ['DCF cross-checks', 'C44:J46', 'dcf_notes'],
]) {
  const png = await wb.render({sheetName, range, scale: 1.3});
  await fs.writeFile(path.join(run, `after_${name}.png`), new Uint8Array(await png.arrayBuffer()));
}
const output = await SpreadsheetFile.exportXlsx(wb);
await output.save(original);
await fs.copyFile(original, source);
await fs.writeFile(path.join(run, 'workbook_edits.json'), JSON.stringify({output: source, edits, numerical_changes: false, formula_changes: false}, null, 2) + '\n');
console.log(JSON.stringify({output: source, original, editRanges: edits.length, headlineChecks: 'passed', renders: run}));
