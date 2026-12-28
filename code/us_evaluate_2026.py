"""
Evaluation of the US pre-registration v1 (2026 House and Senate): observed alpha, beta, alpha-beta and Brier of Split Ticket against the values fixed in v1 and Addendum 2.

NOT one of the scripts frozen in v1. Written on 2026-12-28, after election day, and tested ONLY on simulated or invented outcomes: no 2026 US result was looked up or read while writing it.
Standard library only. Run from the repository root:
    PYTHONPATH=code python3 code/us_evaluate_2026.py --template        # writes blank results files to data/results/ (never overwrites)
    PYTHONPATH=code python3 code/us_evaluate_2026.py --simulate 1      # dry run on outcomes drawn from the correlated null (outputs labelled SIMULATED)
    PYTHONPATH=code python3 code/us_evaluate_2026.py                   # the evaluation

INPUTS
  data/forecasters/splitticket_{house,senate}_2026-11-03.csv     final capture (Addendum 2); the SHA-256 is enforced
  outputs/reference_2026_house_probabilities.csv                 frozen fundamentals reference; the SHA-256 is enforced
  data/results/results_2026_{house,senate}.csv                   unit, d_side_won, certified, runoff, source, retrieved
      d_side_won = 1 if the candidate on the file's D side (`dem_name`) wins the seat, else 0; independents listed there count as the D side; blank = no result yet
      certified  = 1 if the state has certified the count;  runoff = 1 if the race went to a runoff after 2026-11-03
  data/results/national_house_vote_2026.csv                      optional (H5, oracle reference): dem_votes, rep_votes, source, retrieved (one row)
  data/forecasters/other_forecasters_2026.csv                    optional (H6, H7): forecaster (JHK id), office (house/senate), unit, p_d; plus data/jhk/jhk_output.csv for earlier cycles

RULES THAT v1 LEAVES OPEN, FIXED HERE (Addendum 3)
  - Coding of d_side_won: where the file says "Eventual Nominee" (House LA-02 to LA-06), the side is that party's nominee, whoever runs; a candidate replaced after the capture passes the side to the replacement;
    contests between two candidates of one party take the side the file gives them; a winner who is on neither side of the file counts as 0. After a runoff, the winner of the runoff counts.
  - Position = mid-percentile in the simulated distribution: P(sim < obs) + P(sim = obs) / 2. "Inside the 90% interval" = between the simulated 5% and 95% quantiles, inclusive.
  - The null is simulated once per chamber with the draws of the frozen script (seed 57, same order), so the full-sample intervals must equal Addendum 2; the script stops if they do not.
    Subsets (sensitivities) restrict those same simulated outcomes to the subset; BS_cal is recomputed on the subset.
  - H3 bootstrap: the states are resampled with replacement, each with all its districts; dBS = sum of differences / number of districts drawn; 90% percentile interval; seed 58, B = 5000.
  - "Single-candidate districts" = districts with "Not Contested" on either side of the final capture (this includes same-party contests); defined without the results.
  - delta-hat: p clipped to [0.0005, 0.9995], as in the frozen us_national_shock.py; elsewhere p is not clipped.
  - Generic-ballot error = +6.98 (frozen average) - observed national two-party margin 100 (D - R) / (D + R); positive = the polls overstated the Democrats.
  - Oracle reference (exploratory): the frozen reference moved on the probit scale from the frozen environment to the observed national margin, with the frozen margin coefficient. Frozen probabilities of exactly 0 or 1 stay there.
  - H6: one-way ANOVA ICC over the cycles from 2018 (House) or 2016 (Senate) to 2026; earlier cycles from the JHK database without the variants excluded in the paper. H7: Spearman over forecasters present in 2024 and 2026.
"""
import argparse, collections, csv, hashlib, json, math, os, random, statistics, sys
from us_common import Phi

N = statistics.NormalDist(); B = 5000
FILES = {'House': ('data/forecasters/splitticket_house_2026-11-03.csv', 'cd', '760da5fbc428e2a1cf56979a07d7e005aadf064fd025a15c3ebd8cfa1026cdf2', (0.12, 0.02)),
         'Senate': ('data/forecasters/splitticket_senate_2026-11-03.csv', 'State', '3086411f58382aa2ce1ba5a04dbb26d6b530f08081759ac9b33188390b0002f6', (0.005, 0.0))}
REF = ('outputs/reference_2026_house_probabilities.csv', 'a5268e891f7470743c5af9dc2278174474afe85232521a9cefc1da1cce4f5047')
JHK = ('data/jhk/jhk_output.csv', '0834c4fc53e9ffc2e1d7f651a6c87fa606bb02db325c41ce42ea8db25a15a67e')
RESULTS = 'data/results/results_2026_{}.csv'; NATIONAL = 'data/results/national_house_vote_2026.csv'; OTHERS = 'data/forecasters/other_forecasters_2026.csv'
FIELDS = ['unit', 'd_side_won', 'certified', 'runoff', 'source', 'retrieved']
GB_FROZEN = 6.98; REF_ENV = 6.978155593745156; REF_SLOPE = 1.825709741736138 / 10   # environment and margin coefficient (per point) of the frozen us_reference_2026.py
JHK_EXCLUDED = {'jhk_plus', 'jhk_simple', 'leantoss', 'solid_purple'}
STATS = ('alpha', 'beta', 'dif', 'BS', 'ratio', 'seats')
ADDENDUM2 = {  # [5%; 50%; 95%] deposited in Addendum 2, Section 3
    ('House', 'independent'): dict(alpha=(.0205, .0299, .0414), beta=(.0250, .0361, .0481), dif=(-.0229, -.0060, .0110), BS=(.0260, .0327, .0409), ratio=(.79, .99, 1.24), seats=(233, 239, 246)),
    ('House', 'correlated'): dict(alpha=(.0120, .0282, .0541), beta=(.0146, .0345, .0607), dif=(-.0474, -.0064, .0367), BS=(.0255, .0326, .0418), ratio=(.77, .99, 1.27), seats=(224, 239, 255)),
    ('Senate', 'independent'): dict(alpha=(.0165, .0468, .0999), beta=(.0171, .0723, .1357), dif=(-.0971, -.0192, .0546), BS=(.0336, .0611, .1051), ratio=(.52, .95, 1.64), seats=(16, 19, 21)),
    ('Senate', 'correlated'): dict(alpha=(.0162, .0467, .1024), beta=(.0171, .0728, .1390), dif=(-.0995, -.0219, .0518), BS=(.0336, .0616, .1062), ratio=(.52, .96, 1.66), seats=(16, 19, 21))}
DIGITS = dict(alpha=4, beta=4, dif=4, BS=4, ratio=2, seats=0)


# ---------- input
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def rows_of(f):
    with open(f, encoding='utf-8-sig', newline='') as h: return list(csv.DictReader(h))
def need(ok, msg):
    if not ok: sys.exit('STOP: ' + msg)
def check_hash(f, expected): need(os.path.exists(f), f'{f} not found'); need(sha(f) == expected, f'{f} is not the registered file (SHA-256 {sha(f)[:12]}..., expected {expected[:12]}...)')

def load_forecast(office):
    f, col, h, rho = FILES[office]; check_hash(f, h); R = rows_of(f)
    return dict(office=office, rho=rho, unit=[r[col] for r in R], p=[float(r['win_prob_d']) / 100 for r in R], state=[r[col][:2] if office == 'House' else r[col] for r in R],
                single=['Not Contested' in (r['dem_name'], r['rep_name']) for r in R], dem=[r['dem_name'] for r in R], rep=[r['rep_name'] for r in R])

def load_results(F):
    f = RESULTS.format(F['office'].lower()); need(os.path.exists(f), f'{f} not found (use --template, or --simulate for a dry run)'); R = rows_of(f)
    need(R and set(FIELDS) <= set(R[0]), f'{f} must have the columns {FIELDS}'); ids = [r['unit'].strip() for r in R]
    need(len(ids) == len(set(ids)), f'{f} has repeated units'); need(set(ids) == set(F['unit']), f"{f}: units differ from the forecast file: {sorted(set(ids) ^ set(F['unit']))[:10]}")
    D = {u: {k: (r[k] or '').strip() for k in FIELDS} for u, r in zip(ids, R)}
    for u, r in D.items():
        need(r['d_side_won'] in ('0', '1', ''), f'{f}, {u}: d_side_won must be 0, 1 or blank'); need(r['certified'] in ('0', '1') and r['runoff'] in ('0', '1'), f'{f}, {u}: certified and runoff must be 0 or 1')
        need(r['d_side_won'] or r['certified'] == '0', f'{f}, {u}: certified but without a result'); need(not r['d_side_won'] or (r['source'] and r['retrieved']), f'{f}, {u}: source and retrieved are required with a result')
    return dict(y=[None if D[u]['d_side_won'] == '' else int(D[u]['d_side_won']) for u in F['unit']], cert=[D[u]['certified'] == '1' for u in F['unit']], runoff=[D[u]['runoff'] == '1' for u in F['unit']], file=f)

def write_templates(H, S):
    os.makedirs('data/results', exist_ok=True)
    for F in (H, S):
        f = RESULTS.format(F['office'].lower())
        if os.path.exists(f): print('kept (already exists):', f); continue
        with open(f, 'w', newline='', encoding='utf-8') as h:
            w = csv.writer(h); w.writerow(FIELDS + ['dem_name', 'rep_name']); [w.writerow([u, '', 0, 0, '', '', d, r]) for u, d, r in zip(F['unit'], F['dem'], F['rep'])]
        print('written:', f)
    if not os.path.exists(NATIONAL):
        with open(NATIONAL, 'w', newline='') as h: csv.writer(h).writerow(['dem_votes', 'rep_votes', 'source', 'retrieved'])
        print('written:', NATIONAL)


# ---------- statistics
def bs_cal(ps): return sum(p * (1 - p) for p in ps) / len(ps)
def met(ps, ys, bsc):
    n1 = sum(ys); n0 = len(ys) - n1
    if not n1 or not n0: return None
    a = b = 0.0
    for p, y in zip(ps, ys):
        if y: a += (1 - p) ** 2
        else: b += p * p
    bs = (a + b) / len(ps); return dict(alpha=a / n1, beta=b / n0, dif=a / n1 - b / n0, BS=bs, ratio=bs / bsc if bsc else float('nan'), seats=n1)
def cal(ps): sp = sum(ps); return sum(p * (1 - p) ** 2 for p in ps) / sp, sum((1 - p) * p * p for p in ps) / (len(ps) - sp)
def pct(v, q): v = sorted(v); return v[min(len(v) - 1, int(q * len(v)))]   # the quantile rule of the frozen script
def position(v, x, eps=1e-12): return (sum(1 for s in v if s < x - eps) + 0.5 * sum(1 for s in v if abs(s - x) <= eps)) / len(v)

def simulate(F, rho, rng):
    """B outcome vectors under the calibration null, with the draws of us_expected_splitticket_2026.py in the same order."""
    rn, rs = rho; z = [N.inv_cdf(p) if 0 < p < 1 else (-9.0 if p == 0 else 9.0) for p in F['p']]; sts = sorted(set(F['state'])); ix = [sts.index(s) for s in F['state']]; a, b, c = math.sqrt(rn), math.sqrt(rs), math.sqrt(1 - rn - rs); g = rng.gauss; out = []
    for _ in range(B):
        zn = a * g(0, 1); zs = [b * g(0, 1) for _ in sts]; out.append(bytes([1 if zi + zn + zs[k] + c * g(0, 1) > 0 else 0 for zi, k in zip(z, ix)]))
    return out
def null_table(ps, sims, idx):
    q = [ps[i] for i in idx]; bsc = bs_cal(q); full = len(idx) == len(ps); T = collections.defaultdict(list)
    for s in sims:
        m = met(q, s if full else [s[i] for i in idx], bsc)
        if m: [T[k].append(m[k]) for k in STATS]
    return T
def check_addendum(office, lab, T):
    for k, want in ADDENDUM2[office, lab].items():
        got = [round(pct(T[k], q), DIGITS[k]) for q in (.05, .5, .95)]; need(all(abs(g - w) < 1e-9 for g, w in zip(got, want)), f'{office}, {lab} null, {k}: {got} differs from Addendum 2 {want}')

def evaluate(F, y, sims, idx):
    ps = [F['p'][i] for i in idx]; ys = [y[i] for i in idx]; bsc = bs_cal(ps) if ps else 0; m = met(ps, ys, bsc) if ps else None
    if not m: return None
    ac, bc = cal(ps); r = dict(n=len(idx), obs=m, BBS=(m['alpha'] + m['beta']) / 2, cal=dict(alpha=ac, beta=bc, dif=ac - bc, BS=bsc, seats=sum(ps)), null={})
    for lab, s in sims.items():
        T = null_table(F['p'], s, idx); r['null'][lab] = {k: dict(q05=pct(T[k], .05), q50=pct(T[k], .5), q95=pct(T[k], .95), position=position(T[k], m[k]), inside=pct(T[k], .05) <= m[k] <= pct(T[k], .95)) for k in STATS}
    return r

def h3(F, y, ref, idx):
    """BS(Split Ticket) - BS(reference); 90% interval by bootstrap over states."""
    G = collections.defaultdict(lambda: [0.0, 0]); a = b = 0.0
    for i in idx:
        u = (F['p'][i] - y[i]) ** 2; v = (ref[F['unit'][i]] - y[i]) ** 2; a += u; b += v; G[F['state'][i]][0] += u - v; G[F['state'][i]][1] += 1
    g = [G[s] for s in sorted(G)]; rng = random.Random(58); bt = []
    for _ in range(B): d = rng.choices(g, k=len(g)); bt.append(sum(x[0] for x in d) / sum(x[1] for x in d))
    n = len(idx); return dict(BS_split=a / n, BS_ref=b / n, dBS=(a - b) / n, lo=pct(bt, .05), hi=pct(bt, .95), n=n, states=len(g))
def oracle(ref, margin):
    sh = REF_SLOPE * (margin - REF_ENV); return {u: p if p in (0.0, 1.0) else Phi(N.inv_cdf(p) + sh) for u, p in ref.items()}

def root(f, lo=-3.0, hi=3.0):
    a, b = f(lo), f(hi)
    if a * b > 0: return None
    for _ in range(80):
        m = (lo + hi) / 2; c = f(m)
        if a * c <= 0: hi = m
        else: lo, a = m, c
    return (lo + hi) / 2
def deltas(ps, ys):
    """delta_win and delta_dif of us_national_shock.py (same clipping and model)."""
    p = [min(max(x, .0005), .9995) for x in ps]; z = [N.inv_cdf(x) for x in p]; W = sum(ys); m = met(p, ys, 1.0)
    if not m: return None, None, None
    def model(dl): q = [Phi(v + dl) for v in z]; sq = sum(q); return sum(a * (1 - x) ** 2 for a, x in zip(q, p)) / sq - sum((1 - a) * x * x for a, x in zip(q, p)) / (len(p) - sq)
    return root(lambda dl: sum(Phi(v + dl) for v in z) - W), root(lambda dl: model(dl) - m['dif']), m['dif']

def icc(groups):
    g = [v for v in groups if v]; C = len(g); n = sum(map(len, g)); gm = sum(map(sum, g)) / n; ms = [sum(v) / len(v) for v in g]
    msb = sum(len(v) * (m - gm) ** 2 for v, m in zip(g, ms)) / (C - 1); msw = sum((x - m) ** 2 for v, m in zip(g, ms) for x in v) / (n - C); n0 = (n - sum(len(v) ** 2 for v in g) / n) / (C - 1); su = max((msb - msw) / n0, 0); return su / (su + msw)
def ranks(v): return [sum(1 for w in v if w < x) + (sum(1 for w in v if w == x) + 1) / 2 for x in v]
def spearman(a, b): return statistics.correlation(ranks(a), ranks(b))

def other_forecasters(FY, say):
    """H6 and H7 (exploratory, conditional). FY: office -> (forecast, y)."""
    check_hash(*JHK); hist = collections.defaultdict(lambda: ([], [])); new = collections.defaultdict(dict); out = {}
    for r in rows_of(JHK[0]):
        if r['forecast'] not in JHK_EXCLUDED and r['office'] in ('house', 'senate') and r['probwin'] not in ('', 'NA') and r['probwin_outcome'] not in ('', 'NA'): a = hist[r['office'], int(r['election_id'][:4]), r['forecast']]; a[0].append(1 - float(r['probwin'])); a[1].append(1 - int(float(r['probwin_outcome'])))
    for r in rows_of(OTHERS): p = float(r['p_d']); need(0 <= p <= 1, f'{OTHERS}: p_d outside [0, 1]'); new[r['office'], r['forecaster']][r['unit']] = p
    for office, (F, y) in FY.items():
        o = office.lower(); T = {}; keep = [i for i in range(len(y)) if y[i] is not None]
        for (oo, yr, fc), (ps, ys) in hist.items():
            if oo == o and len(ps) >= 30: T[yr, fc] = (ps, ys)
        T[2026, 'split'] = ([F['p'][i] for i in keep], [y[i] for i in keep])
        for (oo, fc), P in new.items():
            if oo != o: continue
            need(set(P) <= set(F['unit']), f'{OTHERS}: unknown units for {fc}'); i_ = [i for i in keep if F['unit'][i] in P]
            if len(i_) < len(keep): say(f'  {office}: {fc} left out (covers {len(i_)} of {len(keep)} contests)'); continue
            T[2026, fc] = ([P[F['unit'][i]] for i in i_], [y[i] for i in i_])
        now = sorted(fc for yr, fc in T if yr == 2026); say(f"  {office}: {len(now)} forecasters in 2026: {', '.join(now)}")
        if len(now) >= 3:
            D = {k: deltas(*v) for k, v in T.items()}; yrs = sorted({k[0] for k in T}); e = {nm: icc([[D[k][j] for k in T if k[0] == yr and D[k][j] is not None] for yr in yrs]) for nm, j in (('alpha-beta', 2), ('delta_win', 0), ('delta_dif', 1))}
            say(f'  H6 {office}: cycle ICC ({yrs[0]}-2026) ' + ', '.join(f"{k} {v:.2f} ({'>=' if v >= .5 else '<'} 0.5)" for k, v in e.items())); out['H6 ' + office] = e
        else: say(f'  H6 {office}: not evaluated (needs 3 forecasters)')
        both = [fc for fc in now if (2024, fc) in T]
        if len(both) >= 5: bs = lambda k: met(*T[k], 1.0)['BS']; s = spearman([bs((2024, f)) for f in both], [bs((2026, f)) for f in both]); say(f'  H7 {office}: Spearman of the 2024 and 2026 Brier rankings {s:+.2f} (n = {len(both)})'); out['H7 ' + office] = s
        else: say(f'  H7 {office}: not evaluated (needs 5 forecasters in common with 2024; there are {len(both)})')
    return out


# ---------- report
def show(say, name, r):
    if not r: say(f'\n-- {name}: not computable (one of the two outcomes is absent)'); return
    o, c = r['obs'], r['cal']; say(f"\n-- {name} (n = {r['n']}; D-side seats {o['seats']}, expected {c['seats']:.1f}; balanced Brier {r['BBS']:.4f})")
    say(f"   {'':8s}{'observed':>9s}{'calibr.':>9s}   {'correlated null [5%; 50%; 95%]':34s}{'position':>8s}   {'independent null [5%; 50%; 95%]':34s}{'position':>8s}")
    for k, lab in (('alpha', 'alpha'), ('beta', 'beta'), ('dif', 'a-b'), ('BS', 'BS'), ('ratio', 'BS/BScal'), ('seats', 'seats')):
        d = DIGITS[k]; sg = '+' if k == 'dif' else ''; cv = 1.0 if k == 'ratio' else c[k]; q = {l: r['null'][l][k] for l in ('correlated', 'independent')}
        say(f"   {lab:8s}{o[k]:>{sg}9.{d}f}{cv:>{sg}9.{1 if k == 'seats' else d}f}   " + '   '.join(f"{'[' + '; '.join(format(v[j], f'{sg}.{d}f') for j in ('q05', 'q50', 'q95')) + ']' + (' in' if v['inside'] else ' OUT'):34s}{100 * v['position']:7.1f}%" for v in q.values()))
def verdict(say, r, t):
    a = r['obs']['ratio'] < 1; c, i = r['null']['correlated'], r['null']['independent']; b = c['dif']['inside']; d = t['dBS'] < 0; word = lambda x: 'as predicted' if x else 'NOT as predicted'
    say(f"   H1 BS/BS_cal < 1: {r['obs']['ratio']:.3f} (position in the correlated null {100 * c['ratio']['position']:.1f}%) -> {word(a)}")
    say(f"   H2 a-b inside the correlated 90% interval: {r['obs']['dif']:+.4f} in [{c['dif']['q05']:+.4f}; {c['dif']['q95']:+.4f}] -> {word(b)}" + ('' if i['dif']['inside'] == b else ' (outside the independent interval: consistent with a common national shock, rule 2)' if b else ''))
    say(f"   H3 BS(Split Ticket) < BS(reference): {t['BS_split']:.4f} vs {t['BS_ref']:.4f}, difference {t['dBS']:+.4f}, 90% [{t['lo']:+.4f}; {t['hi']:+.4f}] (bootstrap over {t['states']} states) -> {word(d)}")
    return dict(H1=a, H2=b, H3=d)

def main():
    ap = argparse.ArgumentParser(description='Evaluation of the US pre-registration v1 (2026)'); ap.add_argument('--template', action='store_true', help='write blank results files and stop'); ap.add_argument('--simulate', type=int, metavar='SEED', help='dry run on simulated outcomes; reads no results')
    A = ap.parse_args(); H, S = load_forecast('House'), load_forecast('Senate'); need((len(H['p']), len(S['p'])) == (435, 35), 'unexpected number of contests')
    if A.template: return write_templates(H, S)
    check_hash(*REF); ref = {r['cd']: float(r['p_ref']) for r in rows_of(REF[0])}; need(set(ref) == set(H['unit']), 'the reference and the House file have different districts')
    dry = A.simulate is not None; lines = []; J = dict(simulated=dry)
    def say(s=''): print(s); lines.append(s)
    say('US pre-registration v1: evaluation of the 2026 House and Senate' + (f'  *** SIMULATED OUTCOMES (seed {A.simulate}), NOT RESULTS ***' if dry else ''))
    if dry:
        rng = random.Random(100000 + A.simulate); Y = {}
        for F in (H, S):
            zn = rng.gauss(0, 1); zs = {s: rng.gauss(0, 1) for s in sorted(set(F['state']))}; rn, rs = F['rho']
            Y[F['office']] = dict(y=[int(p == 1 or (0 < p < 1 and N.inv_cdf(p) + math.sqrt(rn) * zn + math.sqrt(rs) * zs[s] + math.sqrt(1 - rn - rs) * rng.gauss(0, 1) > 0)) for p, s in zip(F['p'], F['state'])], cert=[True] * len(F['p']), runoff=[False] * len(F['p']))
        margin = 5.0
    else:
        Y = {F['office']: load_results(F) for F in (H, S)}; margin = None
        if os.path.exists(NATIONAL):
            v = rows_of(NATIONAL)
            if v: need(len(v) == 1, f'{NATIONAL} must have one row'); d_, r_ = float(v[0]['dem_votes']), float(v[0]['rep_votes']); margin = 100 * (d_ - r_) / (d_ + r_)
    used = [os.path.relpath(__file__), FILES['House'][0], FILES['Senate'][0], REF[0]] + ([] if dry else [Y['House']['file'], Y['Senate']['file']] + [f for f in (NATIONAL, OTHERS) if os.path.exists(f)])
    J['sha256'] = {f: sha(f) for f in used}; say('SHA-256 of the script and inputs:'); [say(f'  {h}  {f}') for f, h in J['sha256'].items()]
    rng = random.Random(57); SIM = {}
    for F in (H, S):
        SIM[F['office']] = {}
        for lab, rho in (('independent', (0.0, 0.0)), ('correlated', F['rho'])): s = simulate(F, rho, rng); SIM[F['office']][lab] = s; check_addendum(F['office'], lab, null_table(F['p'], s, range(len(F['p']))))
    say('Simulated nulls equal the values deposited in Addendum 2: yes')
    FY = {}
    for F in (H, S):
        o = F['office']; R = Y[o]; y = R['y']; n = len(y); have = [i for i in range(n) if y[i] is not None]; FY[o] = (F, y); J[o] = {}
        unc = [F['unit'][i] for i in range(n) if not R['cert'][i]]; run = [F['unit'][i] for i in range(n) if R['runoff'][i]]; miss = [F['unit'][i] for i in range(n) if y[i] is None]
        say(f"\n{'=' * 20} {o} {'=' * 20}")
        if miss: say(f"*** PRELIMINARY: no result for {len(miss)} contest(s): {', '.join(miss)}. The primary analysis needs all {n}. ***")
        if unc: say(f"Not certified ({len(unc)}): {', '.join(unc)}")
        if run: say(f"Runoff after 2026-11-03 ({len(run)}): {', '.join(run)}")
        sets = [(('PRIMARY: all contests' if not miss else 'PRELIMINARY: contests with a result') + (' (confirmatory: H1-H3)' if o == 'House' else ' (H4, exploratory)'), have), ('Sensitivity: 0.05 < p < 0.95', [i for i in have if .05 < F['p'][i] < .95])]
        if unc: sets.append(('Sensitivity: certified contests only', [i for i in have if R['cert'][i]]))
        if run: sets.append(('Sensitivity: without runoffs', [i for i in have if not R['runoff'][i]]))
        if o == 'House': sets += [('Sensitivity: without Alaska-AL', [i for i in have if F['unit'][i] != 'AK-AL']), ('Sensitivity: without single-candidate districts', [i for i in have if not F['single'][i]])]
        else: sets.append(('Sensitivity: without Louisiana', [i for i in have if F['unit'][i] != 'Louisiana']))
        for nm, idx in sets:
            r = evaluate(F, y, SIM[o], idx); show(say, nm, r); J[o][nm] = r
            if r and o == 'House': t = h3(F, y, ref, idx); r['H3'] = t; r['as_predicted'] = verdict(say, r, t)
        if o == 'House' and margin is not None and have:
            t = h3(F, y, oracle(ref, margin), have); J[o]['oracle'] = t; say(f"\n-- Oracle reference (exploratory; national two-party margin D {margin:+.2f}{', INVENTED for the dry run' if dry else ''}): BS {t['BS_ref']:.4f}; Split Ticket - oracle {t['dBS']:+.4f}, 90% [{t['lo']:+.4f}; {t['hi']:+.4f}]")
    say(f"\n{'=' * 20} H5 (exploratory): national shock {'=' * 20}"); f3 = lambda v: 'undefined' if v is None else f'{v:+.3f}'; J['H5'] = {}
    for o, (F, y) in FY.items():
        i_ = [i for i in range(len(y)) if y[i] is not None]; w, d, _ = deltas([F['p'][i] for i in i_], [y[i] for i in i_]) if i_ else (None,) * 3; J['H5'][o] = dict(delta_win=w, delta_dif=d); say(f'  {o}: delta_win {f3(w)}, delta_dif {f3(d)} (> 0 = the D side did better than forecast)')
    if margin is None: say(f'  Generic-ballot error: not computed ({NATIONAL} is absent or empty)')
    else:
        e = GB_FROZEN - margin; J['H5']['generic_ballot_error'] = e; say(f"  Generic-ballot error: {GB_FROZEN:+.2f} - ({margin:+.2f}) = {e:+.2f} points (> 0 = the polls overstated the Democrats){' [margin INVENTED for the dry run]' if dry else ''}")
        for o in FY:
            w = J['H5'][o]['delta_win']
            if w: say(f"  {o}: delta_win and the generic-ballot error have {'the same sign' if w * e > 0 else 'opposite signs'} (opposite signs = both point to the same side of the error)")
    say(f"\n{'=' * 20} H6, H7 (exploratory, conditional) {'=' * 20}")
    if dry or not os.path.exists(OTHERS): say(f"  Not evaluated ({'dry run' if dry else OTHERS + ' is absent'})")
    else: J['H6_H7'] = other_forecasters(FY, say)
    say('\nReading (v1, Sections 5-6): one cycle with correlated errors; read by position and coverage, no p-values; the hypotheses describe Split Ticket in 2026 only.')
    os.makedirs('outputs_local', exist_ok=True); base = 'outputs_local/evaluation_2026' + (f'_SIMULATED_{A.simulate}' if dry else '')
    with open(base + '.txt', 'w', encoding='utf-8') as h: h.write('\n'.join(lines) + '\n')
    with open(base + '.json', 'w', encoding='utf-8') as h: json.dump(J, h, indent=1)
    print(f'\nWritten: {base}.txt and {base}.json')

if __name__ == '__main__': main()
