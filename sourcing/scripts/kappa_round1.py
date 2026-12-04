#!/usr/bin/env python3
"""Compute Round 1 inter-rater reliability.

Usage:
  .venv/bin/python scripts/kappa_round1.py \
    --a round1/rater_A/coding_sheet_A_round1.csv \
    --b round1/rater_B/coding_sheet_B_round1.csv \
    [--bootstrap 2000] [--seed 42]

Expects the 40 round=1 rows, same thread_id set, same order not required.
Reports:
  - primary_theme kappa with unrelated as a 7th category (pre-registered)
  - gate agreement (related 0/1)
  - related-only primary_theme kappa (sensitivity)
  - per-flag agreement
  - confusion matrix and disagreement list
"""
from __future__ import annotations

import argparse, csv, json, math, random
from collections import Counter, defaultdict
from pathlib import Path

THEMES = ["composition","scope","sync_async","injection","security","performance","unrelated"]
FLAGS = ["performance_related","sync_async_related","lifecycle_related","testing_related","ast_expressible"]

def load(path):
    rows=list(csv.DictReader(open(path,encoding='utf-8')))
    by={r['thread_id']:r for r in rows}
    return rows, by

def norm_primary(r):
    rel=(r.get('related') or '').strip()
    if rel=='0': return 'unrelated'
    t=(r.get('primary_theme') or '').strip()
    if rel=='1' and t in THEMES: return t
    return f'INVALID:{rel}:{t}'

def kappa(labels_a, labels_b, categories):
    n=len(labels_a)
    assert n==len(labels_b) and n>0
    idx={c:i for i,c in enumerate(categories)}
    k=len(categories)
    m=[[0]*k for _ in range(k)]
    for a,b in zip(labels_a,labels_b):
        m[idx[a]][idx[b]]+=1
    po=sum(m[i][i] for i in range(k))/n
    row=[sum(m[i]) for i in range(k)]
    col=[sum(m[i][j] for i in range(k)) for j in range(k)]
    pe=sum(row[i]*col[i] for i in range(k))/(n*n)
    if pe==1.0: return 1.0, po, pe, m
    return (po-pe)/(1-pe), po, pe, m

def bootstrap_ci(a,b,cats,n_boot,seed):
    rnd=random.Random(seed)
    n=len(a); vals=[]
    for _ in range(n_boot):
        ia=[]; ib=[]
        for _ in range(n):
            j=rnd.randrange(n); ia.append(a[j]); ib.append(b[j])
        try: vals.append(kappa(ia,ib,cats)[0])
        except Exception: pass
    vals.sort()
    lo=vals[int(0.025*len(vals))]; hi=vals[int(0.975*len(vals))]
    return lo, hi

def print_matrix(m,cats):
    w=max(len(c) for c in cats)
    header=' '*(w+2)+' '.join(c[:7].rjust(7) for c in cats)
    print(header)
    for i,c in enumerate(cats):
        print(c.rjust(w)+'  '+' '.join(str(m[i][j]).rjust(7) for j in range(len(cats))))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--a', required=True)
    ap.add_argument('--b', required=True)
    ap.add_argument('--bootstrap', type=int, default=2000)
    ap.add_argument('--seed', type=int, default=42)
    args=ap.parse_args()
    ra,ba=load(args.a); rb,bb=load(args.b)
    ids=[r['thread_id'] for r in ra]
    ids_b=[r['thread_id'] for r in rb]
    if set(ids)!=set(ids_b):
        missing_a=set(ids_b)-set(ids); missing_b=set(ids)-set(ids_b)
        raise SystemExit(f'thread_id mismatch: only_in_B={missing_a} only_in_A={missing_b}')
    # align by A order
    rb_aligned=[bb[i] for i in ids]
    ra_aligned=[ba[i] for i in ids]
    n=len(ids)
    print(f'n={n}')

    # validation
    problems=[]
    for who,rows in [('A',ra_aligned),('B',rb_aligned)]:
        for r in rows:
            rel=(r.get('related') or '').strip()
            if rel not in ('0','1'): problems.append((who,r['thread_id'],'related not 0/1'))
            if rel=='0':
                for c in ['primary_theme','secondary_themes']+FLAGS:
                    if (r.get(c) or '').strip(): problems.append((who,r['thread_id'],f'{c} non-empty on unrelated'))
            if rel=='1':
                if (r.get('primary_theme') or '').strip() not in THEMES[:-1]: problems.append((who,r['thread_id'],'bad primary_theme'))
                if (r.get('ast_expressible') or '').strip() not in ('0','1'): problems.append((who,r['thread_id'],'ast_expressible not 0/1'))
    if problems:
        print('\nVALIDATION PROBLEMS')
        for p in problems: print(' ',*p)
        print('\nFix before trusting kappa.')
    else:
        print('validation: ok')

    # pre-registered: 7-category
    pa=[norm_primary(r) for r in ra_aligned]
    pb=[norm_primary(r) for r in rb_aligned]
    invalid=[(ids[i],pa[i],pb[i]) for i in range(n) if pa[i].startswith('INVALID') or pb[i].startswith('INVALID')]
    if invalid:
        print('\nINVALID LABELS (fix before kappa):')
        for tid,a,b in invalid: print(f'  {tid}: A={a} B={b}')
        print('\nKappa not computed.')
        return
    k,po,pe,m=kappa(pa,pb,THEMES)
    lo,hi=bootstrap_ci(pa,pb,THEMES,args.bootstrap,args.seed)
    print(f'\n== primary_theme (7-category, pre-registered) ==')
    print(f'kappa={k:.3f}  po={po:.3f}  pe={pe:.3f}  95% bootstrap CI=[{lo:.3f},{hi:.3f}]')
    print_matrix(m,THEMES)
    disagree=[(ids[i],pa[i],pb[i]) for i in range(n) if pa[i]!=pb[i]]
    print(f'disagreements: {len(disagree)}/{n}')
    for tid,a,b in disagree: print(f'  {tid}: A={a} B={b}')

    # gate
    ga=[(r.get('related') or '').strip() for r in ra_aligned]
    gb=[(r.get('related') or '').strip() for r in rb_aligned]
    gk,gpo,gpe,gm=kappa(ga,gb,['0','1'])
    glo,ghi=bootstrap_ci(ga,gb,['0','1'],args.bootstrap,args.seed)
    print(f'\n== gate (related 0/1) ==')
    print(f'kappa={gk:.3f}  po={gpo:.3f}  pe={gpe:.3f}  95% bootstrap CI=[{glo:.3f},{ghi:.3f}]')
    print_matrix(gm,['0','1'])

    # related-only sensitivity
    both=[i for i in range(n) if ga[i]=='1' and gb[i]=='1']
    if both:
        pa2=[pa[i] for i in both]; pb2=[pb[i] for i in both]
        cats2=[c for c in THEMES if c!='unrelated']
        # guard: drop cats absent in both? no, keep fixed
        k2,po2,pe2,m2=kappa(pa2,pb2,cats2)
        lo2,hi2=bootstrap_ci(pa2,pb2,cats2,args.bootstrap,args.seed)
        print(f'\n== primary_theme, both-related only (sensitivity, n={len(both)}) ==')
        print(f'kappa={k2:.3f}  po={po2:.3f}  pe={pe2:.3f}  95% bootstrap CI=[{lo2:.3f},{hi2:.3f}]')
        print_matrix(m2,cats2)
    else:
        print('\n== primary_theme, both-related only ==\nno jointly-related rows')

    # flags
    print(f'\n== flags ==')
    for f in FLAGS:
        fa=[(r.get(f) or '').strip() or '0' for r in ra_aligned]
        fb=[(r.get(f) or '').strip() or '0' for r in rb_aligned]
        fk,fpo,fpe,_=kappa(fa,fb,['0','1'])
        agree=sum(1 for x,y in zip(fa,fb) if x==y)
        print(f'{f:24s} kappa={fk:6.3f}  agree={agree}/{n} ({agree/n:.1%})')

    # prevalence
    print(f'\n== prevalence (A / B, related rows only) ==')
    for cat in THEMES:
        ca=sum(1 for x in pa if x==cat)
        cb=sum(1 for x in pb if x==cat)
        print(f'{cat:12s} {ca:2d} / {cb:2d}')

if __name__=='__main__':
    main()
