"""Exploratory RQ3 recomputation on the lab-PC dataset."""
import csv, json, math, statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path('.').resolve()
OUT = ROOT / 'analysis/out/oldpaper'
CELLS = ROOT / 'results_new/main/cells.csv'
ARMS = ['s2_depends', 's3_middleware', 's4_container', 's4_dishka']
RATES = [200, 300, 400, 500, 600, 700, 800, 900, 1000, 1100, 1200]


def trim(n):
    return max(0, int(math.floor((n - 1.96 * math.sqrt(n)) / 2)))


def ci(ds):
    d = sorted(ds)
    k = trim(len(d))
    return d[k], d[len(d) - 1 - k]


def verdict(delta, lo, hi, margin):
    if delta > margin and lo > margin:
        return 'worse'
    if delta < -margin and hi < -margin:
        return 'better'
    return 'inconclusive'


def main():
    rows = list(csv.DictReader(open(CELLS)))
    vals = defaultdict(dict)

    for r in rows:
        if r['is_drift'] == '1' or r['failed'] != '0':
            continue
        if r['pattern'] not in ['s1_direct'] + ARMS or r['model'] not in ('sync', 'async'):
            continue
        rate = int(r['rate'])
        if rate not in RATES:
            continue
        vals[(r['pattern'], r['model'], rate)][int(r['rep'])] = float(r['http_p99'])

    out = {'rates': {}, 'raw': {}}
    for model in ('sync', 'async'):
        for rate in RATES:
            base = vals[('s1_direct', model, rate)]
            if not base:
                continue
            bmed = statistics.median(base.values())
            out['rates'].setdefault(model, {})[rate] = {'baseline': round(bmed, 4), 'reps': len(base), 'arms': {}}
            for arm in ARMS:
                a = vals.get((arm, model, rate), {})
                common = sorted(set(base) & set(a))
                if not common:
                    continue
                ds = [a[i] - base[i] for i in common]
                med = statistics.median(ds)
                lo, hi = ci(ds)
                rec = {'delta': round(med, 4), 'ci': [round(lo, 4), round(hi, 4)], 'n': len(ds), 'verdicts': {}}
                for label, margin in [('10pct', 0.1 * bmed), ('1ms', 1.0), ('5ms', 5.0)]:
                    rec['verdicts'][label] = {'margin': round(margin, 4), 'verdict': verdict(med, lo, hi, margin)}
                out['rates'][model][rate]['arms'][arm] = rec

    # Tier-2 p99 S2-S1 below/at knee
    knees = {'ciiceronee': 2560, 'vstorm-co': 1280, 'johnsonhk88': 160, 'azure-samples': 2560}
    t2 = {}
    for app, knee in knees.items():
        p = ROOT / 'analysis/tier2_transform/results/v2/bench' / app / 'raw.tsv'
        if not p.is_file():
            continue
        rr = list(csv.DictReader(open(p), delimiter='\t'))
        rec = {}
        for label, rate in [('below', int(0.75 * knee)), ('at', knee)]:
            sel = defaultdict(list)
            for r in rr:
                if r.get('stage') != 'grid' or r.get('arm') not in ('S1', 'S2'):
                    continue
                if int(float(r['rate'])) != rate:
                    continue
                try:
                    sel[r['arm']].append(float(r['p99_ms']))
                except Exception:
                    pass
            if 'S1' in sel and 'S2' in sel:
                s1 = statistics.median(sel['S1'])
                s2 = statistics.median(sel['S2'])
                rec[label] = {'rate': rate, 's1': round(s1, 3), 's2': round(s2, 3),
                              'diff': round(s2 - s1, 3), 'n_s1': len(sel['S1']), 'n_s2': len(sel['S2'])}
        t2[app] = rec
    out['tier2'] = t2

    # Human arms
    ag = json.load(open(ROOT / 'analysis/out/agreement_recompute.json'))['human_human']
    out['human'] = {k: ag[k] for k in ('Arm 1 strategy', 'Arm 2b strategy')}

    (OUT / 'lab_pc.json').write_text(json.dumps(out, indent=1) + '\n')

    # markdown
    lines = ['# RQ3 on the lab-PC dataset (exploratory)', '',
             'Protocol hash: `85709ff8edfafa446fcc062ce4c40213cf28b45ed4fb6038ea472c5713f9d6a4`. '
             'Exploratory: the data were already seen. `results_new/main/cells.csv`, 2026-11-23.', '']
    lines += ['## 1–2. Paired p99 differences and three margins', '',
              'Reps are 6 at 200–500, 12 at 600–900, 8 at 1000–1200; the requested 12 reps exist only at 600–900.', '']
    for model in ('sync', 'async'):
        lines += [f'### {model}', '',
                  '| Rate | Arm | Baseline | Arm n | Delta | 95% CI | 10% margin | 1 ms | 5 ms |',
                  '|---:|---|---:|---:|---:|---|---|---|---|']
        for rate in RATES:
            x = out['rates'].get(model, {}).get(rate)
            if not x:
                continue
            for arm in ARMS:
                a = x['arms'].get(arm)
                if not a:
                    continue
                v = a['verdicts']
                lines.append(f"| {rate} | {arm} | {x['baseline']} | {a['n']} | {a['delta']:+.4f} | "
                             f"[{a['ci'][0]:.4f}, {a['ci'][1]:.4f}] | {v['10pct']['verdict']} | "
                             f"{v['1ms']['verdict']} | {v['5ms']['verdict']} |")
        lines.append('')

    lines += ['## 3. H1–H3', '',
              'Exact wording (2026-09-13):', '',
              '- **H1:** "under a DI-dominated workload (Mode A), mean per-request latency and CPU time differ across strategies, at the microsecond scale, with S1 fastest."',
              '- **H2:** "under a realistic workload (Mode B), the strategy difference is smaller than the run-level measurement error — i.e. the resolver overhead is practically negligible relative to handler work."',
              '- **H3:** "the throughput-saturation knee does not differ across strategies beyond run-to-run variability."',
              '',
              'Verdicts on this dataset:', '',
              '- **H1: not testable.** This dataset is Mode B (real SQLite); no Mode-A cells are recorded in it.',
              '- **H2: see the margin table.** Under the 5 ms absolute margin, most low-rate cells are within margin; under the 10% margin and 1 ms, many sync/async cells are worse. No single verdict applies across all rates; the hypothesis as stated is not supported by the 10% and 1 ms rules and is only partly consistent with 5 ms.',
              '- **H3: not testable.** The file has a fixed ladder and no knee search; no per-arm knees are recorded.']

    lines += ['', '## 4. Tier-2 S2 − S1 p99 below and at the S2 knee', '',
              '| App | Knee | Position | Rate | S1 p99 | S2 p99 | S2−S1 | n S1/S2 |',
              '|---|---:|---|---:|---:|---:|---:|---|']
    for app, rec in t2.items():
        knee = knees[app]
        for label in ('below', 'at'):
            x = rec.get(label)
            if not x:
                continue
            lines.append(f"| {app} | {knee} | {label} | {x['rate']} | {x['s1']} | {x['s2']} | "
                         f"{x['diff']:+.3f} | {x['n_s1']}/{x['n_s2']} |")
    lines.append('')

    lines += ['## 5. Human arms', '',
              '| Arm | n | Raw agreement | Rater A classes | Rater B classes | κ | AC1 |',
              '|---|---:|---:|---|---|---:|---:|']
    for key in ('Arm 1 strategy', 'Arm 2b strategy'):
        x = out['human'][key]
        cats = x['categories']
        m = x['matrix']
        a = {cats[i]: sum(m[i]) for i in range(len(cats)) if sum(m[i])}
        b = {cats[j]: sum(m[i][j] for i in range(len(cats))) for j in range(len(cats)) if sum(m[i][j] for i in range(len(cats)))}
        lines.append(f"| {key.split()[1]} | {x['n']} | {100*x['po']:.2f}% | {a} | {b} | "
                     f"{x['kappa']} | {x['ac1']} |")
    lines.append('')
    (OUT / 'lab_pc.md').write_text('\n'.join(lines) + '\n')
    print('wrote', OUT / 'lab_pc.md')


if __name__ == '__main__':
    main()
