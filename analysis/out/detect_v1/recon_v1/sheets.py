import csv,random
from pathlib import Path
ROOT=Path('.').resolve(); OUT=ROOT/'analysis/out/detect_v1'; REC=OUT/'recon_v1'; SOURCE=ROOT/'study_repos/corpus'
TERMS=['user','auth','permission','admin','role','token','security','scope']
# 7a copy
src=OUT/'task2_missed_auth_sample30.csv'; rows=list(csv.DictReader(src.open()))
fields=list(rows[0].keys())+['real_dependency_yes_no']
for r in rows: r['real_dependency_yes_no']=''
with (REC/'task2_missed_auth_sample30_recon.csv').open('w',newline='') as fh:
 w=csv.DictWriter(fh,fieldnames=fields); w.writeheader(); w.writerows(rows)
# 7b candidates
site=list(csv.DictReader((OUT/'task3_sites_full.csv').open()))
from collections import defaultdict
g=defaultdict(list)
for r in site: g[(r['repo'],r['file'],r['handler'])].append(r)
cand=[]
for key,rs in g.items():
 auth=[r for r in rs if any(t in r['provider'].lower() for t in TERMS)]
 if not auth: continue
 alias=[r for r in auth if r['form']=='alias_annotated' and r['seen_zift']=='no']
 non=[r for r in auth if r['form']!='alias_annotated']
 if alias and not non: cand.append((key,alias))
cand.sort(key=lambda x:(x[0][0],x[0][1],x[0][2]))
random.Random(42).shuffle(cand)
picked=cand[:3]
lines=['# Alias-only authorization cases','',f'Candidates: {len(cand)}; selected: {len(picked)}; seed 42. Mechanical selection, no interpretation.','']
for (repo,file,handler),rs in picked:
 r=rs[0]; lineno=int(r['line'])
 try: src_lines=(SOURCE/repo/file).read_text(encoding='utf-8',errors='replace').splitlines()
 except OSError: src_lines=[]
 snippet=src_lines[lineno-1].strip() if 0<lineno<=len(src_lines) else ''
 lines += [f'## {repo}','',f'- file: `{file}`',f'- line: {lineno}',f'- handler: `{handler}`',f'- alias providers: {", ".join(sorted({x["provider"] for x in rs}))}',f'- snippet: `{snippet}`','']
(REC/'alias_only_auth_cases.md').write_text('\n'.join(lines)+'\n')
print('cases',len(cand),'picked',len(picked))
