import fs from 'node:fs/promises';
import path from 'node:path';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';

const repo='/Users/thomasou/Github/intel-investment-research';
const root='/Users/thomasou/Documents/Codex/2026-11-02/lo';
const run=path.join(repo,'research/valuation_comps_2026_11_08');
const temp=path.join(root,'tmp/valuation_comps_20261108');
const data=JSON.parse(await fs.readFile(path.join(run,'valuation_results.json'),'utf8'));
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(path.join(run,'model_before_peer_sheets.xlsx')));
const P=wb.worksheets.add('Peer valuation'), I=wb.worksheets.add('Peer inputs'), D=wb.worksheets.add('DCF cross-checks');
const ink='#16283E',teal='#146F67',pale='#EFF3F7',blue='#245FC0',green='#228047',gray='#5E6C7B';
const num='#,##0.00;(#,##0.00);"-"', money='$0.00;($0.00);"-"',pct='0.0%;(0.0%);"-"',multiple='0.0"x"';
const col=n=>String.fromCharCode(64+n);
const set=(s,a,v)=>{s.getRange(a).values=[[v]];};
const input=(s,a,v)=>{set(s,a,v);s.getRange(a).format.font.color=blue;};
const f=(s,a,v)=>{s.getRange(a).formulas=[[v]];s.getRange(a).format.font.color=v.includes('!')?green:'#111111';};
const mergeText=(s,a,t,height=30)=>{const r=s.getRange(a);r.merge();r.values=[[t]];r.format.wrapText=true;r.format.rowHeight=height;r.format.verticalAlignment='center';};
const band=(s,r,title)=>{mergeText(s,`C${r}:J${r}`,title,25);s.getRange(`C${r}:J${r}`).format={fill:ink,font:{name:'Arial',size:11,bold:true,color:'#FFFFFF'}};};
for(const [s,title] of [[P,'Peer valuation'],[I,'Peer inputs'],[D,'DCF cross-checks']]){
  s.showGridLines=false;s.tabColor=teal;
  s.getRange('A1:K180').format={font:{name:'Arial',size:11,color:ink},rowHeight:23};
  s.getRange('A:B').format.columnWidth=2;s.getRange('C:C').format.columnWidth=37;
  s.getRange('D:J').format.columnWidth=16;s.getRange('D5:J170').setNumberFormat(num);
  mergeText(s,'C2:J2',`INTEL | ${title}`,30);s.getRange('C2').format.font={name:'Arial',size:18,bold:true,color:ink};
  mergeText(s,'C3:J3','November 6, 2026 prices | Research checked November 8 | Public filings and S&P Global consensus',25);
  s.getRange('C3').format.font.color=gray;s.freezePanes.freezeRows(7);
}

I.getRange('C:C').format.columnWidth=44;I.getRange('D:J').format.columnWidth=21;
I.getRange('D7:J7').values=[data.peers.map(p=>p.ticker)];I.getRange('C7:J7').format={fill:ink,font:{color:'#FFFFFF',bold:true}};
const labels={8:'Regular-close price (USD / listed security)',9:'Ordinary shares outstanding (millions)',10:'Ordinary shares per listed security',11:'Reporting currency per USD (spot FX)',12:'Interest-bearing debt (local millions)',13:'Cash + identified marketables (local millions)',14:'Book non-controlling interests (local millions)',15:'TTM revenue (local millions)',16:'TTM operating EBIT (local millions)',17:'TTM cash-flow D&A (local millions)',18:'TTM continuing CFO (local millions)',19:'TTM cash PP&E (local millions)',20:'FY2027 adjusted EPS (local / ordinary share)',21:'FY2027 EPS admitted to comparison? 1=yes',22:'EV multiples admitted to comparison? 1=yes',24:'Business reference group',25:'Financial currency',26:'Share observation date / qualification',27:'Financial TTM end',28:'Consensus update date / status',29:'Bridge basis',35:'Revenue: FY2025 or Q4 2025',36:'Revenue: first nine months 2026',37:'Revenue: subtract first nine months 2025',40:'EBIT: FY2025 or Q4 2025',41:'EBIT: first nine months 2026',42:'EBIT: subtract first nine months 2025',45:'D&A: FY2025 or Q4 2025',46:'D&A: first nine months 2026',47:'D&A: subtract first nine months 2025',50:'CFO: FY2025 or Q4 2025',51:'CFO: first nine months 2026',52:'CFO: subtract first nine months 2025',55:'Cash PP&E: FY2025 or Q4 2025',56:'Cash PP&E: first nine months 2026',57:'Cash PP&E: subtract first nine months 2025'};
for(const [r,t]of Object.entries(labels))set(I,`C${r}`,t);
band(I,33,'Trailing periods | FY2025 + 9M2026 - 9M2025; foundries use Q4 2025 + 9M2026');
for(let j=0;j<data.peers.length;j++){
 const p=data.peers[j],c=col(j+4);
 const inputs={8:p.price,9:p.ordinary_shares_m,10:p.adr,11:p.fx,12:p.debt_m,13:p.cash_m,14:p.nci_m,20:p.eps2027,21:p.eps_eligible,22:p.ev_eligible,24:p.group,25:p.currency,26:p.shares_date,27:p.ttm_end,28:p.consensus_date,29:p.bridge_basis};
 for(const [r,v] of Object.entries(inputs))input(I,`${c}${r}`,v);
 for(const [key,row,output]of [['revenue',35,15],['ebit',40,16],['da',45,17],['cfo',50,18],['capex',55,19]]){
  const bridge=p.bridges[key];
  if(!bridge){set(I,`${c}${output}`,'Not collected');continue;}
  bridge.forEach((v,k)=>input(I,`${c}${row+k}`,v));f(I,`${c}${output}`,`=${c}${row}+${c}${row+1}-${c}${row+2}`);
 }
}
I.getRange('D8:J8').setNumberFormat(money);I.getRange('D9:J9').setNumberFormat('0.000');I.getRange('D11:J11').setNumberFormat('0.000');
I.getRange('D20:J20').setNumberFormat('0.00');I.getRange('D21:J22').setNumberFormat('0');
set(I,'I20','N/A');set(I,'J20','N/A');I.getRange('D8:J22').format.horizontalAlignment='right';
I.getRange('C24:J29').format.wrapText=true;I.getRange('C24:J29').format.rowHeight=56;I.getRange('C26:J26').format.rowHeight=85;I.getRange('C29:J29').format.rowHeight=82;
mergeText(I,'C59:J59','Zero subtractors for foundries reflect a Q4 bridge. Blank CFO/capex data were not collected; they are not zero.',30);
mergeText(I,'C60:J60','ASE inputs remain a conditional research illustration: treasury shares carried from March, management-summary EBIT, and net PP&E. Its headline multiples are excluded.',42);
band(I,62,'Source ledger | URLs, periods, qualifications and traceable raw inputs');
let ledger=64;
for(const p of data.peers){
 band(I,ledger++,`${p.ticker} | ${p.name}`);
 mergeText(I,`C${ledger}:J${ledger}`,p.notes,Math.max(80,Math.ceil(p.notes.length/145)*16));ledger++;
 for(const s of p.sources){mergeText(I,`C${ledger}:J${ledger}`,s.url,30);I.getRange(`C${ledger}`).format.font.color=green;ledger++;}
 ledger++;
}

P.getRange('C:C').format.columnWidth=23;P.getRange('D:D').format.columnWidth=27;P.getRange('E:J').format.columnWidth=17;
P.getRange('C7:J7').values=[['Company','Business reference','Price ($)','EV ($B)','EV / sales','EV / (EBIT+D&A)','2027 adj. P/E','Cash capex / sales']];
P.getRange('C7:J7').format={fill:ink,font:{color:'#FFFFFF',bold:true},wrapText:true,rowHeight:38};
for(let j=0;j<data.peers.length;j++){
 const p=data.peers[j],r=j+8,c=col(j+4),b=`'Peer inputs'!${c}`;
 set(P,`C${r}`,`${p.name} (${p.ticker})`);set(P,`D${r}`,p.group);
 f(P,`E${r}`,`=${b}8`);
 f(P,`F${r}`,`=IF(${b}22=1,(${b}8*${b}9/${b}10+(${b}12+${b}14-${b}13)/${b}11)/1000,"N/A")`);
 f(P,`G${r}`,`=IF(${b}22=1,F${r}*1000/(${b}15/${b}11),"N/A")`);
 f(P,`H${r}`,`=IF(${b}22=1,F${r}*1000/((${b}16+${b}17)/${b}11),"N/A")`);
 f(P,`I${r}`,`=IF(${b}21=1,${b}8/(${b}20*${b}10/${b}11),"N/A")`);
 if(p.bridges.capex&&p.ticker!=='ASX')f(P,`J${r}`,`=${b}19/${b}15`);else set(P,`J${r}`,'N/A');
 P.getRange(`C${r}:J${r}`).format.rowHeight=32;if(j%2===0)P.getRange(`C${r}:J${r}`).format.fill=pale;
}
P.getRange('E8:E14').setNumberFormat(money);P.getRange('G8:I14').setNumberFormat(multiple);P.getRange('J8:J14').setNumberFormat(pct);
P.getRange('E8:J14').format.horizontalAlignment='right';P.getRange('C7:J14').format.verticalAlignment='center';
const notes=[
 'EV = listed-price equity + interest-bearing debt + book NCI - cash and identified marketables. Latest disclosed shares and Q3 balances; not a fully diluted claims valuation.',
 'TTM EBIT+D&A is a reported operating proxy, not adjusted EBITDA. Leases excluded from EV; IFRS lease depreciation and US GAAP rent differ. No pooled peer median is applied.',
 'TSMC/UMC: 5 ordinary shares per ADR; TWD translated at 32.768/USD. GFS includes $957M noncurrent marketables. UMC deducts cash only; its EV ratios are approximate.',
 'ASE ratios excluded: current outside shares and cash investments are unresolved; EBIT uses management-summary accounting. Its conditional calculation remains in the source audit.',
 '2027 P/E uses explicit adjusted EPS. UMC consensus is stale (July 29); Amkor/ASE 2027 data are not publicly visible. None are replaced by generic forward P/E.',
 'Market quotes: Nov 6. TTM ends Sep 26 for Intel/AMD and Sep 30 for others. Latest public consensus dates differ; accounting labels do not make adjustment policies identical.',
];notes.forEach((t,j)=>mergeText(P,`C${17+j}:J${17+j}`,t,36));
band(P,25,'Closest product competitor | same-year adjusted earnings');
for(const [r,label,formula]of [[27,'Intel FY2027 adjusted EPS',"='Peer inputs'!D20"],[28,'AMD FY2027 adjusted EPS',"='Peer inputs'!E20"],[29,'Intel P/E premium to AMD','=I8/I9-1'],[30,'Intel price at AMD multiple (diagnostic)','=I9*F27'],[31,'Intel EPS needed at AMD multiple','=E8/I9'],[32,'Intel P/E at proposed entry','=$H$31/F27'],[33,'Discount to AMD at proposed entry','=1-F32/I9']]){
 mergeText(P,`C${r}:E${r}`,label,25);f(P,`F${r}`,formula);
}
P.getRange('F27:F31').setNumberFormat(money);P.getRange('F29').setNumberFormat(pct);P.getRange('F32').setNumberFormat(multiple);P.getRange('F33').setNumberFormat(pct);
mergeText(P,'G27:J28','Intel is cheaper on trailing EBITDA but more expensive on 2027 adjusted earnings. The forward comparison does not establish current-price cheapness.',32);
mergeText(P,'G29:J30','Equal-multiple price is a mechanical sensitivity, not a target. AMD has different GPU growth, margins and manufacturing economics.',30);
set(P,'G31','Entry input ($)');input(P,'H31',40);P.getRange('H31').setNumberFormat(money);
mergeText(P,'G33:J34','The $82.47 target remains a December 2030 APV result. Do not apply today’s trailing peer multiple to Intel’s 2030 earnings.',29);
band(P,37,'Capital spending check | continuing CFO less gross cash PP&E, before economic SBC');
P.getRange('C39:E39').values=[['Trailing $ billions','Intel','AMD']];P.getRange('C39:E39').format={fill:pale,font:{bold:true}};
for(const [r,label,ir]of [[40,'Operating cash flow',18],[41,'Gross cash PP&E paid',19]]){set(P,`C${r}`,label);f(P,`D${r}`,`='Peer inputs'!D${ir}/1000`);f(P,`E${r}`,`='Peer inputs'!E${ir}/1000`);}
set(P,'C42','CFO less cash PP&E');f(P,'D42','=D40-D41');f(P,'E42','=E40-E41');P.getRange('C42:E42').format.fill=pale;
mergeText(P,'F39:J42','Intel cash PP&E includes investing and financing cash-flow lines once each; no grants or partner funding offset it. AMD supplier capex is embedded in wafer prices. This cash measure is not parent FCFF, adjusted FCF, or a valuation denominator.',25);

band(D,5,'Terminal-capital sensitivity | operating forecasts through 2040 stay fixed');
const globals=[[7,'Terminal growth',"='Assumptions'!D10"],[8,'Planning diluted share claims (B)',"='Assumptions'!D11"],[9,'2041 after-tax operating profit ($B)',"='Annual model'!T43"],[10,'2041 core net investment ($B)',"='Annual model'!T48"],[11,'Core implied return on modeled net investment','=F7*F9/F10'],[12,'2041 lease + minority cash ($B)',"='Annual model'!T50+'Annual model'!T51"],[13,'2041 net finite capital credits ($B)',"='Annual model'!T52+'Annual model'!T53-'Annual model'!T54"]];
for(const [r,l,formula]of globals){mergeText(D,`C${r}:E${r}`,l,25);f(D,`F${r}`,formula);}
D.getRange('F7').setNumberFormat(pct);D.getRange('F11').setNumberFormat('0.00%');
mergeText(D,'G7:J10','The operating discount rate is an APV asset rate. Financing tax benefits are valued separately. Terminal investment = growth × NOPAT / modeled return.',27);
mergeText(D,'G11:J13','R&D remains expensed. This is not fully capitalized economic ROIC. Changing investment only from 2041 is not a near-term operating bear case.',27);
const rates=[.095,.10625,.11555,.125],returns=[.10625,.15,.20];
band(D,16,'December 2026 value / share | columns = terminal modeled return');
band(D,25,'December 2030 target / share | columns = terminal modeled return');
for(const header of [18,27]){
 set(D,`C${header}`,'Operating asset rate');returns.forEach((v,j)=>input(D,`${col(j+4)}${header}`,v));f(D,`G${header}`,'=$F$11');D.getRange(`D${header}:G${header}`).setNumberFormat('0.000%');D.getRange(`C${header}:G${header}`).format.fill=pale;
}
for(let j=0;j<4;j++){input(D,`C${19+j}`,rates[j]);f(D,`C${28+j}`,`=C${19+j}`);}
D.getRange('C19:C22').setNumberFormat('0.000%');D.getRange('C28:C31').setNumberFormat('0.000%');
const helpers=38;
band(D,35,'Calculation bridge | explicit cash and financing tax benefits discounted at each row’s asset rate');
D.getRange('C37:J37').values=[['Asset rate','2026 explicit PV','2030 explicit PV','2026 shield PV','2030 shield PV','2026 net assets','2030 net assets','Core 2026 check']];D.getRange('C37:J37').format={fill:pale,wrapText:true,rowHeight:38,font:{bold:true}};
for(let j=0;j<4;j++){
 const r=helpers+j,rate=`$C${r}`;f(D,`C${r}`,`=C${19+j}`);
 for(const [out,endpoint,line]of [['D',2026,55],['E',2030,55],['F',2026,57],['G',2030,57]]){
  const terms=[];for(let year=endpoint+1;year<=2040;year++){const c=col(year-2027+6);terms.push(`'Annual model'!${c}${line}/(1+${rate})^${year-endpoint}`);}
  if(line===57)terms.push(`'Annual model'!T57/${rate}/(1+${rate})^${2040-endpoint}`);
  f(D,`${out}${r}`,`=${terms.join('+')}`);
 }
 const escrow=[];for(let year=2027;year<=2030;year++){const c=col(year-2027+6);escrow.push(`('Assumptions'!${c}69-'Assumptions'!${c}70)/(1+${rate})^${year-2026}`);}
 f(D,`H${r}`,`='Valuation'!D33+'Valuation'!D34+'Valuation'!D35+${escrow.join('+')}`);
 f(D,`I${r}`,"='Valuation'!E33+'Valuation'!E34+'Valuation'!E35");
 f(D,`J${r}`,`=(D${r}+('Annual model'!T55/(${rate}-$F$7))/(1+${rate})^14+F${r}+H${r})/$F$8`);
 for(let k=0;k<4;k++){
  const c=col(k+4),planningRow=19+j,targetRow=28+j;
  const terminalPlanning=`($F$9-$F$7*$F$9/${c}$18-$F$12+$F$13)`;
  const terminalTarget=`($F$9-$F$7*$F$9/${c}$27-$F$12+$F$13)`;
  f(D,`${c}${planningRow}`,`=($D${r}+${terminalPlanning}/($C${r}-$F$7)/(1+$C${r})^14+$F${r}+$H${r})/$F$8`);
  f(D,`${c}${targetRow}`,`=($E${r}+${terminalTarget}/($C${r}-$F$7)/(1+$C${r})^10+$G${r}+$I${r})/$F$8`);
 }
}
D.getRange('D19:G22').setNumberFormat(money);D.getRange('D28:G31').setNumberFormat(money);D.getRange('G20').format.fill='#D9EAE4';D.getRange('G29').format.fill='#D9EAE4';
D.getRange('C38:C41').setNumberFormat('0.000%');
mergeText(D,'H18:J22','The highlighted core is $56.14. At an 11.555% asset rate and 15% terminal modeled return, the value is $46.71. The lowest displayed value is $39.22; $40 is not a guaranteed floor.',23);
mergeText(D,'H27:J31','The same 11.555% / 15% assumptions imply $70.69 in December 2030. This retains the core Foundry profit path; it is distinct from the $64.74 funded joint stress.',23);
mergeText(D,'C44:J44','These are valuation sensitivities, not confidence intervals. No peer multiple is added to the parent DCF; doing so could double-count internal manufacturing and minority claims.',36);
mergeText(D,'C45:J45','Sources: existing Annual model, Assumptions and Valuation sheets. Python valuation_analysis.py independently reproduces all 32 output cells; primary peer sources are in Peer inputs.',36);
mergeText(D,'C46:J46','Text commentary describes the frozen reference inputs. Formulas recalculate when blue inputs change; the adopted entry policy remains on the original Valuation sheet.',36);
wb.recalculate();

const close=(actual,expected,label)=>{if(typeof actual!=='number'||Math.abs(actual-expected)>1e-7*Math.max(1,Math.abs(expected)))throw Error(`${label}: ${actual} != ${expected}`);};
for(let j=0;j<data.peers.length;j++){
 const p=data.peers[j],r=j+8;
 if(p.ev_eligible){close(P.getRange(`F${r}`).values[0][0],p.ev_m/1000,`${p.ticker} EV`);close(P.getRange(`G${r}`).values[0][0],p.ev_sales,`${p.ticker} EV/sales`);close(P.getRange(`H${r}`).values[0][0],p.ev_ebit_da,`${p.ticker} EV/EBITDA`);}
 if(p.eps_eligible)close(P.getRange(`I${r}`).values[0][0],p.pe2027,`${p.ticker} PE`);
}
for(let j=0;j<4;j++)for(let k=0;k<4;k++){
 const c=col(k+4),row=data.DCF_sensitivity[j*4+k];close(D.getRange(`${c}${19+j}`).values[0][0],row.planning_value,`DCF planning ${j},${k}`);close(D.getRange(`${c}${28+j}`).values[0][0],row.target2030,`DCF target ${j},${k}`);
}
const savedPrice=I.getRange('D8').values[0][0];I.getRange('D8').values=[[savedPrice*1.1]];wb.recalculate();close(P.getRange('I8').values[0][0],data.peers[0].pe2027*1.1,'price shock propagates');I.getRange('D8').values=[[savedPrice]];wb.recalculate();
close(wb.worksheets.getItem('Valuation').getRange('D40').values[0][0],56.13928584556836,'original planning preserved');
close(wb.worksheets.getItem('Valuation').getRange('E40').values[0][0],82.47015162680005,'original target preserved');
const inspect=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#N/A|#NUM!|#NAME\\?',options:{useRegex:true,maxResults:30},maxChars:2000});
await fs.writeFile(path.join(temp,'formula_scan.json'),JSON.stringify(inspect,null,2));
for(const [sheetName,range,name]of [['Peer valuation','C2:J22','peer_table'],['Peer valuation','C25:J42','peer_checks'],['Peer inputs','C7:J22','peer_inputs'],['DCF cross-checks','C2:J31','dcf_sensitivity']]){
 const png=await wb.render({sheetName,range,scale:1.3});await fs.writeFile(path.join(temp,`${name}.png`),new Uint8Array(await png.arrayBuffer()));
}
const output=path.join(root,'outputs/01a19d70-cbad-7e23-b996-11dc618014aa/intel_revenue_to_cash_model.xlsx');
const xlsx=await SpreadsheetFile.exportXlsx(wb);await xlsx.save(output);
await fs.writeFile(path.join(run,'workbook_validation.json'),JSON.stringify({output,sheets:10,peer_ev_checks:6,peer_earnings_checks:4,dcf_independent_cells:32,price_shock_propagation:true,original_values_preserved:true,visual_qa:'pending',source_results:'valuation_results.json'},null,2)+'\n');
console.log(JSON.stringify({output,peerRows:7,dcfCells:32,checks:'passed',renders:temp}));
