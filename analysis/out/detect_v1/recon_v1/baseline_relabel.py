import csv
from pathlib import Path
ROOT=Path('.').resolve(); REC=ROOT/'analysis/out/detect_v1/recon_v1'; T1V2=ROOT/'analysis/out/detect_v1/task1_v2'; T1=ROOT/'analysis/out/detect_v1/task1'
NOTE='# STITCHED BASELINE: v0.4 routes + v0.5 fields; not a clean baseline.\n'
def relabel(src,dst):
 rows=list(csv.DictReader(src.open()))
 if not rows: return
 fields=['stitched_baseline_'+f[len('baseline_'):] if f.startswith('baseline_') else f for f in rows[0].keys()]
 out=[]
 for r in rows:
  nr={}
  for k,v in r.items():
   if k.startswith('baseline_'): nr['stitched_baseline_'+k[len('baseline_'):]]=v
   elif k=='extractor' and v=='baseline': nr['extractor']='stitched baseline (v0.4 routes + v0.5 fields)'
   else: nr[k]=v
  out.append(nr)
 with dst.open('w',newline='') as fh:
  fh.write(NOTE); w=csv.DictWriter(fh,fieldnames=fields); w.writeheader(); w.writerows(out)
for src,dst in [(T1V2/'per_app.csv',REC/'per_app_stitched.csv'),(T1V2/'pooled.csv',REC/'pooled_stitched.csv'),(T1V2/'mismatches.csv',REC/'mismatches_stitched.csv'),(T1/'task1_apps.csv',REC/'task1_apps_stitched.csv'),(T1/'task1_mismatches.csv',REC/'task1_mismatches_stitched.csv')]:
 if src.exists(): relabel(src,dst); print(dst.name)
