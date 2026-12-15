# Runnability causes: follow-up

Counts only. Rules fixed before reading logs: `analysis/out/runnability/causes_protocol.md`, sha256 `83f7d76d5359a3366a021a1f9d637152b33c3ef904d987856acdc3b6b399e325`; post hoc build-pattern addendum `c328aa2f233c26e81914e5c09202c0c1844f89a48c2e557a4bffe22a61eec9b0`.

## 1. What "usable" means

The pipeline imports candidate modules, finds `fastapi.FastAPI` instances, and reads `route.dependant` for the route/provider key. It does not call startup handlers or enter the lifespan context (`probe.py` contains no lifespan/startup call). "Usable" means: module imported, FastAPI object found, at least one route read. It does not mean the app would serve traffic.

## 2. Stage tables by source

### S1 (187 structured attempts)

| Stage | Count |
|---|---:|
| clone | 0 |
| dependency resolution | 49 |
| install | 54 |
| import | 1 |
| app object | 46 |
| startup | 0 |
| route listing | 0 |
| usable | 37 |

### S2 (30 earlier log attempts)

| Stage | Count |
|---|---:|
| clone | 0 |
| dependency resolution | 7 |
| install | 13 |
| import | 7 |
| app object | 0 |
| startup | 0 |
| route listing | 1 |
| usable | 2 |

## 3. Last error for install and dependency-resolution failures (n=123)

| Last error | Count | Share |
|---|---:|---:|
| no dependency manifest found | 0 | 0.00% |
| Python version mismatch | 51 | 41.46% |
| package build failure | 42 | 34.15% |
| version conflict between requirements | 1 | 0.81% |
| package not found, yanked or private | 3 | 2.44% |
| VCS or local-path dependency | 5 | 4.07% |
| timeout | 20 | 16.26% |
| other | 1 | 0.81% |

Post hoc pattern clarification (addendum hash in the header): `Failed to build ... build wheel` and package-metadata errors are counted as package build failure. Under the original literal list they fell under VCS/local-path or other.

## 4. App-object failures (n=46)

| Cause | Count | Share |
|---|---:|---:|
| no FastAPI( call in the repo | 0 | 0.00% |
| app created inside a factory function | 31 | 67.39% |
| several FastAPI( objects and none chosen | 6 | 13.04% |
| app in a path the importer could not reach | 0 | 0.00% |
| other | 9 | 19.57% |

## 5. Other cases, last five log lines

10 other cases existed; all are shown (seed 7 draw, up to 20).

**S1 pgomez35__webhook**
```
               ~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<frozen os>", line 679, in __getitem__
KeyError: 'CLOUDINARY_CLOUD_NAME'
[STARTUP] WHATSAPP_ONBOARDING_SIN_AVISO_EXPIRACION=None activo=False
FATAL: error importando main_webhook (revisa utils_whatsapp_flujos.py y dependencias)
```

**S1 bryanmg20__secop2-etl-pipeline**
```
$ /home/zain_khan/Documents/fastapi/unseen/apps/bryanmg20__secop2-etl-pipeline/venv/bin/python /home/zain_khan/Documents/Fall'26/research_fastapi/analysis/out/unseen/probe.py /home/zain_khan/Documents/fastapi/unseen/apps/bryanmg20__secop2-etl-pipeline/probe_2.json
2026-12-07 14:49:11,284 - api.db_conn - ERROR - Failed to establish database connection: invalid literal for int() with base 10: 'None'
```

**S1 willcassell__scorched**
```
$ /home/zain_khan/Documents/fastapi/unseen/apps/willcassell__scorched/venv/bin/python /home/zain_khan/Documents/Fall'26/research_fastapi/analysis/out/unseen/probe.py /home/zain_khan/Documents/fastapi/unseen/apps/willcassell__scorched/probe_2.json
```

**S2 Krishcalin__AWS-Security-Scanner**
```
TIMEOUT 600s
b"Collecting boto3==1.43.51 (from -r /home/zain_khan/Documents/Fall'26/research_fastapi/study_repos/corpus/Krishcalin__AWS-Security-Scanner/requirements-core.txt (line 4))\n  Using cached boto3-1.43.51-py3-none-any.whl.metadata (6.6 kB)\nCollecting botocore==1.43.51 (from -r /home/zain_khan/Documents/Fall'26/research_fastapi/study_repos/corpus/Krishcalin__AWS-Security-Scanner/requirements-core.txt (line 5))\n  Using cached botocore-1.43.51-py3-none-any.whl.metadata (5.6 kB)\nCollecting jmespath<2.0.0,>=0.7.1 (from boto3==1.43.51->-r /home/zain_khan/Documents/Fall'26/research_fastapi/study_repos/corpus/Krishcalin__AWS-Security-Scanner/requirements-core.txt (line 4))\n  Using cached jmespath-1.1.0-py3-none-any.whl.metadata (7.6 kB)\nCollecting s3transfer<0.20.0,>=0.19.0 (from boto3==1.43.51->-r /home/zain_khan/Documents/Fall'26/research_fastapi/study_repos/corpus/Krishcalin__AWS-Security-Scanner/requirements-core.txt (line 4))\n  Using cached s3transfer-0.19.3-py3-none-any.whl.metadata (1.7 kB)\nCollecting python-dateutil<3.0.0,>=2.1 (from botocore==1.43.51->-r /home/zain_khan/Documents/Fall'26/research_fastapi/study_repos/corpus/Krishcalin__AWS-Security-Scanner/requirements-core.txt (line 5))\n  Using cached python_dateutil-2.9.0.post0-py2.py3-none-any.whl.metadata (8.4 kB)\nCollecting urllib3!=2.2.0,<3,>=1.25.4 (from botocore==1.43.51->-r /home/zain_khan/Documents/Fall'26/research_fastapi/study_repos/corpus/Krishcalin__AWS-Security-Scanner/requirements-core.txt (line 5))\n  Using cached urllib3-2.8.0-py3-none-any.whl.metadata (7.4 kB)\nCollecting six>=1.5 (from python-dateutil<3.0.0,>=2.1->botocore==1.43.51->-r /home/zain_khan/Documents/Fall'26/research_fastapi/study_repos/corpus/Krishcalin__AWS-Security-Scanner/requirements-core.txt (line 5))\n  Using cached six-1.17.0-py2.py3-none-any.whl.metadata (1.7 kB)\nUsing cached boto3-1.43.51-py3-none-any.whl (140 kB)\nDownloading botocore-1.43.51-py3-none-any.whl (15.4 MB)\n"
```

**S1 Empire-of-Shadows__Stygian-Relay**
```
$ /home/zain_khan/Documents/fastapi/unseen/apps/Empire-of-Shadows__Stygian-Relay/venv/bin/python /home/zain_khan/Documents/Fall'26/research_fastapi/analysis/out/unseen/probe.py /home/zain_khan/Documents/fastapi/unseen/apps/Empire-of-Shadows__Stygian-Relay/probe_2.json
2026-12-07 14:48:22.904 | DEBUG    | ipc._engine.config:_seam:59 - No ipc.settings.bindings - IPC is not configured for this bot
```

**S1 punith-webknot__talentOS_AI**
```
$ /home/zain_khan/Documents/fastapi/unseen/apps/punith-webknot__talentOS_AI/venv/bin/python /home/zain_khan/Documents/Fall'26/research_fastapi/analysis/out/unseen/probe.py /home/zain_khan/Documents/fastapi/unseen/apps/punith-webknot__talentOS_AI/probe_2.json
```

**S1 michaelmcnicholl__Engineering-Intelligence-Platform-**
```
$ /home/zain_khan/Documents/fastapi/unseen/apps/michaelmcnicholl__Engineering-Intelligence-Platform-/venv/bin/python /home/zain_khan/Documents/Fall'26/research_fastapi/analysis/out/unseen/probe.py /home/zain_khan/Documents/fastapi/unseen/apps/michaelmcnicholl__Engineering-Intelligence-Platform-/probe_2.json
```

**S1 KikuAI-Lab__masker**
```
  class RapidAPIRedactRequest(BaseModel):
/home/zain_khan/Documents/fastapi/unseen/apps/KikuAI-Lab__masker/repo/app/models/schemas.py:38: UserWarning: Field name "json" in "UnifiedRequest" shadows an attribute in parent "BaseModel"
  class UnifiedRequest(BaseModel):
/home/zain_khan/Documents/fastapi/unseen/apps/KikuAI-Lab__masker/repo/app/models/schemas.py:194: UserWarning: Field name "json" in "MaskJsonResponse" shadows an attribute in parent "BaseModel"
  class MaskJsonResponse(BaseModel):
```

**S1 efigueroaa1-cpu__agentdesk**
```
$ /home/zain_khan/Documents/fastapi/unseen/apps/efigueroaa1-cpu__agentdesk/venv/bin/python /home/zain_khan/Documents/Fall'26/research_fastapi/analysis/out/unseen/probe.py /home/zain_khan/Documents/fastapi/unseen/apps/efigueroaa1-cpu__agentdesk/probe_2.json
```

**S1 Devathmaj__VoucherBot**
```
$ /home/zain_khan/Documents/fastapi/unseen/apps/Devathmaj__VoucherBot/venv/bin/python /home/zain_khan/Documents/Fall'26/research_fastapi/analysis/out/unseen/probe.py /home/zain_khan/Documents/fastapi/unseen/apps/Devathmaj__VoucherBot/probe_2.json
```
