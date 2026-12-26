from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph as P, Table, PageBreak
ss = getSampleStyleSheet(); S = []
def h(t): S.append(P(t, ss['Heading2']))
def p(*ts): S.extend(P(t, ss['BodyText']) for t in ts)
def tb(rows):
    cell = ss['BodyText']; n = len(rows[0]); w = 515
    widths = [w*.4] + [w*.6/(n-1)]*(n-1)
    S.append(Table([[P(str(c), cell) for c in r] for r in rows], colWidths=widths, repeatRows=1,
      style=[('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#ECEBF7')),('VALIGN',(0,0),(-1,-1),'TOP')]))

S.append(P('CFO memo: night delivery (28 Sep to 22 Nov 2026)', ss['Title']))
p('<b>Decision.</b> End the night free-delivery waiver now. Keep night delivery in Bengaluru and Mumbai. Do not keep Gurugram and Hyderabad nights as they are: test fewer night stores for 4 weeks, and close nights there if margin stays negative.')
h('Evidence')
p('<b>1. Nights lose money today.</b> Each night order lost Rs 21.52 (day: +Rs 97.17), about Rs 6.3 lakh in 8 weeks. Nights earn Rs 48.71 per order before store cost, but the Rs 2,300 per store per night is spread over too few orders.',
  '<b>2. The waiver does not pay for itself.</b> Night orders per user rose 14.85% overall, but the lift fell from 31.9% (weeks 1-2) to 3.7% (weeks 7-8, 95% CI -2.3 to 9.6). Contribution per assigned user before store cost fell Rs 7.47 (CI -13.77 to -1.16). Day orders did not move detectably (+0.95%, CI about -0.8 to 2.7). Night users ordered in the day at the same rate after launch as before (0.432 and 0.430 per week).',
  '<b>3. The problem is concentrated.</b> Margin per night order: Bengaluru -1.77, Mumbai -9.41, Gurugram -50.65, Hyderabad -52.14. Projected with a fee charged to all (control behaviour, weeks 7-8): Bengaluru +7.8, Mumbai +2.1, Gurugram -42.0, Hyderabad -43.5.')
h('Risks')
p('The projection assumes everyone would behave like the control group, and withdrawing a waiver may upset users who had it.',
  'Cutting night stores may cost orders or slow delivery. The experiment did not test this.',
  'Profit margins in Bengaluru and Mumbai are thin. Deducting refunds (22% of refunded GMV) worsens night margin to -24.36.',
  'Only 8 weeks of data. Longer-term habit effects are unknown.')
S.append(PageBreak())
h('1. Data quality')
tb([['Issue / step','Rows affected','Fix','Rows after'],['Raw file','-','-','340,249'],
 ['UTC stamps (legacy_pos, Z suffix)','102,224','Add 5h30 before any date or hour filter','340,249'],
 ['City spellings (Bombay, BLR, Gurgaon, case, spaces)','102,359','Map to 4 cities','340,249'],
 ['Same order_id from two systems','3,702','Keep app copy (pairs agree on time, amount, keys)','336,547'],
 ['Test orders (C_TEST_QA, is_test)','900 (917 raw)','Exclude','335,647'],
 ['Cancelled','8,661','Exclude','326,986'],
 ['Refunds as negative rows','10,005','Attach to original order; all match','316,981']])
p('Also checked, no problems found: order city against store and rider city, discount above GMV, non-positive GMV, missing delivery time, refund above GMV.')
h('2. Unit economics')
p('Margin = 22% x (GMV - discount) + delivery fee - rider cost - Rs 7 packaging - night store cost (896 store-nights x Rs 2,300, including empty ones).')
tb([['Hour band (IST), Rs per order','Bengaluru','Gurugram','Hyderabad','Mumbai'],['00-04',-1.77,-50.65,-52.14,-9.41],['04-11',98.09,97.61,96.98,97.63],['11-17',98.99,99.35,97.87,98.24],['17-22',96.97,98.04,97.99,97.74],['22-24',88.85,90.26,91.37,90.41]])
p('Night orders are not margin-positive in any city.')
h('3. The 12 questions (queries: sql/02_questions.sql)')
rows = [l.strip('|').split('|') for l in open('../ANSWERS.md') if l.startswith('|') and l[1].isdigit()]
tb([['Question','Answer']] + [[f'Q{r[0]}. {r[1]}', r[2]] for r in rows[:12]])
h('4. Experiment readout')
p('Randomisation: 21,098 free vs 20,902 control (sample ratio p=0.34), city mix p=0.49, pre-launch orders p=0.83, pre-launch GMV p=0.53. Balanced.',
  'Analysis is per assigned user, including users with no orders (Welch tests, 95% CI; AOV by user-level bootstrap).')
tb([['Since launch','Free','Control','Difference (95% CI)','p'],
 ['Converted to night (%)','21.53','21.18','0.35 pts (-0.43 to 1.14)','0.38'],
 ['Night orders per user','0.747','0.650','0.097 (0.067 to 0.126)','<0.001'],
 ['Night AOV (Rs)','475.54','474.54','0.99 (-3.91 to 6.09)','n.s.'],
 ['Night margin per order before store (Rs)','37.26','61.99','-24.73','-'],
 ['Night contribution per user (Rs)','27.82','40.30','-12.48 (-14.16 to -10.80)','<0.001'],
 ['All contribution per user (Rs)','364.37','371.84','-7.47 (-13.77 to -1.16)','0.02'],
 ['Night repeat rate (%)','88.11','83.26','4.85 pts (3.41 to 6.30)','<0.001']])
p('<b>Novelty.</b> Weekly lift: 36.6, 27.2, 12.0, 14.4, 10.2, 12.5, 7.5, 0.0%. Weeks 1-2 against 7-8 differ (p<0.001).',
  '<b>Could it be wrong?</b> Repeat rate compares only users who ordered, a group the treatment itself can change. Users may talk to each other or share stores, so groups are not fully independent. One late week near zero does not prove the effect stays at zero.')
h('5. Bonus')
p('Daytime habit: day orders per user per week went 0.432 to 0.430 for night users and 0.425 to 0.430 for others. This is descriptive, since night users are self-selected.',
  'Forecast: about 3,570 night orders a week for the next 4 weeks under the current setup (day-of-week average of the last 4 weeks; 2-week backtest error 3.7%). If the waiver ends, about 3,490 a week. Holidays and price reactions are not modelled.')
h('6. AI judgment')
p('<b>Where AI helped.</b> An AI assistant (Claude) profiled the raw files, wrote the SQL, statistics, dashboard and first draft of this report.',
  '<b>How it was checked.</b> Row counts reconcile from raw to clean; duplicate pairs were compared field by field; scripts were rerun from scratch; dashboard night figures were compared with the SQL answers.',
  '<b>Where it was wrong.</b> It first reported night AOV as Rs 475.07, cutting off 475.076 instead of rounding to 475.08. Comparing the dashboard with the answer table exposed it. A semicolon inside a SQL comment also broke its first query run.')
SimpleDocTemplate('Zippto_Night_Owl_Report.pdf', pagesize=A4, leftMargin=40, rightMargin=40, topMargin=36, bottomMargin=36).build(S)
