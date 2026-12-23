import hashlib
import json
from datetime import datetime, timezone
from html import escape
from pathlib import Path

from pypdf import PdfReader
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, PageBreak, Table, TableStyle


ROOT = Path('/Users/thomasou/Documents/Codex/2026-11-02/lo')
RUN = ROOT / 'work/three_hour/active_research/intel_two_hour_completion_2026_11_06'
TMP = ROOT / 'tmp/pdfs/intel_long'
OUT = ROOT / 'output/pdf'
DATA = json.loads((RUN / 'root/integrated_results.json').read_text())
CASH = json.loads((RUN / 'root/quarterly_cash_results.json').read_text())
THESIS = ROOT / 'work/three_hour/active_research/intel_market_share_thesis_2026_11_06'
M = json.loads((THESIS / 'root/active_case.json').read_text())
ROWS = {int(y): r for y, r in M['annual_rows'].items()}
F = {int(y): r for y, r in M['treasury'].items()}
Q = CASH['base']['quarterly_rows']
SUMMARY = {r['case']: r for r in DATA['summary']}
FONT = Path('/System/Library/Fonts/Supplemental')
for name, file in [('Sans', 'Arial.ttf'), ('SansB', 'Arial Bold.ttf'), ('SansI', 'Arial Italic.ttf'), ('Body', 'Georgia.ttf'), ('BodyB', 'Georgia Bold.ttf'), ('Finance', 'Times New Roman.ttf'), ('FinanceB', 'Times New Roman Bold.ttf')]:
    pdfmetrics.registerFont(TTFont(name, str(FONT / file)))
pdfmetrics.registerFontFamily('Sans', normal='Sans', bold='SansB', italic='SansI', boldItalic='SansB')
pdfmetrics.registerFontFamily('Body', normal='Body', bold='BodyB', italic='Body', boldItalic='BodyB')
INK, MUTED, RULE, ACCENT, PALE, WHITE, RED = [HexColor(h) for h in ['#16283E', '#586575', '#CFD7E0', '#146F67', '#EFF3F7', '#FFFFFF', '#A9483C']]
URL = {
    'fresh_quote': 'https://www.marketscreener.com/quote/stock/INTEL-CORPORATION-4829/quotes/',
    'q1': 'https://www.intc.com/filings-reports/all-sec-filings/content/0000050863-26-000079/intc-20260328.htm',
    'q3': 'https://www.intc.com/filings-reports/all-sec-filings/content/0000050863-26-000191/intc-20260926.htm',
    'q2': 'https://www.intc.com/filings-reports/all-sec-filings/content/0000050863-26-000157/intc-20260627.htm',
    'q1remarks': 'https://download.intel.com/newsroom/2026/earnings/1Q2026-Earnings-Call.pdf',
    'q2remarks': 'https://download.intel.com/newsroom/2026/earnings/Intel-Q22026-Earnings-Call.pdf',
    'q3remarks': 'https://d1io3yog0oux5.cloudfront.net/_47986fe477a6ac84fe34efbcbf38dd13/intel/db/887/9273/prepared_remarks/Q3%2726_Prepared_Remarks.pdf',
    'call': 'https://www.marketbeat.com/earnings/reports/2026-10-29-intel-co-stock/',
    'consensus': 'https://stockanalysis.com/stocks/intc/forecast/',
    'quote': 'https://www.schwab.wallst.com/Research/Public/stocks/summary/?symbol=intc',
    'rules': 'https://www.m37.com/spc2026',
    'aws': 'https://aws.amazon.com/ec2/instance-types/x8i/',
    'google': 'https://cloud.google.com/blog/products/compute/c4-vms-based-on-intel-6th-gen-xeon-granite-rapids-now-ga',
    'oracle': 'https://www.intel.com/content/www/us/en/newsroom/news/corporate/intel-oracle-collaborate-on-enterprise-and-agentic-ai.html',
    'mobileye': 'https://ir.mobileye.com/news-releases/news-release-details/mobileye-releases-third-quarter-2026-results-updates-guidance',
    'altera': 'https://www.sec.gov/Archives/edgar/data/50863/000005086325000063/intc-20250414.htm',
    'ireland': 'https://stockanalysis.com/stocks/intc/transcripts/736613-deutsche-bank-2026-technology-conference/',
    'wms': 'https://www.kenan-flagler.unc.edu/wp-content/uploads/2024/12/First-Place-Equity_Team1_Universe_WMS.pdf',
    'jbi': 'https://www.kenan-flagler.unc.edu/wp-content/uploads/2023/12/Equity-1st-place_Columbia-_JBI.pdf',
    'cargo': 'https://www.cfainstitute.org/sites/default/files/-/media/documents/support/research-challenge/challenge/rc-2024-winning-presentation-university-of-waterloo.pdf',
    'unc': 'https://www.kenan-flagler.unc.edu/alpha-challenge-2/archives/',
    'cfa': 'https://www.cfainstitute.org/insights/events/research-challenge/past-champions',
    'runson': 'https://runs-on.com/benchmarks/methodology/',
    'runson_raw': 'https://github.com/runs-on-demo/benchmark-public/tree/3691c0856de7597b2c73d86e4e2f0ee3cd934849/results',
    'aws_prices': 'https://b0.p.awsstatic.com/pricing/2.0/meteredUnitMaps/ec2/USD/current/ec2-ondemand-without-sec-sel/US%20East%20(N.%20Virginia)/Linux/index.json',
    'mediatek': 'https://www.mediatek.com/hubfs/MediaTek-Assets/Pdfs/Quarterly%20Earnings%20Release/2026/Quarterly%20Earnings%20Release-2026Q3/Transcript.pdf',
    'erp': 'https://pages.stern.nyu.edu/~adamodar/pc/implprem/ERPNov26.xlsx',
    'erp_monthly': 'https://pages.stern.nyu.edu/~adamodar/pc/implprem/ERPbymonth.xlsx',
    'trendforce': 'https://www.trendforce.com/presscenter/news/20261022-13279.html',
    'amd_cpu': 'https://newsroom.amd.com/documents/2026/11/84f4476b-f064-4f0f-957c-fe484853e178.pdf?download=1',
    'sp_forecast': 'https://simplywall.st/stocks/us/semiconductors/nasdaq-intc/intel/future',
    'ifast': 'https://fsm.global/sg/article/rcms403584/intel-3q26-pcs-break-the-guide-maintain-sell-at-lower-tp',
    'google_lta': 'https://www.intel.com/content/www/us/en/newsroom/news/artificial-intelligence/intel-google-deepen-collaboration-to-advance-ai-infrastructure.html',
    'ase': 'https://www.sec.gov/Archives/edgar/data/1122411/000095010326016324/dp255760_6k.htm',
    'amkor': 'https://www.sec.gov/Archives/edgar/data/1047127/000104712726000052/amkr-20260930.htm',
    'growth_method': 'https://pages.stern.nyu.edu/~adamodar/New_Home_Page/invfables/growthdeterminants.htm',
    'xeon6980': 'https://www.intel.com/content/www/us/en/products/sku/240777/intel-xeon-6980p-processor-504m-cache-2-00-ghz/specifications.html',
    'xeon8592': 'https://www.intel.com/content/www/us/en/products/sku/237261/intel-xeon-platinum-8592-processor-320m-cache-1-90-ghz/specifications.html',
    'oracle_choices': 'https://www.oracle.com/news/announcement/blog/ai-world-building-the-next-decade-of-oracle-cloud-infrastructure-2026-10-27/',
}


def link(label: str, url: str) -> str:
    return f'<link href="{escape(url, quote=True)}" color="#176A9B"><u>{escape(label)}</u></link>'


W, H, L, R = 1000, 750, 38, 962
INK, MUTED, RULE, ACCENT, PALE, WHITE, RED = [HexColor(h) for h in ['#111111', '#555555', '#C5C5C5', '#0068B5', '#DCE6F1', '#FFFFFF', '#C63F39']]
BLUE2, BLUE3, GRAY = [HexColor(h) for h in ['#5E99C6', '#B9D0E3', '#969696']]
logs = []
screen = OUT / 'm37_intel_initial_screen.pdf'
c = canvas.Canvas(str(screen), pagesize=(W, H), pageCompression=1)
c.setTitle('Intel | Server Growth Drives the Recovery')
c.setAuthor('Thomas Ou')
c.setSubject('M37 stock pitch | LONG at $56.28 | Estimated December 2030 price $82.47 | Modest conviction')


def text(x, top, value, size=12, font='Sans', color=INK, align='left'):
    value = str(value)
    c.setFillColor(color)
    c.setFont(font, size)
    draw = c.drawRightString if align == 'right' else c.drawCentredString if align == 'center' else c.drawString
    draw(x, H - top - size * .84, value)
    width = pdfmetrics.stringWidth(value, font, size)
    start = x - width if align == 'right' else x - width / 2 if align == 'center' else x
    assert start >= 15 and start + width <= W - 15, (c.getPageNumber(), value)
    logs.append({'page': c.getPageNumber(), 'kind': 'text', 'x': start, 'top': top, 'right': start + width, 'bottom': top + size, 'text': value})


def rect(x, top, width, height, color):
    c.setFillColor(color)
    c.rect(x, H - top - height, width, height, fill=1, stroke=0)


def line(x1, top1, x2, top2, color=RULE, width=.7, dash=None):
    c.setStrokeColor(color)
    c.setLineWidth(width)
    c.setDash(dash or [])
    c.line(x1, H - top1, x2, H - top2)
    c.setDash([])


def dot(x, top, radius=3, color=ACCENT):
    c.setFillColor(color)
    c.circle(x, H-top, radius, fill=1, stroke=0)


def para(value, x=L, top=0, width=924, size=13, leading=18, color=INK, font='Sans', align=0):
    value = value.replace('D&A', 'D&amp;A').replace('Q&A', 'Q&amp;A').replace('S&P', 'S&amp;P').replace('R&D', 'R&amp;D')
    p = Paragraph(value, ParagraphStyle('p', fontName=font, fontSize=size, leading=leading, textColor=color, alignment=align))
    _, height = p.wrap(width, 1000)
    p.drawOn(c, x, H - top - height)
    logs.append({'page': c.getPageNumber(), 'kind': 'paragraph', 'x': x, 'top': top, 'right': x+width, 'bottom': top + height, 'text': value})
    assert top + height <= 718, (c.getPageNumber(), top, value[:80])
    return top + height


def logo(x, top, width, alpha=1):
    import re
    import xml.etree.ElementTree as ET
    c.saveState()
    c.setFillAlpha(alpha)
    c.translate(x,H-top)
    c.scale(width/100,-width/100)
    for node in ET.parse(TMP/'intel-logo.svg').getroot().iter():
        if not node.tag.endswith('path'):
            continue
        tokens=re.findall(r'[A-Za-z]|[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?',node.attrib['d'])
        path=c.beginPath();i=0;px=py=sx=sy=0;command=None
        while i<len(tokens):
            if tokens[i].isalpha():command=tokens[i];i+=1
            if command=='Z':path.close();px,py=sx,sy;command=None;continue
            count={'M':2,'L':2,'H':1,'V':1,'C':6}[command]
            v=list(map(float,tokens[i:i+count]));i+=count
            if command=='M':px,py=v;sx,sy=v;path.moveTo(px,py);command='L'
            elif command=='L':px,py=v;path.lineTo(px,py)
            elif command=='H':px=v[0];path.lineTo(px,py)
            elif command=='V':py=v[0];path.lineTo(px,py)
            else:path.curveTo(*v);px,py=v[-2:]
        c.setFillColor(HexColor(node.attrib['fill']));c.setFillAlpha(alpha);c.drawPath(path,fill=1,stroke=0)
    c.restoreState()


def page(n, heading, sub, category):
    rect(0,0,W,H,WHITE)
    text(38,31,'M37',30,'SansB')
    text(38,69,'STOCK PITCH COMPETITION',8.5,'SansB')
    line(181,21,181,106,ACCENT,.7)
    rect(198,20,764,36,ACCENT)
    text(210,25,heading,26,'SansB',WHITE)
    para(sub,198,69,764,19,23,font='SansB')
    logo(883,718,47)
    text(956,727,str(n),13,color=MUTED,align='right')
    text(38,733,'Thomas Ou | Class of 2028',8,color=MUTED)


def section(title,x,top,width):
    size=min(14.5,(width-14)/pdfmetrics.stringWidth(title,'SansB',1))
    if c.getPageNumber() in (2,4,5,8,10):
        rect(x,top,width,25,PALE)
        text(x+width/2,top+5,title,size,'SansB',align='center')
    else:
        text(x+3,top+3,title,size,'SansB')
        line(x,top+24,x+width,top+24,INK,.8)


def bullet(value,x,top,width,size=13.5):
    text(x,top+1,'\u2022',size,'SansB')
    return para(value,x+16,top,width-16,size,size+4)


def outline(x,top,width,height,color=RED,dash=(5,3)):
    c.setStrokeColor(color);c.setLineWidth(1.2);c.setDash(dash)
    c.rect(x,H-top-height,width,height,fill=0,stroke=1);c.setDash([])


def foot(value):
    line(L, 679, R, 679, RULE, .5)
    para(value, top=687, size=9, leading=10, color=MUTED)


def arrow(x1, y1, x2, y2, color=ACCENT):
    from math import atan2, cos, sin
    line(x1,y1,x2,y2,color,1)
    a=atan2(y2-y1,x2-x1)
    for d in (-.5,.5):
        line(x2,y2,x2-7*cos(a+d),y2-7*sin(a+d),color,1)


def bracket(x1, x2, top, label, color=ACCENT):
    line(x1,top+5,x1,top,color,1)
    line(x1,top,x2,top,color,1)
    line(x2,top,x2,top+5,color,1)
    text((x1+x2)/2,top-16,label,10.5,'SansB',color,align='center')


def note(num, title, body, x, top, width, color=ACCENT):
    dot(x+8,top+8,8,color)
    text(x+8,top+3,str(num),9,'SansB',WHITE,align='center')
    text(x+24,top,title,12,'SansB',color)
    return para(body,x+24,top+20,width-24,11.6,16)



def table(headers, rows, top, widths, x=L, row_h=34, size=12, highlights=(), alignments=None):
    total = sum(widths)
    alignments = alignments or [0] + [2] * (len(widths) - 1)
    rect(x, top, total, 29, ACCENT)
    left = x
    for i,h in enumerate(headers):
        para(str(h), left+8, top+7, widths[i]-16, 11.2, 12, WHITE, 'SansB', alignments[i])
        left += widths[i]
    y=top+29
    for i,row in enumerate(rows):
        if i in highlights:
            rect(x,y,total,row_h,PALE)
        left=x
        for j,v in enumerate(row):
            font = 'SansB' if i in highlights else 'Sans'
            cell_size = size
            pp=Paragraph(str(v),ParagraphStyle('cell',fontName=font,fontSize=cell_size,leading=size+3,textColor=INK,alignment=alignments[j]))
            _,ph=pp.wrap(widths[j]-16,500)
            assert ph<=row_h-8,(c.getPageNumber(),str(v),ph,row_h)
            para(str(v),left+8,y+(row_h-ph)/2,widths[j]-16,cell_size,size+3,INK,font,alignments[j])
            left+=widths[j]
        line(x,y+row_h,x+total,y+row_h)
        y+=row_h
    line(x,top,x,y,INK,.6);line(x+total,top,x+total,y,INK,.6)
    col=x
    for w in widths[:-1]:
        col+=w;line(col,top,col,y,INK,.45)
    return y


def number(value):
    return f'({-value:.2f})' if value < 0 else f'{value:.2f}'


def grid(x, top, width, height, maximum, ticks, minimum=0, suffix=''):
    def yy(v): return top+height-(v-minimum)/(maximum-minimum)*height
    for v in ticks:
        y=yy(v)
        line(x,y,x+width,y, RULE if v else GRAY,.5 if v else .8)
        text(x-9,y-5,f'{v:g}{suffix}',10,color=MUTED,align='right')
    return yy


def legend(items,x,top,gap=125):
    for i,(name,color) in enumerate(items):
        rect(x+i*gap,top+2,10,10,color)
        text(x+16+i*gap,top,name,10.5)


MARKET = json.loads((THESIS / 'market/market_share_bridge_results.json').read_text())
LIQ = json.loads((THESIS / 'root/owned_quarterly_cash_results.json').read_text())
BENCH = json.loads((RUN / 'workload/matched_build_results.json').read_text())
BASE_CPU = MARKET['FY2026_baselines']['favorable_estimate_B']
REPAIR = ROOT / 'work/three_hour/active_research/intel_weakness_repair_2026_11_06'
CPU_CHECK = json.loads((REPAIR / 'cpu/cpu_ramp_results.json').read_text())
FACTORY_CHECK = json.loads((REPAIR / 'factory/factory_results.json').read_text())
VALUE_CHECK = json.loads((REPAIR / 'valuation/current_hurdles_results.json').read_text())
JOINT_CHECK = json.loads((REPAIR / 'valuation/delivery_joint_results.json').read_text())
LIQ_CHECK = json.loads((REPAIR / 'valuation/quarterly_overlay_results.json').read_text())
RESOLUTION = ROOT / 'work/three_hour/active_research/intel_valuation_resolution_2026_11_06'
EXIT_CHECK = json.loads((RESOLUTION / 'valuation/valuation_resolution_results.json').read_text())
FUNDING = json.loads((RESOLUTION / 'claims/claims_and_funding_results.json').read_text())
REBUILD = ROOT / 'work/three_hour/active_research/intel_fundamental_rebuild_2026_11_06'
REVERSE = json.loads((REBUILD / 'valuation/valuation_rebuild_results.json').read_text())
PACK_CHECK = json.loads((REBUILD / 'factory/packaging_margin_controls.json').read_text())
DEFENSE_RUN = ROOT / 'work/three_hour/active_research/intel_defense_strengthening_2026_11_07'
DEFENSE_CASH = json.loads((DEFENSE_RUN / 'valuation/funded_cash_bridge_results.json').read_text())['cases']
COMBINED_FUNDED = DEFENSE_CASH['joint_plus_CPU_delay']
COMBINED_CAPITAL = DEFENSE_CASH['joint_plus_CPU_delay_plus_2031_2040_capital060']
REVERSE_12 = [r for r in REVERSE['reverse_operating_thresholds'] if r['annual_return_hurdle'] == .12]
VALUATION_RUN = Path('/Users/thomasou/Github/intel-investment-research/research/valuation_comps_2026_11_08')
PEER_PRODUCTS = json.loads((VALUATION_RUN / 'products/intel_amd_comparison.json').read_text())
PEER_FOUNDRY = json.loads((VALUATION_RUN / 'foundry/foundry_comps_audit.json').read_text())
PEER_PACKAGING = json.loads((VALUATION_RUN / 'packaging/packaging_comps_audit.json').read_text())
VALUATION_UPDATE = json.loads((VALUATION_RUN / 'valuation_results.json').read_text())
ECONOMICS_RUN = VALUATION_RUN.parent / 'valuation_economics_2026_11_08'
OPERATING_REVIEW = json.loads((ECONOMICS_RUN / 'operating_range/results.json').read_text())
CAPITAL_REVIEW = json.loads((ECONOMICS_RUN / 'capital_productivity/results.json').read_text())
CAPITAL_SOURCES = json.loads((ECONOMICS_RUN / 'capital_productivity/source_inputs.json').read_text())
SHARE_STRESS = OPERATING_REVIEW['isolated_share_controls']['continued_share_loss_incumbent_2028to2030_ASP']
SHARE_VALUES = SHARE_STRESS['values']['0.10625']
SHARE_HURDLES = OPERATING_REVIEW['share_identity']['three_year_ASP_hurdle_from_incumbent2027_and42pctshare']
assert OPERATING_REVIEW['input_sha256']['active_case.json'] == hashlib.sha256((THESIS / 'root/active_case.json').read_bytes()).hexdigest()
PRODUCTS = PEER_PRODUCTS['companies']
FOUNDRIES = {r['ticker']: r for r in PEER_FOUNDRY['companies']}
PEER_COMPARISON = VALUATION_UPDATE['product_comparison']
PEER_ROWS = []
for ticker, group in [('INTC', 'Integrated products + fabs'), ('AMD', 'Fabless CPU / GPU products')]:
    v = PRODUCTS[ticker]['derived_valuation']
    PEER_ROWS.append([ticker, group, f"{v['EV_with_book_NCI_TTM_revenue']:.1f}x", f"{v['EV_with_book_NCI_TTM_reported_operating_EBITDA_proxy']:.1f}x", f"{v['price_FY2027_adjusted_EPS']:.1f}x"])
for ticker, group in [('TSM', 'Leading-edge foundry'), ('GFS', 'Specialty foundry'), ('UMC', 'Mature-node foundry')]:
    v = FOUNDRIES[ticker]['derived']
    PEER_ROWS.append([ticker, group, f"{v['ev_ttm_sales']:.1f}x", f"{v['ev_ttm_reported_ebit_plus_da']:.1f}x", 'N/A' if ticker == 'UMC' else f"{v['fy2027_adjusted_pe_at_spot_fx']:.1f}x"])
v = PEER_PACKAGING['companies']['AMKR']['metrics']
PEER_ROWS.append(['AMKR', 'Outsourced assembly / test', f"{v['ev_sales']:.1f}x", f"{v['ev_operating_ebitda']:.1f}x", 'N/A'])
PEER_ROWS.append(['ASX', 'Packaging / test + EMS', 'N/A', 'N/A', 'N/A'])
PEER_FILINGS = ' | '.join([
    link('Intel', URL['q3']),
    link('AMD', PRODUCTS['AMD']['balance_sheet']['source_url']),
    link('TSMC', PEER_FOUNDRY['sources']['tsm_q3_fs']['url']),
    link('GFS', PEER_FOUNDRY['sources']['gfs_q3_fs']['url']),
    link('UMC', PEER_FOUNDRY['sources']['umc_q3_fs']['url']),
    link('Amkor', URL['amkor']), link('ASE', URL['ase'])])
PEER_FORECASTS = ' | '.join(link(ticker, f'https://stockanalysis.com/stocks/{ticker.lower()}/forecast/') for ticker in ('INTC', 'AMD', 'TSM', 'GFS'))
REFERENCE, ENTRY_LIMIT = 56.28, 40.0
RETURN_YEARS = EXIT_CHECK['quotes_and_horizons']['current']['years_to_exit']
def price_return(target, entry=REFERENCE):
    return (target / entry) ** (1 / RETURN_YEARS) - 1

def funding_case(name, rate=.08):
    return next(r for r in FUNDING['cases'][name] if r['timing']=='concentrated_timing_stress' and r['annual_simple_rate']==rate and r['immediate_cash_tax_benefit_fraction']==0)

CPU_FUND = funding_case('one_quarter_CPU_ramp_delay')
FACTORY_FUND = funding_case('Foundry_breakeven_also_applies_to_terminalROC_joint_cases')
assert LIQ['input_files']['active_case']['sha256'] == hashlib.sha256((THESIS/'root/active_case.json').read_bytes()).hexdigest()

# 1. Recommendation and three investment arguments.
page(1,'Intel: Server Growth Drives the Recovery','LONG at $56.28 | $82.47 December 2030 target | Modest conviction','')
rect(38,115,924,34,PALE)
para('<b>46.5% potential price appreciation, or 9.6% a year.</b> I favor the operating recovery, with limited valuation cushion at this price.',48,123,904,12.8,17)
text(260,159,'Why the Business Can Improve',17,'SansB',align='center')
line(179,179,341,179,INK,1)
text(738,159,'What My Forecast Requires',17,'SansB',align='center')
line(623,179,853,179,INK,1)
claims=[
 ("Intel can sell more server chips even as its market share falls",
  '<b>2027 units rise 17.6%:</b> industry shipments grow 40% while Intel share falls from 50% to 42%. The $31.74B CPU forecast also needs 21.9% higher annual average selling price (ASP).'),
 ('Newer Xeon chips can lift Intel\'s average selling price',
  '<b>25% unit growth and 8% ASP growth in 2028</b> lift company sales to $90.01B, versus $83.72B consensus. Cloud adoption supports demand; these growth rates are my assumptions.'),
 ('Smaller factory losses can turn more profit into cash',
  '<b>Factory recovery and added packaging lift operating profit by $7.73B.</b> That is 31.5% of forecast profit growth in 2027-30, while capital spending totals $124.5B.')]
for i,(claim,argument) in enumerate(claims):
    y=198+i*111
    pth=c.beginPath();pth.moveTo(38,H-y);pth.lineTo(437,H-y);pth.lineTo(469,H-y-46);pth.lineTo(437,H-y-92);pth.lineTo(38,H-y-92);pth.close()
    c.setFillColor(ACCENT);c.drawPath(pth,fill=1,stroke=0)
    text(69,y+20,str(i+1),45,'Sans',WHITE,align='center')
    para(claim,104,y+17,326,15.2,20,WHITE,'SansB')
    rect(495,y,467,92,HexColor('#F2F2F2'))
    para(argument,512,y+12,433,14.1,19)
rect(38,539,924,28,ACCENT)
text(500,544,'My forecast: 2028 revenue 7.5% above analyst consensus',16,'SansB',WHITE,align='center')
table(['Company revenue ($B)','My forecast','Consensus','Difference'],[
 ['2027E','72.42','69.27','+4.6%'],['2028E','90.01','83.72','+7.5%']
],579,[369,185,185,185],row_h=29,size=13,highlights=(1,))
foot('NASDAQ: INTC. Sources: '+link('November 6, 2026 regular-session close',URL['fresh_quote'])+'; '+link('Intel Q3 filing',URL['q3'])+'; '+link('TrendForce',URL['trendforce'])+'; '+link('S&P Global via Simply Wall St',URL['sp_forecast'])+'; author estimates. Returns run from November 6, 2026 to December 31, 2030 and exclude dividends. The same operating forecast gives 6.7% annually at the higher discount rate. Pages 7-9 show valuation and downside; page 10 states the reasons to change the call.')
c.showPage()

# 3. Business and consensus.
page(2,'Business and Expectations','The disagreement is how much growth becomes earnings and cash','')
section('Products sell chips; Foundry supplies manufacturing and packaging',38,124,924)
for x,w,title,body in [
 (48,258,'INTEL PRODUCTS','Xeon server CPUs and client CPUs<br/>Custom silicon and network products'),
 (371,258,'INTEL FOUNDRY','Internal manufacturing services<br/>External wafers and packaging'),
 (694,258,'CONSOLIDATED INTEL','External customer sales<br/>Products + Foundry earnings')]:
    text(x+5,167,title,14,'SansB',ACCENT)
    para(body,x+5,195,w-10,12.5,17)
text(336,185,'+',27,'SansB',align='center');arrow(633,202,683,202,INK)
text(494,240,'Internal manufacturing revenue is eliminated from consolidated sales',11,'SansI',MUTED,align='center')
section('Server CPUs drive 60% of revenue growth ($B)',38,270,467)
section('Forecast versus published consensus ($B)',528,270,434)
legend([('Server CPU',ACCENT),('Client products',BLUE2),('Other',GRAY)],71,309,141)
yy=grid(83,352,384,185,130,[0,40,80,120])
for i,y in enumerate([2027,2028,2030]):
    r=ROWS[y]; vals=[r['CPU_revenue_B'],r['CCPG_revenue_B'],r['consolidated_revenue_B']-r['CPU_revenue_B']-r['CCPG_revenue_B']];x=112+i*126;cum=0
    for v,col in zip(vals,[ACCENT,BLUE2,GRAY]):
        rect(x,yy(cum+v),53,yy(cum)-yy(cum+v),col)
        text(x+26.5,(yy(cum+v)+yy(cum))/2-5,f'{v:.1f}',12,'SansB',WHITE,align='center');cum+=v
    text(x+26.5,yy(cum)-19,f'{cum:.2f}',12.5,'SansB',align='center');text(x+26.5,546,str(y)+'E',12,align='center')
table(['Company revenue','2027E','2028E'],[
 ['My forecast','72.42','90.01'],['S&P Global consensus','69.27','83.72'],['Difference ($B)','+3.16','+6.30'],['Difference (%)','+4.6%','+7.5%']
],310,[234,100,100],x=528,row_h=37,size=12.3,highlights=(0,3))
outline(864,451,94,36)
bullet('<b>Server CPU sales add $28.33B</b> of the $47.33B increase in company revenue from 2027 to 2030.',48,585,447,13.5)
bullet('<b>Products make up 94% of my 2027 sales forecast.</b> No major new external wafer customer is needed.',48,628,447,13.5)
bullet('<b>2027 adjusted EPS: about $2.50 in my model versus $1.80 published consensus.</b> My proxy uses 11% tax and 5.51B shares; analyst adjustments may differ. Stock compensation still costs shareholders in the cash model.',538,496,414,12.6)
bullet('<b>Analysts already expect cash recovery.</b> Published free cash flow rises from -$4.16B in 2027 to +$4.07B in 2028. Its definition differs from my parent-cash measure; I cannot claim a matched cash-flow beat.',538,592,414,12.6)
foot('Sources: '+link('Intel segment definitions',URL['q3'])+'; '+link('S&P via Simply Wall St',URL['sp_forecast'])+' (revenue snapshot Nov. 6; cash snapshot Nov. 8); '+link('S&P adjusted EPS via StockAnalysis',URL['consensus'])+' (updated Nov. 5); analyst estimates. Other sales include other DCAI, net Other, legacy external Foundry and new packaging. EPS is a presentation proxy, not guidance or a complete GAAP forecast. Detailed accounting and refreshed consensus are in defense note 6.')
c.showPage()

# 4. Shipment and market-size requirements.
page(3,'Thesis 1: A Larger Server CPU Market','2027 can grow through share loss; later years need losses to slow','')
section('1. Market growth can outweigh falling unit share',38,123,470)
section('2. Volume alone does not reach the sales forecast',532,123,430)
yy=grid(79,191,400,173,150,[0,50,100,150]);xs=[98,200,302,404]
for i,((lo,hi),col,label) in enumerate(zip([(0,100),(100,140),(117.6,140),(0,117.6)],[GRAY,BLUE2,RED,ACCENT],['100','+40.0','-22.4','117.6'])):
    rect(xs[i],yy(hi),48,yy(lo)-yy(hi),col);text(xs[i]+24,yy(hi)-18,label,13,'SansB',col,align='center')
    if i<3:line(xs[i]+48,yy([100,140,117.6][i]),xs[i+1],yy([100,140,117.6][i]),GRAY,.7,[3,3])
    para(['2026 Intel','Market<br/>growth','Share<br/>50% to 42%','2027 Intel'][i],xs[i]-16,376,80,11,14,align=1)
text(87,159,'Shipment index: Intel 2026 = 100',11,color=MUTED)
unit_sales=BASE_CPU*1.176;mix_increment=ROWS[2027]['CPU_revenue_B']-unit_sales
ry=grid(572,191,358,173,35,[0,10,20,30]);rx=[585,680,775,870]
vals=[BASE_CPU,unit_sales-BASE_CPU,mix_increment,ROWS[2027]['CPU_revenue_B']];cum=0
for i,v in enumerate(vals):
    start=0 if i in (0,3) else cum;end=v if i in (0,3) else cum+v
    rect(rx[i],ry(end),46,ry(start)-ry(end),[GRAY,BLUE2,ACCENT,INK][i]);text(rx[i]+23,ry(end)-18,('+' if i in (1,2) else '')+f'{v:.2f}',13,'SansB',align='center')
    if i<3:cum=end;line(rx[i]+46,ry(cum),rx[i]+95,ry(cum),GRAY,.7,[3,3])
    para(['2026E CPU<br/>revenue','Unit<br/>growth','Required<br/>ASP / mix','2027E CPU<br/>revenue'][i],rx[i]-18,376,82,11,14,align=1)
text(579,159,'CPU revenue bridge ($B)',11,color=MUTED)
outline(764,ry(31.739)-24,68,ry(unit_sales)-ry(31.739)+32)
bullet('<b>1.40 x 42% / 50% - 1 = 17.6% unit growth.</b> Even with eight points of share loss, Intel would sell more chips in this scenario.',48,429,450,13.5)
bullet('<b>Average selling price must rise 21.9%, including mix.</b> If industry shipments grow only 30%, the same sales target needs 31.3% higher average selling prices, including mix.',542,429,410,13.5)
section('By 2030, lower share requires much stronger price and mix',38,507,924)
required=[]
for g in [.2,.3,.4,.5]:
    units=(1+g)*.42/.50-1;asp=ROWS[2027]['CPU_revenue_B']/BASE_CPU/(1+units)-1
    required.append((g,units,asp))
table(['Intel shipment share in 2030',*[f"{r['2030_shipment_share']:.0%}" for r in SHARE_HURDLES]],[
 ['Annual ASP growth needed for $60.07B sales',*[f"{r['required_annual_ASP_growth_2028to2030']:.1%}" for r in SHARE_HURDLES]],
 ['CPU sales at 5% annual ASP growth ($B)',*[f"{ROWS[2027]['CPU_revenue_B']*1.30*1.20*1.10*r['2030_shipment_share']/.42*1.05**3:.2f}" for r in SHARE_HURDLES]],
],544,[420,126,126,126,126],row_h=32,size=12.5,highlights=(1,))
outline(836,544,126,93)
para('<b>The later forecast needs share losses to slow.</b> At 33% shipment share and 5% annual ASP growth, 2030 CPU sales reach $49.54B, versus $60.07B in my forecast. Market growth alone does not close that gap.',48,642,904,12.6,17)
foot('Source: '+link('TrendForce October 22 outlook',URL['trendforce'])+'; analyst calculations. Lower table starts at $31.74B CPU sales and 42% shipment share in 2027, then assumes industry unit growth of 30% / 20% / 10% in 2028-30. That later market path is a diagnostic assumption, not a published forecast. ASP includes mix. The full share-loss scenario and original 2027 sensitivity are in defense note 15.')
c.showPage()

# 4. Comparable-company valuation.
page(4,'Valuation Compared with Peers','Intel costs more than AMD relative to expected 2027 earnings','')
table(['Company','Economic reference','TTM EV / sales','TTM EV / (EBIT + D&A)','FY2027 adj. P/E'],PEER_ROWS,126,[92,262,145,221,204],row_h=32,size=12,highlights=(0,),alignments=[0,0,2,2,2])
para('November 6 closes; trailing periods end September 2026. EV adds book NCI and financial debt, deducts identified cash / marketables, and excludes leases. EBIT + D&A is a reported operating proxy, not adjusted EBITDA; IFRS lease accounting remains different. ASX is excluded pending share / accounting alignment; UMC forward data are stale.',42,388,916,10.5,13.5,color=MUTED)
section('Share price / expected 2027 adjusted earnings',38,439,461)
section('Intel must keep spending on its factories',523,439,439)
bar_x, bar_w = 186, 248
for i,(label,value,color) in enumerate([
    ('Intel at $56.28',PRODUCTS['INTC']['derived_valuation']['price_FY2027_adjusted_EPS'],ACCENT),
    ('AMD at $449.04',PRODUCTS['AMD']['derived_valuation']['price_FY2027_adjusted_EPS'],GRAY),
]):
    y=491+i*47
    text(48,y+3,label,12,'SansB')
    rect(bar_x,y,bar_w*value/35,20,color)
    text(bar_x+bar_w*value/35+8,y+3,f'{value:.1f}x',12,'SansB',color)
text(48,594,'Intel carries a 22.8% forward P/E premium',13,'SansB',ACCENT)
para("Pricing Intel at AMD's earnings multiple gives <b>$45.82</b>. That is a comparison using analyst forecasts, not my estimate of Intel's value.",48,618,441,12,16)
text(536,477,'Cash capital spending / sales, past 12 months',12,'SansB')
for i,(ticker,color) in enumerate([('INTC',ACCENT),('AMD',GRAY)]):
    v=PRODUCTS[ticker]['derived_TTM']['cash_capex_revenue_pct']; y=503+i*31
    text(536,y+3,'Intel' if ticker=='INTC' else 'AMD',12,'SansB')
    rect(596,y,288*v/30,18,color)
    text(596+288*v/30+8,y+2,f'{v:.1f}%',12,'SansB',color)
para("<b>EBITDA does not deduct spending on factories.</b> Intel must fund its factories; AMD pays suppliers to manufacture chips. AMD's 2027 earnings also assume much faster growth. I use the cash-flow model to judge Intel's value.",536,574,413,12,16)
foot('Primary filings: '+PEER_FILINGS+'. Adjusted 2027 forecasts: '+PEER_FORECASTS+' (S&P Global via StockAnalysis; accessed November 8). TSM/UMC ADR and FX adjustments use issuer ratios and Nov. 6 TWD/USD 32.768. GFS deducts current/noncurrent marketables; UMC uses approximate cash-only EV. Detailed inputs, exclusions and market-size analysis are in the defense notes.')
c.showPage()

# 5. Actual momentum and a testable forecast ramp.
page(5,'Thesis 2: Higher-End Xeon Sales Must Last','My forecast depends on higher-end Xeon sales lasting beyond Q4','')
section('CPU sales: derived actuals and my quarterly forecast ($B)',38,123,575)
section('Why the stronger mix could last',637,123,325)
legend([('Derived CPU sales',GRAY),('Forecast',ACCENT)],77,162,249)
yy=grid(79,215,510,188,10,[0,2,4,6,8,10])
qvals=[4.117,5.311,5.918,CPU_CHECK['owned_Q4']['CPU_B']]+[q['CPU_revenue_B'] for q in CPU_CHECK['quarterly_2027']]
for i,v in enumerate(qvals):
    x=92+i*63;col=GRAY if i<3 else ACCENT
    rect(x,yy(v),37,yy(0)-yy(v),col)
    text(x+18.5,yy(v)-18,f'{v:.2f}',11.5,'SansB',col,align='center')
    text(x+18.5,416,'Q'+str(i%4+1),11,align='center')
text(205,437,'2026',12,'SansB',align='center');text(457,437,'2027E',12,'SansB',align='center')
line(267,201,267,411,RED,1,[4,3]);text(276,187,'Forecast begins',10.5,'SansB',RED)
para('<b>Q4 CPU sales are my estimate, not company guidance.</b> The $6.81B estimate assumes DCAI +17% and Other DCAI +25% sequentially. Intel guided DCAI to mid-teens growth, with purpose-built silicon growing faster.',48,468,555,12.8,17.5)
bullet('<b>The transition is visible.</b> Q3 server ASP rose 54% and units 10% year over year. Premium mix drove most of the ASP increase; Granite Rapids is now Intel\'s largest server family.',647,164,305,13.1)
bullet('<b>Customers have committed.</b> Intel reported signed long-term DCAI agreements, including Google. They support demand persistence; quantities and net-price floors are undisclosed.',647,287,305,13.1)
bullet('<b>Flat estimated Q4 ASP in 2027:</b> company sales are $71.17B in 2027 and $88.32B in 2028, still 5.5% above 2028 consensus. The 2028 unit and ASP assumptions stay unchanged.',647,410,305,13.1)
section('A first-half miss makes the required second-half ramp much steeper',38,550,924)
table(['2027 H1 outcome','H1 CPU sales ($B)','H2 needed for $31.74B','H2 growth vs. H1'],[
 ['My forecast','14.11','17.63','+25.0%'],['5% below forecast','13.40','18.34','+36.8%']
],582,[300,208,208,208],row_h=29,size=12.3,highlights=(1,))
foot('Sources: '+link('Intel Q1',URL['q1'])+' / '+link('Q2',URL['q2'])+' / '+link('Q3 filings',URL['q3'])+'; '+link('Q1 agreements, p.4',URL['q1remarks'])+'; '+link('Q3 product mix and guidance',URL['q3remarks'])+'. CPU sales = Data Center and AI (DCAI) revenue less rounded Other DCAI; quarterly/YTD totals differ by $14M. Q4 is estimated. Flat-ASP scenario holds Q4 ASP through 2027 with the same unit path, then +25% units / +8% ASP in 2028. Core 2027 growth includes $5.10B of exit carryover and $4.49B of further ramp; no price floor is established.')
c.showPage()

# 6. Distinguish reported improvement from the required factory recovery.
page(6,'Thesis 3: Factory Losses Must Shrink','A two-year delay lowers the 2030 estimate to $79.59; breakeven gives $75.32','')
section('Quarterly Foundry operating loss ($B)',38,123,449)
section('What drove the Q3 year-over-year improvement?',511,123,451)
yy=grid(80,193,379,206,3,[0,1,2,3])
for i,(label,v) in enumerate([('Q1 2026',2.437),('Q2 2026',2.089),('Q3 2026',1.853),('2027E avg.',1.0)]):
    x=104+i*91;col=GRAY if i<3 else ACCENT
    rect(x,yy(v),49,yy(0)-yy(v),col)
    text(x+24.5,yy(v)-20,f'{v:.2f}',12.5,'SansB',align='center')
    text(x+24.5,410,label,10.5,align='center')
line(359,181,359,428,RED,1,[4,3])
para('<b>46% lower loss than Q3</b><br/>needed for the 2027 forecast',278,151,193,11.7,15,color=ACCENT,align=1)
table(['Q3 Foundry EBIT change ($M)','Amount'],[
 ['Lower period charges','+793'],['Higher operating expenses','(219)'],['Other net change (calculated)','(106)'],['Reported improvement','+468']
],164,[341,110],x=511,row_h=33,size=12,highlights=(3,))
para('<b>The charge benefit exceeds the reported gain.</b> It includes process and inventory costs; it is not all nonrecurring. Removing it is a diagnostic, not normalized earnings.',521,340,431,13.2,18)
para('<b>Management reports lower node costs:</b> Intel 3 costs down about 15% and Intel 18A costs down about 40% since Q1. Those gains are already in current results.',48,454,904,13.2,18)
section('Foundry paths | 2030 target at 10.625%',38,497,487)
section('Packaging margins alone add little',549,497,413)
fc=FACTORY_CHECK['cases']['0.10625']
table(['Foundry path','2030 EBIT ($B)','Target'],[
 ['My forecast','2.50',f"${fc['owned_base']['Dec2030_target_USD']:.2f}"],
 ['Recovery two years late','(0.75)',f"${fc['two_year_delay']['Dec2030_target_USD']:.2f}"],
 ['Breakeven; no later profit','0.00',f"${fc['breakeven_only']['Dec2030_target_USD']:.2f}"]
],531,[287,100,100],row_h=28,size=10.8,highlights=(0,))
pack_controls = PACK_CHECK['results']['0.10625']
table(['Program operating margin','2030 target'],[
 ['20% margin',f"${pack_controls['rounded_ASE_ATM_Q3_margin20pct_control']['Dec2030_target_USD']:.2f}"],
 ['Forecast: 25% to 27%','$82.47'],
 ['30% margin',f"${pack_controls['Intel_attributed_aspiration30pct_control']['Dec2030_target_USD']:.2f}"]
],531,[281,132],x=549,row_h=28,size=10.8,highlights=(1,))
para('ASE reported 20% assembly/test/material operating margin; its mix differs from Intel. A 30% packaging margin gives <b>9.8% annual return</b>, or 6.8% at the higher discount rate.',48,647,904,11.5,14)
foot('Sources: '+link('Intel Q2',URL['q2'])+' / '+link('Q3',URL['q3'])+'; '+link('ASE Q3 results',URL['ase'])+'; analyst scenarios. Values use 10.625% unless stated. Factory stresses hold packaging fixed. Base margin: 25% in 2030, 26% in 2031, 27% thereafter. Packaging scenarios change total margins from 2030, including embedded profit; output and capital stay fixed. Peer margins do not validate Intel fees or scale. $7B sales and factory recovery remain forecasts.')
c.showPage()

# 7. Valuation at the quoted price, with funded downside cases.
page(7,'Valuation: $82.47 by December 2030','The long depends on earnings and cash growth; the initial valuation cushion is limited','')
v26,v30=M['values']['2026'],M['values']['2030']
funded_joint=next(r for r in FACTORY_FUND['target_effects'] if r['asset_rate']==.11555 and r['terminal_ROC']==.15)['funded_Dec2030_target_USD']
decision_core=DEFENSE_CASH['core']['funded_target_USD']
decision_joint=DEFENSE_CASH['selected_joint']['funded_target_USD']
core_limit=decision_core/1.15**RETURN_YEARS
joint_limit=decision_joint/1.12**RETURN_YEARS
required_core=REFERENCE*1.15**RETURN_YEARS
required_joint=REFERENCE*1.12**RETURN_YEARS
section('Cash-flow valuation ($B, except per share)',38,123,533)
section('Annualized returns from $56.28',595,123,367)
table(['Value component','Dec. 2026','Dec. 2030'],[
 ['Value of operating cash through 2040',f'{v26["explicit_operating_PV_B"]:.2f}',f'{v30["explicit_operating_PV_B"]:.2f}'],
 ['Value of operating cash from 2041',f'{v26["terminal_operating_PV_B"]:.2f}',f'{v30["terminal_operating_PV_B"]:.2f}'],
 ['Tax benefits from financing',f'{v26["financing_shield_PV_B"]:.2f}',f'{v30["financing_shield_PV_B"]:.2f}'],
 ['Net assets and commitments',f'{v26["equity_B"]-v26["total_operating_value_B"]-v26["financing_shield_PV_B"]:.2f}',f'{v30["equity_B"]-v30["total_operating_value_B"]-v30["financing_shield_PV_B"]:.2f}'],
 ['Equity value',f'{v26["equity_B"]:.2f}',f'{v30["equity_B"]:.2f}'],['Per share','$56.14','$82.47']
],160,[303,115,115],row_h=31,size=12,highlights=(4,5))
table(['Scenario','2030 target','Annual %'],[
 ['Main forecast','$82.47','9.6%'],
 ['Main, higher discount rate','$73.56','6.7%'],
 ['Factory + investment stress','$64.74','3.4%'],
 ['Stress + CPU delay',f"${COMBINED_FUNDED['funded_target_USD']:.2f}",f"{price_return(COMBINED_FUNDED['funded_target_USD']):.1%}"],
 ['Stress + CPU + extra capital',f"${COMBINED_CAPITAL['funded_target_USD']:.2f}",f"{price_return(COMBINED_CAPITAL['funded_target_USD']):.1%}"],
 ['Broader operating downside','$38.13','(9.0%)'],
],160,[197,85,85],x=595,row_h=31,size=10.6,highlights=(0,))
para('<b>The adverse cases matter.</b> Combined setbacks can erase the return or produce a loss. No probabilities are assigned to these scenarios.',605,392,347,12.4,16.5)
para('<b>A higher discount rate reduces value.</b> At 11.555%, December 2026 value is $48.56 versus $56.14 at 10.625%. The operating forecast is unchanged.',48,396,513,12.8,17.3)
section('What the target means for the recommendation',38,469,924)
table(['Date','Price / value','Meaning'],[
 ['November 6, 2026','$56.28','Reference price for the LONG recommendation'],
 ['December 31, 2026','$56.14','Model planning value; little initial valuation cushion'],
 ['December 31, 2030','$82.47','Forecast exit value; 46.5% appreciation over 4.15 years'],
],506,[230,150,544],row_h=32,size=11.9,alignments=[0,2,0],highlights=(2,))
para('<b>I accept a modest-return long on the preferred operating forecast.</b> The thesis requires server demand, richer product mix and factory recovery to produce cash. It does not establish a large present discount or an above-market expected return.',48,643,904,11.8,15.2)
foot('Sources: author model; '+link('November 6 quote',URL['fresh_quote'])+'; '+link('NYU ERP data',URL['erp_monthly'])+'. Main operating rate: 10.625%; other displayed cases: 11.555%. Funded cases include 8% revolver costs where required; future access is assumed and fees are unmodeled. The broader downside is a separate adverse bundle. Planning value and quote differ by 55 days. APV values financing tax benefits separately; detailed assumptions are in the defense notes.')
c.showPage()

# 8. Scenario effects and their economic channels.
page(8,'What Could Go Wrong','Slower sales or factory recovery would lower the estimated share price','')
text(38,128,'Change from the investment case',11.5,'SansB');text(535,128,'December 2026 value / share',11.5,'SansB',align='center');text(823,128,'2030 target',10.5,'SansB',align='right');text(957,117,'Annual return',10.5,'SansB',align='right');text(957,132,'from $56.28',10.5,'SansB',align='right');line(38,151,962,151,INK,1)
delay=next(r for r in JOINT_CHECK['cases'] if r['case'].startswith('2027 ramp delayed') and r['rate']==.10625)
joint=next(r for r in JOINT_CHECK['cases'] if r['case'].startswith('Foundry breakeven') and r['rate']==.11555 and r['terminal_ROC_assumption']==.15)
scenarios=[('Investment case',56.14,82.47,'9.6%'),
 ('CPU ramp one quarter late; no catch-up',delay['planning_value_USD'],delay['target2030_USD'],f"{price_return(delay['target2030_USD']):.1%}"),
 ('Foundry breakeven; no later profit',51.30550520634877,75.32398954283198,'7.3%'),
 ('Higher discount rate: 11.555%',48.56,73.56,'6.7%'),
 ('Shipment share falls to 33% by 2030',SHARE_VALUES['2026']['price_USD'],SHARE_VALUES['2030']['price_USD'],f"{price_return(SHARE_VALUES['2030']['price_USD']):.1%}"),
 ('Factory breakeven; more investment; 11.555% rate',joint['planning_value_USD'],joint['target2030_USD'],f"{price_return(joint['target2030_USD']):.1%}"),
 ('One $3B packaging program absent',50.97,74.80,'7.1%'),
 ('Broader operating downside + 11.555% rate',25.22,38.13,'(9.0%)')]
x0=361;px=lambda v:x0+328*v/65
for i,(label,value,target,ret) in enumerate(scenarios):
    y=165+i*32.5
    if i==0:rect(38,y-3,924,29.5,PALE)
    if i==len(scenarios)-1:line(38,y-6,962,y-6,INK,1)
    text(46,y+7,label,10.8,'SansB' if i==0 else 'Sans');rect(x0,y+1,px(value)-x0,23,ACCENT if i==0 else RED if i==len(scenarios)-1 else BLUE2)
    text(740,y+6,f'${value:.2f}',11,'SansB',align='right');text(823,y+6,f'${target:.2f}',11,align='right');text(957,y+6,ret,11,align='right')
line(px(56.28),156,px(56.28),416,RED,1,[3,3]);text(px(56.28),427,'$56.28 reference quote',10,'SansB',RED,align='center')
section('The operating results that would change my forecast',38,463,924)
table(['Risk','How it reaches shareholders','What I would monitor'],[
 ['<b>CPU demand / mix</b>','A one-quarter ramp delay cuts 2027 CPU sales to $29.19B; the shortfall is not recovered.','H1 CPU sales of $14.11B. A 5% miss would require 36.8% H2/H1 growth.'],
 ['<b>Factory / packaging</b>','Committed manufacturing costs limit flexibility; a missed program leaves capital underused.','2028 group EBIT of $24.59B; Foundry reaches $2.50B profit in 2030.'],
 ['<b>Duration / discount rate</b>','92.9% of operating value comes after 2030, magnifying the effect of a higher required return.','Revalue at both 10.625% and 11.555%; test slower long-run CPU growth.']
],501,[194,365,365],row_h=47,size=12,alignments=[0,0,0])
foot('Sources: '+link('Intel Q3 2026 10-Q',URL['q3'])+'; author estimates. Separate scenarios, not additive. The share-loss case keeps margins and $124.5B near-term capex; 2028-30 shares are 39% / 36% / 33%, industry growth 30% / 20% / 10%, and ASP growth 8% / 4% / 2%. Values precede extra borrowing costs; share-case quarterly funding is untested. Terminal-return stress starts in 2041. Share assumptions: defense note 15; funded stresses: pages 7 and 9.')
c.showPage()

# 9. Show how operating profit survives investment and reaches parent cash.
page(9,'Turning Profit into Cash','$38.94B of operating profit leaves $19.45B after investment and other costs','')
section('Where the 2030 operating profit goes ($B)',38,123,585)
section('The cash recovery comes later',647,123,315)
bridge=DEFENSE_CASH['core']['cash_bridge']['2030']
norm=bridge['normalized_parent_operating_cash_B'];tax=bridge['ordinary_operating_tax_B'];invest=bridge['net_operating_investment_B'];leases=bridge['lease_and_minority_cash_B'];credits=bridge['net_finite_credits_B']
cash_bars=[('Group<br/>EBIT',0,bridge['EBIT_B'],INK),('Operating<br/>tax',bridge['EBIT_B']-tax,bridge['EBIT_B'],RED),('Net<br/>investment',norm+leases,bridge['EBIT_B']-tax,RED),('Leases /<br/>minorities',norm,norm+leases,RED),('Recurring<br/>cash',0,norm,ACCENT),('Finite net<br/>credits',norm,norm+credits,BLUE2),('Cash with<br/>credits',0,norm+credits,INK)]
cy=grid(75,196,538,209,45,[0,15,30,45])
for i,(label,lo,hi,col) in enumerate(cash_bars):
    x=85+i*76
    rect(x,cy(hi),42,cy(lo)-cy(hi),col)
    value=hi-lo;text(x+21,cy(hi)-19,('-' if i in (1,2,3) else '+' if i==5 else '')+f'{value:.2f}',11.4,'SansB',col,align='center')
    para(label,x-12,418,68,10.7,13.5,align=1)
    if i in (0,1,2):line(x+42,cy(lo if i else hi),x+76,cy(lo if i else hi),GRAY,.7,[3,3])
table(['Parent cash ($B)','2027','2028','2030'],[
 ['Recurring','(12.24)','(2.42)','19.45'],['Finite net credits','2.12','6.17','3.61'],['With credits','(10.12)','3.75','23.06']
],163,[126,63,63,63],x=647,row_h=33,size=10.2,highlights=(0,))
para('<b>Net investment includes the increase in working capital.</b> $30.00B capex - $21.81B depreciation + $3.16B added working capital = $11.35B in 2030. Total 2027-30 physical capex is $124.5B.',48,470,565,12.8,17)
bullet('<b>92.9% of operating value is after 2030.</b> In 2031-40, the model assumes $0.80 of incremental sales per dollar of net investment, with packaging modeled separately.',657,322,295,12.8)
bullet('<b>Supplier funding is included.</b> The working-capital allowance covers the disclosed substrate program, including about $3.3B due by end-2027. Exact payment timing and accounting remain undisclosed.',657,435,295,12.8)
section('Financing the combined CPU delay and factory stress',38,554,924)
bullet('<b>$2.65B peak draw; $126M interest at 8%.</b> The model draws in Q2-Q3 2028 and repays in Q4. Debt preserves the $20B buffer; it adds no net asset value.',48,594,445,12.5)
bullet('<b>$15B committed capacity is disclosed.</b> $5B matures in August 2029 and $10B in August 2031. Future access is assumed; pricing, fees and covenant terms remain unverified.',515,594,437,12.5)
foot('Sources: '+link('Intel Q3 facilities, cash and claims',URL['q3'])+'; analyst operating and funding model. Recurring means parent operating cash after tax, net investment, leases and minorities, excluding finite credits and financing. R&D remains expensed. Combined stress retains $124.5B near-term capex; its 2030 recurring cash is $15.33B. Funding assumes full-quarter interest on new draws, no immediate tax benefit or incremental fees. $20B is an assumed quarter-end buffer, not a covenant; daily liquidity is not established.')
c.showPage()

# 10. State the current recommendation and the evidence that can overturn it.
page(10,'Recommendation: Long Intel','Buy at the $56.28 reference price for the server-led earnings recovery','')
section('The return I am underwriting',38,123,449)
section('Why I favor the recovery',511,123,451)
table(['Measure','Investment case'],[
 ['Reference price / date','$56.28 / Nov. 6, 2026'],
 ['December 2030 target','$82.47'],
 ['Potential price appreciation','46.5%'],
 ['Annualized price return','9.6%'],
],161,[247,202],row_h=31,size=12,highlights=(1,3))
para('<b>Server growth can exceed share losses in 2027.</b> After that, the forecast needs share losses to slow and richer Xeon mix to persist. Factory recovery must turn those sales into cash.',521,163,431,13.1,18)
para('<b>Conviction is modest.</b> The same operations return 6.7% at the higher discount rate. Current valuation leaves little room for execution errors.',521,266,431,13.1,18)
section('Earnings and cash milestones that can change the call',38,369,924)
table(['Checkpoint','What I need to see','Response if the thesis weakens'],[
 ['Q4 2026 and H1 2027 CPU delivery','$6.81B Q4 CPU sales and $14.11B in H1 2027; track units and mix separately.','Reset the revenue path after a miss. Do not assume later quarters recover lost sales.'],
 ['2028 profit and longer-term CPU share','$90.01B company revenue and $24.59B group EBIT; share losses slow beyond 2027.','Cut CPU sales if share heads toward 33% by 2030 without stronger price and mix. Reassess the long.'],
 ['Capital spending and cash conversion','$124.5B capex in 2027-30; $19.45B recurring parent cash in 2030.','Revalue after higher spending or weaker cash. Exit if the durable cash recovery no longer supports the investment.'],
],406,[236,344,344],row_h=64,size=11.7,alignments=[0,0,0],highlights=(0,))
para('<b>Meeting these milestones supports the $82.47 case.</b> A higher target requires additional durable cash: for example, contracted foundry profit after paying for capacity. Technical progress alone does not establish that value.',48,641,904,12.2,16)
foot('Sources: author estimates and '+link('Intel Q3 operating disclosures',URL['q3'])+'. These checkpoints are model forecasts, not company guidance or announced reporting dates. Returns exclude dividends and are conditional on the forecast. Recommendation reviewed November 8. The defense notes explain the investment judgment and valuation limits.')

c.save()

if '--screen-only' in __import__('sys').argv:
    reader=PdfReader(screen)
    assert len(reader.pages)==10
    extracted='\n\n'.join(p.extract_text() for p in reader.pages)
    for required in ['82.47','56.14','73.56','48.56','92.9%','56.28','55 days','31.74','90.01']:
        assert required in extracted,required
    (TMP/'valuation_resolution_review/main_text.txt').write_text(extracted)
    (TMP/'valuation_resolution_review/layout_boxes.json').write_text(json.dumps(logs,indent=2)+'\n')
    receipt={'built_utc':datetime.now(timezone.utc).isoformat(),'path':str(screen),'pages':len(reader.pages),'links':sum(len(p.get('/Annots',[])) for p in reader.pages),'sha256':hashlib.sha256(screen.read_bytes()).hexdigest(),'source_model_sha256':hashlib.sha256((THESIS/'root/active_case.json').read_bytes()).hexdigest(),'visual_qa':'pending','scope':'Current-price LONG with modest conviction; former entry rule withdrawn, operating forecast and valuation unchanged'}
    (TMP/'valuation_resolution_review/build_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt,indent=2))
    raise SystemExit(0)

INK, MUTED, RULE, ACCENT, PALE, WHITE, RED = [HexColor(h) for h in ['#16283E', '#586575', '#CFD7E0', '#146F67', '#EFF3F7', '#FFFFFF', '#A9483C']]

styles = {
    'title': ParagraphStyle('title', fontName='SansB', fontSize=19, leading=23, textColor=INK, spaceAfter=10),
    'sub': ParagraphStyle('sub', fontName='Sans', fontSize=10, leading=14, textColor=MUTED, spaceAfter=12),
    'body': ParagraphStyle('body', fontName='Sans', fontSize=10.5, leading=14.5, textColor=INK, spaceAfter=8),
    'q': ParagraphStyle('q', fontName='SansB', fontSize=11, leading=15, textColor=INK, spaceBefore=8, spaceAfter=5),
    'small': ParagraphStyle('small', fontName='Sans', fontSize=9, leading=12, textColor=MUTED, spaceAfter=7),
}


def p(value: str, style: str = 'body') -> Paragraph:
    value = value.replace('D&A', 'D&amp;A').replace('Q&A', 'Q&amp;A').replace('S&P', 'S&amp;P').replace('R&D', 'R&amp;D')
    value = value.replace('Both', 'Both').replace('Business', 'Business').replace(',$', ', $')
    return Paragraph(value, styles[style])


def qa(question: str, answer: str) -> list:
    return [p(question, 'q'), p(answer)]


def doc_table(headers: list, rows: list, widths: list) -> Table:
    content = [[p(str(x), 'small') for x in row] for row in [headers] + rows]
    t = Table(content, colWidths=widths, hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), PALE), ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 7), ('RIGHTPADDING', (0, 0), (-1, -1), 7), ('TOPPADDING', (0, 0), (-1, -1), 6), ('BOTTOMPADDING', (0, 0), (-1, -1), 4), ('LINEBELOW', (0, 0), (-1, -1), .4, RULE)]))
    return t


def build_letter(destination: Path, pages: list, label: str) -> None:
    story = []
    for i, content in enumerate(pages):
        if i:
            story.append(PageBreak())
        story.extend(content)

    def frame(cv, doc):
        cv.setStrokeColor(ACCENT)
        cv.line(48, 752, 564, 752)
        cv.setFillColor(MUTED)
        cv.setFont('Sans', 8)
        cv.drawString(48, 764, f'THOMAS OU | INTEL | {label}')
        cv.line(48, 39, 564, 39)
        cv.drawString(48, 25, 'Research preparation - excluded from the competition screen')
        cv.drawRightString(564, 25, f'{doc.page} / {len(pages)}')

    doc = SimpleDocTemplate(str(destination), pagesize=(612, 792), leftMargin=48, rightMargin=48, topMargin=59, bottomMargin=51, title=f'Intel | {label}', author='Thomas Ou')
    doc.build(story, onFirstPage=frame, onLaterPages=frame)
    assert len(PdfReader(destination).pages) == len(pages), destination


notes_pages = [
    [p('The recommendation and the 30-second answer', 'title'), p('LONG at $56.28 | Modest conviction | December 2030 target $82.47', 'sub'),
     p('I recommend a modest-conviction long at the $56.28 reference price. Intel can grow while losing CPU share, and my 2028 sales forecast is 7.5% above consensus. My preferred operating case gives $82.47 in December 2030: 46.5% potential price appreciation, or 9.6% annually. The return depends on earnings and cash delivery; the present valuation cushion is limited.'),
     *qa('Why recommend a long with only modest conviction?', 'I favor the server demand, mix and factory recovery in the operating forecast and accept its modeled 9.6% annual appreciation. The higher-rate case gives 6.7%, and the selected funded factory stress gives 3.4%. This is a discretionary investment judgment, not demonstrated alpha. The former 15% core and 12% stressed-return gates were withdrawn on November 8; the model and discount rates were not changed.'),
     *qa('What are the three claims?', 'Intel can grow through share loss. New Xeon adoption can sustain richer mix beyond the immediate shortage. Factory recovery can turn sales into cash without a new high-volume external wafer win. That last statement still includes existing external business and $7B of gross packaging sales by 2030.'),
     *qa('What is the actual disagreement with expectations?', 'The November 6 revenue snapshot gives a 4.6% / 7.5% forecast advantage in 2027 / 2028. A November 8 refresh leaves it about 4.8% / 7.5%. The 2027 adjusted-EPS proxy is $2.50 versus published $1.80, with accounting differences. Analysts already forecast free cash flow turning positive in 2028. I have not established a matched parent-cash beat or a CPU-share consensus. See note 6.'),
     *qa('Judge: Are you claiming Intel is materially undervalued?', 'No. December 2026 model value is $56.14, close to the November 6 quote, and the dates differ. I am underwriting future operating growth at a roughly full initial valuation. The $82.47 future target is not a present value. An already-forecast quarter validates delivery; it does not automatically create additional upside. This limits the strength of the recommendation.'),
     p(link('S&P forecast series', URL['sp_forecast']) + ' | ' + link('Public bear case already discussing the risks', URL['ifast']), 'small')],
    [p('Market growth, share and customer value', 'title'), p('Keep CPU units, CPU dollars, full servers and GPUs separate', 'sub'),
     *qa('How does Intel grow while losing eight share points?', 'TrendForce estimates Intel shipment share at 50% in 2026 and 42% in 2027, with industry shipment growth above 40%. At an illustrative 40%, Intel shipments rise 1.40 x 42/50 -1 =17.6%. Rounded source estimates are not exact bounds. This is a forecast consistency test, not an observed shipment series.'),
     *qa('How much ASP growth does our revenue need?', 'The long uses an estimated 2026 CPU base of $22.144B and 2027 CPU sales of $31.739B. With 17.6% unit growth, required annual ASP growth is 21.88%. The earlier lower case uses its own $21.858B base and needs 18.29%. Mixing the long revenue with the lower base would overstate its required ASP. ASP includes mix. The quarterly model needs 4.1% weighted ASP growth above estimated Q4; the annual bridge implies Q4 ASP already 17.1% above the 2026 average. That exit premium is conditional, not observed.'),
     *qa('Why not just multiply Intel share by the $220B TAM?', 'AMD projects a roughly $220B server-CPU market in 2030. Intel discusses over $200B in about 2031. Both are vendor forecasts; the treatment of captive/custom Arm chip value is not fully specified. A $150B scenario requires 40.0% revenue share for our $60.07B forecast; a $120B pool requires 50.1%. Neither proves delivery, and shipment share is not revenue share.'),
     *qa('What independently supports CPU demand?', 'AMD\'s November 3 Q3 prepared remarks now forecast server revenue doubling in 2027, raised from more than 70% growth. This supports demand and stronger competing capture. The 97% Q3 Data Center growth includes GPUs and is not a CPU estimate. TrendForce supplies a separate shipment forecast; distinct sources can still share assumptions.'),
     *qa('Do better processors automatically mean more Intel revenue?', 'No. More work per core and IPU offload can reduce required CPU content. Google multigeneration collaboration and current cloud deployments support adoption, while AWS testimonials show value in specific workloads. They do not reveal Intel net prices or supplier margins.'),
     p(link('TrendForce and its chart', URL['trendforce']) + ' | ' + link('AMD Q3 prepared remarks, pp.3-5', URL['amd_cpu']) + ' | ' + link('Google collaboration', URL['google_lta']) + ' | ' + link('AWS X8i', URL['aws']), 'small')],
    [p('Profit retention and funded cash', 'title'), p('The accounting bridge is necessary; it does not make the forecasts facts', 'sub'),
     *qa('What actually turns $60.07B of CPU sales into cash?', 'In 2030, CPU product profit is about $26.52B. Other DCAI adds $2.90B, client profit $10.30B, Foundry $2.50B and net packaging $1.18B, less $4.45B of Other/corporate cost. Group EBIT is $38.94B. Deduct $5.84B tax,$11.35B net investment and $2.30B lease/minority cash; add $3.61B net credits to reach $23.06B parent cash before financing.'),
     *qa('Does the CPU margin already include all factory economics?', 'No. Product profit includes internal manufacturing charges. Add Foundry profit and eliminate internal revenue to evaluate the group. The near-term 50% revenue-to-EBIT response is an analyst group convention, informed by management incremental gross-profit commentary, not a measured CPU elasticity. Do not add a second factory absorption penalty for the same revenue miss.'),
     *qa('How much depends on factories and packaging?', 'Foundry improves from a $4B loss in 2027 to $2.5B profit in 2030. Together with added packaging, that supplies 31.5% of group EBIT improvement. The $7B packaging program assumes two $3B families and $1B smaller work; neither public orders nor an interview establish those fee amounts. Embedded $2B sales/$0.5B profit is removed from the incremental addition.'),
     *qa('What does the same capex budget imply?', 'Both operating cases spend $124.5B of physical capex in 2027-30. The stronger case needs more saleable output from that budget, so manufacturing yield and utilization are material assumptions. The model does not turn missed revenue into an immediate capex refund. After 2030, host growth investment uses $0.80 of incremental sales per $1 of net investment.'),
     *qa('What about credits, grants, SBC and minority claims?', '2027-30 cash after financing totals $27.20B and includes $17.92B of finite net capital credits. Mechanically excluding those credits leaves $9.28B; it is not a fresh tax-policy scenario. Mobileye grant receivables sit inside working capital once. Economic SBC stays in costs; minority cash is an explicit allowance, not reported NCI earnings treated as distributions.'),
     *qa('Does the quarterly cash test leave enough room?', 'Base quarter-end cash bottoms at $31.19B in Q2 2028. Front-loading spending and delaying receipts lowers the minimum to $20.36B in Q3 2028, only $0.36B above the chosen $20B buffer. Adding the one-quarter CPU delay takes the low to $18.54B. An illustrative 8% revolver draws up to $1.50B, preserves $20B quarter-end cash and repays in Q4 2028 at $64M interest cost. Access is assumed; incremental fees are not modeled.'),
     p(link('Intel Q3 financial and claim disclosures', URL['q3']) + ' | ' + link('MediaTek packaging engineering discussion, pp.7-8', URL['mediatek']) + ' | ' + link('Mobileye grant timing', URL['mobileye']), 'small')],
    [p('Valuation and the strongest objections', 'title'), p('Target dates, operating cases and risk methods must stay visible', 'sub'),
     *qa('Why choose a 10.625% operating rate?', 'It equals 4.94% Treasury +1.5 asset beta x 3.79% trailing-cash implied ERP. This pre-existing method avoids imposing the sustainable-payout model\'s assumed future payout uplift. It is a method preference, not proof Intel has lower risk. The alternative 11.555% calibration is equally visible: the same operations produce $48.56 planning value and $73.56 target.'),
     *qa('Is the $82.47 target a large margin of safety?', 'No. The target is for December 2030. December 2026 planning value is $56.14, slightly below the November 6 close of $56.28, and the dates differ by 55 days. The higher-rate planning value is $48.56. Future retained cash and shorter discounting help explain why the future target is much higher.'),
     *qa('Which forecast changes hurt most?', 'Keeping other long inputs, the lower 2028-30 delivery path gives $49.91 planning/$73.20 target. Normalizing post 2030 CPU growth to 4.04% gives $50.69/$74.31. A YTD CPU-margin anchor still gives $53.61/$78.69. Growth and delivery matter more than the difference between the two margin anchors.'),
     *qa('How much is really long-run value?', '92.9% of December 2026 operating value comes after 2030, and 49.8% comes after 2040. CPU revenue grows 23.7% annually in 2027-30 and 6.04% in 2030-40. At 3% terminal growth, the rule implies 23.1% return on modeled net investment. R&D remains expensed; this is not a fully capitalized economic return on capital. Future growth and expense adequacy remain assumptions.'),
     *qa('Does packaging have to work perfectly?', 'No. Removing one assumed $3B program while retaining near-term capex gives a $79.66 target if cash costs adjust proportionally, or $74.80 if they remain committed. Corresponding planning values are $54.25 and $50.97. That demonstrates limited cushion, not immunity to execution risk.'),
     *qa('Why not short Intel instead?', 'The lower case gives a $53.43 future target at 11.555%, about 1.2% annual price decline from $56.28. That small gross decline does not establish an attractive short after costs. A short also bears borrow cost and uncapped price risk. The adverse $38.13 case is a downside scenario, not its probability-weighted expectation.'),
     p(link('NYU implied ERP data', URL['erp_monthly']), 'small')],
    [p('Milestones and hostile questions', 'title'), p('Use the answer structure: observation, interpretation, forecast consequence', 'sub'),
     *qa('What happens if the next earnings report misses?', 'Reconstruct Q4 CPU sales from DCAI less Other and compare with the $6.81B thesis estimate. H1:2027 CPU sales are about $14.11B. A miss resets the annual starting point; do not assume H2 recovers it automatically. If product profit rises but group profit does not, revisit manufacturing costs and transfer allocations.'),
     *qa('What are the later cash tests?', 'The 2028 thesis needs $90.01B company sales,$24.59B group EBIT and $3.75B parent unlevered cash before financing. In 2030 it needs $60.07B CPU sales and $2.50B Foundry profit. These are analyst monitoring thresholds, not company guidance or announced earnings dates. More capital or slower delivery should reduce the target through the same model.'),
     *qa('What original work can I honestly claim?', 'Original reanalysis of five paired public Rust build records, not an experiment run by us. All ten primary logs passed 45 tests. At normalized on-demand EC2+EBS rates, AMD cloud shapes were 11.2% cheaper on average; an alternative shutdown window gives 7.8%. Intel used four physical cores with SMT and AMD eight. This is a purchasable-shape comparison, not an equal-core architecture test, actual invoice or production-wide TCO result.'),
     *qa('Did an original interview validate the thesis?', 'No completed interview is claimed. Public customer reports and reproducible reanalysis are the evidence available. Do not call an unanswered email or a quoted analyst question a completed interview.'),
     *qa('What remains before submission?', 'Include a current resume with the ten-page PDF. Thomas Ou, Class of 2028 is already included. The official page directs email submission and asks for a long or short recommendation. It does not require an interview or three supplements. The explicit LONG still has to be persuasive on its merits. The deadline is November 9, 2026; no exact hour or timezone is published. Nothing has been submitted.'),
     p(link('Frozen public benchmark archive', URL['runson_raw']) + ' | ' + link('M37 rules', URL['rules']), 'small')],
]
notes_pages.append([
    p('Earnings growth is not the same as cheap cash flow','title'),
    p('Fresh expectations review | November 8, 2026','sub'),
    doc_table(['Published S&P aggregate ($B)','2027','2028'],[
        ['Revenue, November 8 snapshot','69.13','83.77'],
        ['Free cash flow, vendor definition','(4.16)','4.07'],
        ['My company revenue forecast','72.42','90.01'],
        ['My revenue difference','+4.8%','+7.5%'],
    ],[308,104,104]),Spacer(1,7),
    p('Source: Simply Wall St. The screen retains its dated November 6 revenue comparison. This refresh barely changes the gap. Vendor free cash flow is not reconciled to my economic parent-cash definition; it establishes that a recovery is already expected, not that my cash forecast beats consensus.','small'),
    *qa('How far above earnings expectations is the model?',
        'My 2027 adjusted-EPS proxy is $2.50 versus the public S&P estimate of $1.80, updated November 5. The proxy uses 11% normalized tax, 5.51B planning shares and identified adjustment addbacks. It is not an exact reconstruction of analyst accounting. Economic stock compensation remains charged in valuation. The 2028 proxy is $4.15; a matched public adjusted consensus was not established.'),
    doc_table(['Same $82.47 target; different denominators','2030 measure','Multiple'],[
        ['Adjusted EPS proxy, 11-18% tax','$5.92-$6.44','12.8-13.9x P/E'],
        ['Owner cash, excluding finite capital credits','$17.99B','25.3x equity / cash'],
        ['Owner cash, including finite capital credits','$21.61B','21.0x equity / cash'],
    ],[278,119,119]),Spacer(1,7),
    p("The earnings extension holds 5.51B shares and existing interest / minority conventions. Cash rows are after financing and economic stock compensation; they differ from the screen's $19.45B before financing. These are contemporaneous 2030 ratios, not observed or forward peer multiples. No new EPS forecast changes the cash valuation.",'small'),
    *qa('Why does the low P/E fail to prove undervaluation?',
        "In 2030, physical capex exceeds depreciation by $8.19B and working capital absorbs $3.16B. Lease cash and minority claims also matter. An adjusted earnings multiple can hide those uses of cash. AMD's current 2027 multiple has a different horizon, growth path and manufacturing model; applying it to Intel's 2030 EPS would not be an independent valuation."),
    *qa('Does the forward cash cross-check support the target?',
        'The $418.46B operating value at December 2030 is 20.2 times $20.73B recurring 2031 parent operating cash, before financing and excluding finite credits. This makes the DCF assumption explicit. It does not show that public peers trade at that cash multiple.'),
    p(link('S&P revenue and cash series',URL['sp_forecast'])+' | '+link('S&P adjusted EPS',URL['consensus'])+' | '+link('Intel accounting disclosures',URL['q3'])+'; analyst model and presentation bridge.','small'),
])

notes_pages.append([
    p('Cash Needed for a 12% Return', 'title'),
    p('An illustrative cash requirement, not a condition on the current LONG', 'sub'),
    p('A 12% annual return from $56.28 requires a $90.08 exit, above the $82.47 main forecast. No such increase has been adopted. The former 15% / 12% entry policy is withdrawn. This table isolates extra parent cash from 2031 growing 3% forever, after tax, investment, leases and minorities. All other cash, finite credits, financing and net assets stay fixed. It is one equivalent cash requirement, not a unique market-implied forecast.'),
    doc_table(['Requirement ($B unless stated)','10.625% rate','11.555% rate'],[
        ['Additional normalized 2031 cash','+3.20','+7.79'],
        ['Equivalent total normalized 2031 cash','23.92','28.51'],
        ['Increase over the existing $20.73B','15.4%','37.6%'],
    ],[308,104,104]), Spacer(1,8),
    *qa('Could better CPU margins generate that value?',
        'As a separate diagnostic, phase a CPU-margin uplift through 2027-30 and retain it afterward. The required 2030 margin rises from 44.1% to 48.5% at the core rate, or 54.6% at the higher rate. This generous test assumes no additional investment or other cost. Most added value comes after 2030. A temporary price spike does not satisfy it, and these margins are not adopted forecasts.'),
    *qa('How much depends on the factory profit paths?',
        'Combine Foundry breakeven with zero positive incremental packaging profit, retaining all capital, working capital and the packaging startup loss. The targets fall to $71.84 / $63.97 at the two rates, or 6.1% / 3.1% annually. This still requires factories to improve from present losses and retains the CPU growth assumptions. It is not protected downside.'),
    p('Earlier exit-yield check, retained for comparison: use $20.73B of forward 2031 normalized cash, finite credits separately, and the core net-asset bridge once.', 'small'),
    doc_table(['Assumed cash yield','4%','5%','6%','7%'],[
        ['2030 target','$101.29','$82.48','$69.95','$60.99'],
        ['Annual return','15.2%','9.6%','5.4%','2.0%'],
    ],[164,88,88,88,88]), Spacer(1,7),
    p('Cash yields are sensitivity inputs, not observed comparable-company valuations. The 12% hurdle is an investor choice, not an M37 rule. Re-labeling growth investment does not create cash: the model expenses R&D and has not capitalized a research asset. '+link('Growth and reinvestment definitions',URL['growth_method']),'small'),
])

notes_pages.append([
    p('CPU mix and packaging: what the evidence supports', 'title'),
    p('Separate package price, useful work, supplier margin and customer commitment', 'sub'),
    doc_table(['Current Intel catalog','Xeon 8592+','Xeon 6980P'],[
        ['Nominal physical cores','64','128'],
        ['Recommended customer price','$12,992','$13,955'],
        ['Price per nominal core','$203.00','$109.02'],
    ],[264,126,126]), Spacer(1,8),
    *qa('Does higher package ASP require higher prices for the same compute?',
        'No. This selected pair lists 7.4% higher package price but 46.3% lower price per nominal core. Different cores, memory and power make this an illustration, not a performance or TCO result. List prices are not Intel realized prices, and two SKUs do not establish the sales mix. The 21.9% annual ASP forecast still needs delivered mix and retained profit.'),
    *qa('Does the AMD-cheaper build result invalidate the long?',
        'It challenges a broad Intel cost-leadership claim. The thesis already permits shipment-share loss and does not require Intel to win every workload. The five builds cannot estimate industry share or Intel margin. Oracle also plans Intel X14 and AMD E7 while offering NVIDIA Vera CPUs; customer relationships do not establish exclusive demand.'),
    *qa('Are packaging margins grounded in comparable economics?',
        'ASE reported 20.0% operating margin in assembly/test/materials; Amkor reported 11.3%. Materials were about 27% and 50.7% of sales, respectively. Dividing operating profit by sales less materials gives 27.4% and 22.9%, but this is only a denominator diagnostic. Testing, R&D, depreciation and utilization differ. Neither company proves Intel can earn 25% on $7B of fees.'),
    *qa('What did the new margin controls establish?',
        'Keeping output and capital fixed, a 20% package margin from 2030 gives an $81.27 target; 30% gives $83.03, versus the existing $82.47. Both embedded and incremental package profit change once. Even 30% yields only 6.8% annually at the higher discount rate. Better packaging margins alone do not close the gap.'),
    *qa('What commercial evidence would carry more weight?',
        'Accepted package volumes, fee terms, material ownership and quantified customer funding. Amkor discloses $1.9B of advances expected over the next 12 months and an October agreement for $1.3B expected in 2027. These are different reporting periods, not profit or a combined annual forecast. Intel has not disclosed equivalent packaging-program economics in the reviewed sources.'),
    p(link('Intel 8592+',URL['xeon8592'])+' | '+link('Intel 6980P',URL['xeon6980'])+' | '+link('Oracle compute choices',URL['oracle_choices'])+' | '+link('ASE Q3',URL['ase'])+' | '+link('Amkor Q3',URL['amkor']),'small'),
])

notes_pages.append([
    p('Defending the mix forecast', 'title'),
    p('Observed premium mix supports retention; the estimated Q4 level still has to be earned', 'sub'),
    p('The case is that Intel retains a richer package mix while expanding supply. Holding estimated Q4 ASP flat through 2027 preserves a meaningful sales advantage. The weaker 10% annual ASP case represents a lower starting point or mix normalization. Both controls retain the modeled unit path.'),
    doc_table(['Company revenue ($B)','2027','2028'],[
        ['Selected forecast','72.42','90.01'],
        ['Estimated Q4 ASP held flat in 2027','71.17','88.32'],
        ['10% annual ASP counterexample','69.33','85.84'],
        ['Published aggregate consensus','69.27','83.72'],
    ],[308,104,104]), Spacer(1,7),
    p('Each control carries its lower CPU base into unchanged 2028 growth: +25% units and +8% ASP, with no catch-up. Other businesses stay fixed. Flat estimated Q4 ASP leaves sales 2.75% / 5.50% above consensus; the 10% annual ASP case leaves 0.09% / 2.53%. These are conditional controls, not independent forecasts.','small'),
    *qa('Judge: What evidence makes retention plausible?',
        'Q3 server ASP rose 54% and units 10% year over year, with premium mix the main ASP driver. Granite Rapids is now Intel\'s largest server family. Intel also reported signed long-term DCAI agreements, including Google. Those observations support continued adoption as supply grows. They do not reveal contractual volumes, net prices or a floor under the mix.'),
    *qa('Judge: Why does a 10% ASP case undermine so much upside?',
        'The annual comparison hides the starting level. The model implies Q4 ASP 17.1% above the 2026 average. Holding that estimate fixed, 10% annual growth means average 2027 ASP falls 6.0% from Q4; the core needs a 4.1% increase. Flat Q4 ASP produces $30.49B CPU sales versus $31.74B core. A weaker Q4 anchor or later mix decline remains a valid objection.'),
    *qa('Judge: Is 2028 another unsupported acceleration?',
        'The core annualizes forecast Q4 2027 CPU sales to $37.46B, then needs $5.39B more to reach $42.85B. Average units and ASP must exceed that exit by 10.1% and 3.9%. This explains the timing burden; it does not prove the exit or added supply. AMD\'s doubling outlook supports demand and competing capture simultaneously.'),
    *qa('Judge: What would make you abandon the faster path?',
        'Q4 CPU sales below the $6.81B starting estimate, weaker reported mix, or H1 sales below $14.11B would force a rebase. A revenue beat alone cannot verify both price and volume. More product profit must also survive factory costs and investment. I would not restore the forecast with automatic catch-up.'),
    p(link('Intel Q3 filing',URL['q3'])+' | '+link('Signed DCAI agreements: Q1 remarks, p.4',URL['q1remarks'])+' | '+link('Q3 product and supply commentary',URL['q3remarks'])+' | '+link('AMD outlook',URL['amd_cpu']),'small'),
])

notes_pages.append([
    p('Defending the long and cash conversion', 'title'),
    p('A positive central forecast still permits weak returns and losses', 'sub'),
    doc_table(['Scenario','2030 target','Annual return at $56.28'],[
        ['Selected funded factory / terminal / rate stress','$64.74','3.4%'],
        ['Add the existing CPU delay; fund the gap','$59.50','1.3%'],
        ['Also increase 2031-40 investment needs','$56.08','(0.1%)'],
        ['Previously disclosed lower case; higher rate','$53.43','(1.2%)'],
        ['Previously disclosed adverse operating bundle','$38.13','(9.0%)'],
    ],[300,92,124]), Spacer(1,7),
    p('First three cases include illustrative 8% revolver costs where required; access is assumed and fees unmodeled. Capital control changes 2031-40 sales/net-investment from 0.80 to 0.60 on the delayed path, with separate packaging investment unchanged. All retain $124.5B of near-term capex. Returns use November 6, 2026 to December 31, 2030; cases are unweighted.','small'),
    *qa('Judge: Why own Intel when these cases disappoint?',
        'I favor the operating recovery in the central forecast, but acknowledge that setbacks can erase its return. The long is a modest-conviction directional judgment, not a claim that every scenario is profitable. I have not assigned probabilities or demonstrated expected outperformance. If delayed CPU delivery and weak capital efficiency become my preferred forecast, I would reassess or exit the long.'),
    *qa('Judge: Does borrowing solve the combined downside?',
        'It solves the modeled timing gap only. The combined CPU/factory case draws $2.65B, incurs $126M of interest and repays in Q4 2028. Its target remains $59.50. Added capital needs lower it to $56.08. Debt proceeds and the liability offset; legal access, fees and daily liquidity are not established by the quarterly model.'),
    *qa('Judge: What demonstrates that earnings reach shareholders?',
        'The core converts $38.94B EBIT into $19.45B of 2030 parent operating cash after tax, net investment, leases and minorities; finite net credits add $3.61B separately. The combined CPU/factory case has $15.33B before credits. Core cash without credits is negative in 2027 and 2028. Reported product-profit improvement supports the mechanism; these future cash levels and durable capital efficiency remain forecasts.'),
    *qa('Judge: What is the rule after new earnings?',
        'Rebuild CPU revenue, mix and group cash without presumed catch-up. Rerun both risk rates and the same stress definitions using the remaining horizon. Compare the revised returns and downside with the investment alternatives. A falling quote does not offset an unrecognized deterioration in durable cash; reduce or exit when that deterioration breaks the thesis.'),
    p('The current recommendation is LONG at $56.28, with modest conviction. The former $40 entry condition is withdrawn. The operating case was selected after earlier outputs were known, and was previously described as favorable. The new decision is not a blind forecast, a new source of upside or proof of expected alpha.','small'),
])

benchmark_pairs={}
for record in BENCH['records']:
    if record['instance'] in ('m8a.2xlarge','m8i.2xlarge'):
        benchmark_pairs.setdefault(record['date'],{})[record['instance']]=record
notes_pages.append([
    p('Public workload evidence: Intel and AMD', 'title'),
    p('Five paired Rust builds | Original reanalysis of public records', 'sub'),
    doc_table(['Date in 2026','Intel: cents / build','AMD: cents / build'],[
        [date,*[f'{pair[instance]["normalized_on_demand_EC2_EBS_USD"]*100:.3f}' for instance in ('m8i.2xlarge','m8a.2xlarge')]]
        for date,pair in sorted(benchmark_pairs.items())
    ],[196,160,160]),Spacer(1,8),
    doc_table(['Purchased shape','Intel m8i.2xlarge','AMD m8a.2xlarge'],[
        ['vCPU / memory','8 / 32 GiB','8 / 32 GiB'],
        ['Physical cores','4 plus SMT','8'],
        ['Mean normalized cost / success','1.555 cents','1.382 cents'],
        ['Median job duration','114 seconds','87 seconds'],
    ],[196,160,160]),Spacer(1,8),
    *qa('What does the result establish?',
        'AMD costs 11.2% less on average in these builds; changing the shutdown window reduces the advantage to 7.8%, with the same direction. All ten primary logs passed 45 tests. This is consistent with competitive pressure, which the Intel thesis allows through shipment-share loss. It cannot estimate the size of that loss or Intel supplier margins.'),
    *qa('What are the comparison limits?',
        'Same advertised vCPU and memory, different physical cores. Mainly spot executions were repriced at common on-demand EC2 plus EBS rates, using estimated billed runtime. This is a purchasable-shape comparison for one workload, not an equal-core architecture test, an actual invoice or enterprise-wide total cost. No new experiment or completed interview is claimed.'),
    p('Measurements: RunsOn, benchmark data under CC BY 4.0; this attribution does not extend the data license to upstream harness code. '+link('Methodology',URL['runson'])+' | '+link('Frozen records',URL['runson_raw'])+' | '+link('AWS pricing',URL['aws_prices']),'small'),
])

peer_key_rows = []
for ticker in ('INTC', 'AMD'):
    v = PRODUCTS[ticker]['derived_valuation']; t = PRODUCTS[ticker]['derived_TTM']
    peer_key_rows.append([ticker, f"{v['market_cap_usd_million']/1000:.2f}", f"{v['EV_with_book_NCI_usd_million']/1000:.2f}", f"{t['revenue']/1000:.2f}", f"{t['reported_operating_EBITDA_proxy']/1000:.2f}"])
for ticker in ('TSM','GFS','UMC'):
    v = FOUNDRIES[ticker]['derived']
    peer_key_rows.append([ticker, f"{v['equity_value_usdm']/1000:,.2f}", f"{v['enterprise_value_usdm']/1000:,.2f}", f"{v['ttm_revenue_usdm']/1000:.2f}", f"{v['ttm_reported_ebit_plus_da_usdm']/1000:.2f}"])
v=PEER_PACKAGING['companies']['AMKR']['metrics']; t=PEER_PACKAGING['companies']['AMKR']['ttm_usd_bn']
peer_key_rows.append(['AMKR',f"{v['equity_usd_bn']:.2f}",f"{v['simple_ev_ex_leases_usd_bn']:.2f}",f"{t['revenue']:.2f}",f"{t['operating_ebitda']:.2f}"])
peer_key_rows.append(['ASX','Excluded','Excluded','Excluded','Excluded'])
notes_pages.append([
    p('Peer valuation: what is actually comparable','title'),
    p('November 6, 2026 closes | Historical balance-sheet proxy, not a sum-of-the-parts target','sub'),
    doc_table(['USD billions','Equity','EV proxy','TTM revenue','EBIT + D&A'],peer_key_rows,[68,104,104,120,120]),Spacer(1,7),
    p('<b>Calculation.</b> EV = listed price x outside shares / ADR ratio + financial debt + book NCI - identified cash and marketables. Intel / AMD TTM ends September 26; others September 30. FY2025 + 9M2026 - 9M2025, or 9M2026 + Q4 2025. Operating EBIT + cash-flow D&A keeps SBC and reported charges; it is not company adjusted EBITDA. No lease capitalization is added. IFRS lease depreciation prevents full accounting uniformity.','small'),
    p('<b>Key claims ($B).</b> Intel debt / cash / NCI: 50.134 / 54.005 / 16.642; AMD: 7.079 / 15.776 / 0; GFS: 1.136 / 3.212 / 0.057; Amkor: 2.467 / 2.376 / 0.037. GFS cash includes $0.957B noncurrent marketables. UMC deducts cash only; its EV is approximate. Book NCI is not market value. Intel escrow/warrant contingencies and strategic holdings are not valued in this proxy.','small'),
    *qa('How are ADRs and dates handled?',
        'TSM and UMC use five ordinary shares per ADS; all TWD balances and trailing flows use the November 6 CBC rate of 32.768. This is spot translation, not a future FX forecast. Latest disclosed outside shares differ in date from the market close. TSM uses June shares corroborated by September capital; UMC reflects the October capital reduction and treasury shares.'),
    *qa('Why are some cells N/A?',
        'ASE quarter-end issued shares include subsidiary treasury; March treasury of 72.941M is not a verified September count. Its quarterly operating-income summary also differs from full IFRS operating profit. Exclude its headline multiples. ASE/Amkor 2027 estimates are unavailable publicly; UMC estimates were last updated in July. No 2028 estimates were inferred from gated data.'),
    *qa('What does the forward comparison establish?',
        'S&P Global adjusted 2027 EPS is $1.80 for Intel and $17.64 for AMD; TSM is TWD149.53 per ordinary share, converted to $22.82 per ADS; GFS is $2.60. Different adjustment policies, growth and dilution still matter. Intel needs $2.21 EPS at $56.28 to equal AMD\'s current multiple. A $45.82 equal-multiple price is diagnostic only; it is not the DCF target or a required entry price.'),
    p('Primary statements: '+PEER_FILINGS+'. Forecasts: '+PEER_FORECASTS+'. '+link('CBC FX',PEER_FOUNDRY['sources']['fx']['url'])+'. FY2025 sources and every input locator are retained in the research data.','small'),
])

sensitivity_rates=sorted({r['operating_rate'] for r in VALUATION_UPDATE['DCF_sensitivity']})
sensitivity_returns=sorted({r['terminal_modeled_return'] for r in VALUATION_UPDATE['DCF_sensitivity']})
sensitivity_cells={(r['operating_rate'],r['terminal_modeled_return']):r for r in VALUATION_UPDATE['DCF_sensitivity']}
def dcf_grid(field):
    headers=['Operating rate','10.625%','15.0%','20.0%','23.08% core']
    rows=[[f'{rate:.3%}',*[f"${sensitivity_cells[(rate,ret)][field]:.2f}" for ret in sensitivity_returns]] for rate in sensitivity_rates]
    result=doc_table(headers,rows,[120,99,99,99,99])
    result.setStyle(TableStyle([('BACKGROUND',(4,2),(4,2),HexColor('#DCE6F1'))]))
    return result
notes_pages.append([
    p('DCF sensitivity: risk rate and terminal investment','title'),
    p('Columns: return on modeled terminal net investment | Both grids use the same operating forecast','sub'),
    p('<b>December 2026 planning value per share</b>'),
    dcf_grid('planning_value'),Spacer(1,12),
    p('<b>December 2030 target price per share</b>'),
    dcf_grid('target2030'),Spacer(1,10),
    p('The shaded cells reproduce the existing core: $56.14 planning value and $82.47 target at 10.625% operating discount rate and 23.08% terminal modeled return. At 11.555%, unchanged core operations give $48.56 and $73.56. These dates differ from the November 6 quote; future target prices are not present values.'),
    *qa('What changes in the grid?',
        'Only the operating discount rate and terminal return assumption. Hold operations through 2040, 3% terminal growth, 2041 NOPAT, lease/minority cash, finite credits and financing policy fixed. Terminal net investment = 3% x 2041 NOPAT / modeled return. Lower terminal return requires more investment and leaves less parent cash.'),
    *qa('What does this grid not test?',
        'It is not a WACC sensitivity, a fully capitalized economic ROIC analysis or a bear operating case. R&D stays expensed. No CPU miss, Foundry delay or extra financing stress is added here. The separate funded operating stresses remain necessary. No probability weights or new target are assigned.'),
    p('Source: the existing cash-flow model, independently recalculated November 8. Rate calibration: '+link('NYU implied ERP series',URL['erp_monthly'])+'. Operating forecasts and DCF targets are unchanged. The former $40 entry condition is withdrawn.','small'),
])

tam_values=[120,150,180,220]
notes_pages.append([
    p('Market size and duration: the full share test','title'),
    p('Preserved from the former main-screen page 4 | Market size is a scenario, not a revenue forecast','sub'),
    p('<b>The $60B CPU forecast needs 40% revenue share in a $150B market.</b> Required share is forecast Intel CPU revenue divided by the assumed server-CPU market. The lower operating case is shown separately; its revenue is not mixed with the core.'),
    doc_table(['2030 server-CPU market',*[f'${t}B' for t in tam_values]],[
        ['$60.07B core CPU sales',*[f"{ROWS[2030]['CPU_revenue_B']/t:.1%}" for t in tam_values]],
        ['$49.88B lower CPU case',*[f'{49.87783483684855/t:.1%}' for t in tam_values]],
    ],[180,84,84,84,84]),Spacer(1,8),
    *qa('What do vendor market estimates say?',
        'AMD describes roughly $220B in 2030. Intel describes more than $200B over five years from October 2026, approximately 2031. These are different dates and vendor estimates. Whole-server spending and GPUs are excluded from this CPU comparison.'),
    *qa('Why does a larger market not guarantee Intel revenue?',
        'The core needs 40.0% revenue share at $150B and 50.1% at $120B. Revenue share can exceed shipment share with richer configurations, but Intel must earn that premium. Revenue share = shipment share x Intel ASP / market ASP. Vendor estimates do not clearly specify the treatment of customers\' in-house Arm CPU value.'),
    p('<b>The model carries CPU growth beyond 2030.</b> CPU sales rise from $60.07B in 2030 to $108.03B in 2040, a 6.0% CAGR. Annual growth fades from 10.16% to 3.00%. The full annual path is retained below.'),
    doc_table(['Year','CPU sales ($B)','Growth','Year','CPU sales ($B)','Growth'],[
        [str(y),f"{ROWS[y]['CPU_revenue_B']:.2f}",f"{ROWS[y]['CPU_revenue_B']/ROWS[y-1]['CPU_revenue_B']-1:.2%}",
         str(y+5),f"{ROWS[y+5]['CPU_revenue_B']:.2f}",f"{ROWS[y+5]['CPU_revenue_B']/ROWS[y+4]['CPU_revenue_B']-1:.2%}"] for y in range(2031,2036)
    ],[55,105,98,55,105,98]),Spacer(1,6),
    p('92.9% of December 2026 operating value comes after 2030. Sustained profitability and adequate growth investment therefore matter more than the immediate ramp alone. Long-run growth and required shares remain analyst assumptions.','small'),
    p('Sources: '+link('AMD Q3 prepared remarks, p.3',URL['amd_cpu'])+' | '+link('Intel Q3 prepared remarks',URL['q3remarks'])+'; analyst forecast and share calculations.','small'),
])

implied_shares = [.42]
for market_growth, unit_growth in zip([.30,.20,.10],[.25,.18,.12]):
    implied_shares.append(implied_shares[-1]*(1+unit_growth)/(1+market_growth))
notes_pages.append([
    p('How much share can Intel lose?', 'title'),
    p('The 2027 demand argument does not settle the 2028-30 share question', 'sub'),
    p('<b>The $60.07B CPU forecast needs about 40% shipment share in 2030 if average selling prices rise 5% annually after 2027.</b> This assumes industry units grow 30%, 20% and 10% in 2028-30. Those later growth rates are my diagnostic assumptions, not a published industry forecast.'),
    doc_table(['Shipment-share test','2027','2028','2029','2030'],[
        ['Industry unit growth','Starting point','30%','20%','10%'],
        ['Share implied by the core unit path',*[f'{s:.1%}' for s in implied_shares]],
        ['Continued-share-loss scenario','42%','39%','36%','33%'],
        ['ASP growth in both paths','Same base','8%','4%','2%'],
    ],[180,84,84,84,84]),Spacer(1,8),
    p('The core unit path implies 40.4% share in 2030 under this market path. Its 8% / 4% / 2% ASP increases compound to about 4.6% annually; the main-screen table uses a constant 5% for a separate sensitivity. Revenue = 2027 CPU sales x cumulative industry-unit growth x (2030 share / 42%) x cumulative ASP growth. Shipment share and revenue share are different.' ,'small'),
    *qa('What happens if share keeps falling?',
        f"At 33% share and the same ASP path, 2030 CPU sales fall to ${SHARE_STRESS['CPU_annual_2027to2030']['2030']:.2f}B and group EBIT to ${SHARE_STRESS['2030_EBIT_B']:.2f}B. The target falls to ${SHARE_VALUES['2030']['price_USD']:.2f}, or {price_return(SHARE_VALUES['2030']['price_USD']):.1%} annually. At the higher rate it is ${SHARE_STRESS['values']['0.11555']['2030']['price_USD']:.2f}. CPU margins, other profit and $124.5B near-term capex stay fixed. The lower CPU revenue base persists after 2030, with the original growth rates and recalculated investment. Annual cash stays positive; quarterly funding has not been tested for this case."),
    *qa('What supports slower share losses?',
        'AWS x8i and Google C4 show commercial deployment of newer Xeon products. They support adoption, but do not establish future fleet share. AMD now expects its 2027 server revenue to double, evidence of a strong competitor as well as demand. I would lower the CPU forecast if share keeps falling without enough price and mix improvement.'),
    p('<b>Original 2027 sensitivity, retained from the screen</b>'),
    doc_table(['Industry unit growth','20%','30%','40%','50%'],[
        ['Implied Intel unit growth',*[f'{u:.1%}' for _,u,_ in required]],
        ['ASP needed for $31.74B CPU sales',*[f'{a:.1%}' for _,_,a in required]],
    ],[180,84,84,84,84]),Spacer(1,6),
    p('At only 10% ASP growth on the original 2027 unit path, company sales are $69.33B, essentially the November 6 consensus. Carrying that lower base into 2028 gives $85.84B, only 2.5% above that consensus. These are separate checks, not additive forecast cuts.','small'),
    p('Sources: '+link('TrendForce shipment estimates',URL['trendforce'])+' | '+link('AMD server outlook',URL['amd_cpu'])+' | '+link('AWS x8i',URL['aws'])+' | '+link('Google C4',URL['google'])+'; analyst calculations.','small'),
])

capital_cases = {r['name']: r for r in CAPITAL_REVIEW['sensitivities']}
notes_pages.append([
    p('Can existing factories make the stock cheaper?', 'title'),
    p('Better use of capacity helps, but it does not justify a large target increase', 'sub'),
    p('From 2031, the model assigns $1.25 of net operating investment to each $1 of added sales in the main business, a 0.8 sales-to-investment ratio. Net investment means capex less depreciation plus the increase in working capital. Raising the ratio to 1.0 means $1 of net investment per added sales dollar. Packaging keeps its separate investment policy. Revenue, profit margins and 2027-30 spending stay fixed.'),
    doc_table(['Capital-productivity assumption','Dec. 2026 value','Dec. 2030 target'],[
        ['Existing 0.8 ratio','$56.14','$82.47'],
        *[[label,f"${capital_cases[key]['dec2026_price_USD']:.2f}",f"${capital_cases[key]['dec2030_price_USD']:.2f}"] for label,key in [
            ['1.0 in 2031-34 only','finite_reserve_100_through2034'],
            ['1.0 in 2031-40 only','better_productivity_100_through2040'],
            ['1.0 permanently from 2031','permanent_100_separate_hypothesis'],
        ]],
    ],[286,115,115]),Spacer(1,8),
    *qa('Why not assume the new factories make later growth nearly free?',
        'Intel reported $34.54B of construction in progress at year-end 2025, so substantial investment had not yet entered service. A factory shell is not perpetual production capacity: equipment must enter service, meet demand and eventually be replaced. The model already funds $124.5B in 2027-30. A temporary improvement in utilization is more defensible than treating all later growth as free.'),
    *qa('Do historical results support a higher investment ratio?',
        'A reconstructed 2018-20 Intel comparison gives about $0.73 of added sales per dollar of net fixed investment and selected working-capital uses. That is not a clean marginal forecast: timing, acquisitions and the product mix differ. TSMC had 2025 sales equal to 1.03 times net property and equipment, but that average stock ratio is not the same as incremental sales divided by net investment. Neither comparison establishes a permanent 1.0 ratio for Intel. I retain 0.8 and show 1.0 as upside.'),
    *qa('If current model value is about $56, why is the 2030 target $82?',
        'Cash accumulates and future profits move closer. The model rises from $56.14 at December 2026 to $82.47 at December 2030, or 10.09% annually. Buying at the $56.28 November 6 quote gives 9.64% because the price and holding period differ. That rise is largely the return for bearing the modeled risk, not proof of mispricing. Debt repayment reduces both cash and debt; it must not be counted again as extra upside.'),
    p('The capital tests change net investment, not R&D expense. The implied incremental return on terminal net investment rises to 28.6% in the permanent 1.0 case, versus 23.1% in the existing case. That is a stronger operating assumption, not a fully capitalized economic ROIC measure. None of these tests changes the published target.','small'),
    p('Sources: '+link('Intel 2025 capital assets',CAPITAL_SOURCES['manufacturer_2025']['Intel']['source'])+' | '+link('Intel 2020 historical statements',CAPITAL_SOURCES['intel_2020_historical']['source'])+' | '+link('TSMC 2025 annual filing',CAPITAL_SOURCES['manufacturer_2025']['TSMC']['source'])+'; independent capital and equity-return calculations, November 8.','small'),
])

build_letter(OUT / 'm37_intel_defense_notes.pdf', notes_pages, 'DEFENSE NOTES')

if '--pitch-and-notes' in __import__('sys').argv:
    files=[]
    for name,pages in [('m37_intel_initial_screen.pdf',10),('m37_intel_defense_notes.pdf',len(notes_pages))]:
        path=OUT/name;reader=PdfReader(path);assert len(reader.pages)==pages
        files.append({'path':str(path),'pages':pages,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'links':sum(len(p.get('/Annots',[])) for p in reader.pages)})
    (TMP/'valuation_resolution_review/two_pdf_build.json').write_text(json.dumps({'built_utc':datetime.now(timezone.utc).isoformat(),'files':files,'visual_qa':'pending'},indent=2)+'\n')
    (TMP/'valuation_resolution_review/layout_boxes.json').write_text(json.dumps(logs,indent=2)+'\n')
    print(json.dumps(files,indent=2));raise SystemExit(0)

comparison_pages = [
    [p('A clear recommendation, with a valuation limit', 'title'), p('Comparison with public winning pitches | November 8, 2026', 'sub'),
     p('The screen recommends LONG at the $56.28 reference price, with modest conviction and an $82.47 December 2030 target. The $40 entry condition is withdrawn. The main forecast gives 46.5% potential appreciation, or 9.6% annually; the higher-rate case gives $73.56 and 6.7%. This clarifies the directional judgment. It does not create new valuation upside or evidence of expected outperformance.'),
     doc_table(['Area', 'Useful pattern in examples', 'Current Intel pitch'], [
         ['Business mechanism', 'Connect drivers to revenue and cash.', 'Market units x Intel unit share x ASP; then consolidated profit and investment.'],
         ['Disagreement', 'Compare with dated expectations.', '2028 sales $90.01B versus S&P $83.72B, a 7.5% difference.'],
         ['Recommendation', 'State a direction and what changes it.', 'LONG at $56.28; $82.47 target; modest conviction and limited valuation cushion.'],
         ['Peer valuation', 'Match dates, accounting and businesses.', 'Intel 31.3x versus AMD 25.5x 2027 adjusted earnings; no blanket cheapness claim.'],
         ['Cash', 'Make growth investment visible.', '$124.5B near-term capex; tax, credits, minority cash and SBC counted once.'],
         ['Failure tests', 'Tie risks to observable checkpoints.', 'Q4/H1 CPU delivery, 2028 group profit and later cash conversion.'],
     ], [90, 185, 241]), Spacer(1, 10),
     p('These examples come from different competitions, mandates and horizons. They cannot estimate a winning probability. A clear LONG answers the directional prompt more directly, but whether the return compensates for Intel execution risk remains the central investment judgment.', 'small'),
     p(link('Official M37 rules', URL['rules']) + ' | ' + link('UNC award archive', URL['unc']) + ' | ' + link('CFA past champions', URL['cfa']), 'small')],
    [p('What the examples teach', 'title'), p('Use their analytical structure; keep the conclusion grounded in Intel', 'sub'),
     *qa('WMS | UNC 2024 first place', 'The deck connects material conversion, mix and market access to an above-consensus forecast. Intel has an explicit sales disagreement, but the underlying industry estimates are public and the execution path remains uncertain. ' + link('Official deck', URL['wms'])),
     *qa('JBI | Columbia 2023 first place', 'Its renovation-versus-construction distinction explains potential business misclassification. Intel has a useful distinction between shipment share and absolute CPU revenue. This is an interpretation of public data, not proof that investors have missed it. ' + link('Official deck', URL['jbi'])),
     *qa('Cargojet | Waterloo 2024 global winner', 'Fleet utilization and capital spending explain cash generation. Intel needs saleable factory output and sustained cash after funding capacity. The cash bridge makes that dependence visible. ' + link('Official presentation', URL['cargo'])),
     *qa('What remains weaker?', 'The model gives $56.14 at December 2026, close to the $56.28 November 6 reference quote. It does not establish a large current valuation discount. Intel also trades above AMD on 2027 adjusted P/E. A 9.6% central annual return falls to 6.7% at a higher discount rate and can disappear under combined setbacks. The policy revision does not eliminate these economic limits.'),
     *qa('What belongs outside the main screen?', 'Detailed accounting, the source ledger, historical policy and the full sensitivity set belong in the workbook and defense notes. The ten-page screen should explain the three business claims, valuation and reasons to change the recommendation.')],
    [p('What changed, and what did not', 'title'), p('The recommendation changed through judgment; the financial forecast did not', 'sub'),
     *qa('The $40 rule was discretionary', 'It required 15% annually in the higher-rate core and 12% in one adverse case. Neither the user nor M37 required those hurdles. They were chosen after seeing model outputs. On November 8, the recommendation changed to a modest-conviction LONG that accepts the existing modeled return. This is a policy revision, not new evidence of mispricing.'),
     *qa('The operating case is still demanding', 'It assumes $31.74B of 2027 CPU sales, $7B gross packaging sales and $2.50B Foundry profit in 2030. The forecast was previously called favorable and selected after earlier outputs were known. Public data support the mechanisms, but not certainty about future mix, fees or delivery.'),
     *qa('The new research tests earnings against cash', 'The 2027 adjusted-EPS proxy is $2.50 versus published $1.80, with accounting differences. Yet analysts already expect free cash flow to recover in 2028. The $82.47 target is about 13 times modeled 2030 adjusted earnings but 25 times economic owner cash excluding finite credits. Higher earnings alone do not establish a bargain.'),
     *qa('Commitments and alternatives were checked', 'The existing working-capital allowance includes the substrate program; deducting it again would double count. A refreshed SpaceX screen did not establish a stronger replacement: its better return depends on higher future rental renewal prices. Neither check supplies additional Intel valuation upside.'),
     *qa('What remains before submission?', 'Attach a current resume to the ten-page screen. Thomas Ou, Class of 2028 is included. Defense notes, comparison and workbook are preparation materials; M37 does not request three separate supplements. Nothing has been submitted.'),
     *qa('When should the recommendation change?', 'When CPU delivery, mix, factory economics or investment needs materially alter durable cash and the return at the available price. Price declines alone do not strengthen the case. No winning probability or guaranteed return is claimed.')],
]
build_letter(OUT / 'm37_intel_pitch_comparison.pdf', comparison_pages, 'COMPARATIVE REVIEW')
manifest = {'built_utc': datetime.now(timezone.utc).isoformat(), 'submitted': False, 'recommendation_finalized': True, 'recommendation': 'LONG AT $56.28 REFERENCE PRICE', 'conviction': 'modest; limited initial valuation cushion', 'administratively_ready': False, 'model_sha256': hashlib.sha256((THESIS / 'root/active_case.json').read_bytes()).hexdigest(), 'files': [], 'visual_qa': 'pending'}
for name, expected in [('m37_intel_initial_screen.pdf', 10), ('m37_intel_defense_notes.pdf', len(notes_pages)), ('m37_intel_pitch_comparison.pdf', 3)]:
    file = OUT / name
    reader = PdfReader(file)
    assert len(reader.pages) == expected, (name, len(reader.pages))
    content = '\n\n'.join(p.extract_text() for p in reader.pages)
    (TMP / (name.replace('.pdf', '_completion_extracted.txt'))).write_text(content)
    assert '82.47' in content and '73.56' in content, name
    manifest['files'].append({'path': str(file), 'sha256': hashlib.sha256(file.read_bytes()).hexdigest(), 'pages': expected, 'links': sum(len(p.get('/Annots', [])) for p in reader.pages)})
(TMP / 'completion_build_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
(TMP / 'completion_layout_boxes.json').write_text(json.dumps(logs, indent=2) + '\n')
print(json.dumps(manifest, indent=2))
