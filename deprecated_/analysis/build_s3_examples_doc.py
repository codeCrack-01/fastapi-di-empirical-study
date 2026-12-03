"""analysis/build_s3_examples_doc.py — standalone S3 explainer for the reviewer.

Emits peer_review_kit/S3_EXAMPLES.docx. Everything in it is constructed for
teaching: no repository from the 200-row rated draw is named or shown, so the
examples cannot leak an answer the reviewer still has to assign.

The near-miss section is the load-bearing part. The single most common
confusion we measured is reading `Depends(some_local_function)` as hand-rolled
DI when it is in fact FastAPI's own idiom.

Usage:
    .venv/bin/python analysis/build_s3_examples_doc.py
"""
from __future__ import annotations

import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "peer_review_kit" / "S3_EXAMPLES.docx"

NAVY = RGBColor(0x1F, 0x38, 0x64)
GREY = RGBColor(0x55, 0x55, 0x55)
RED = RGBColor(0x9B, 0x1C, 0x1C)
GREEN = RGBColor(0x14, 0x60, 0x2E)

MONO = "Consolas"


def setup(doc: Document) -> None:
    st = doc.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(11)
    st.paragraph_format.space_after = Pt(6)
    for name, size in (("Heading 1", 18), ("Heading 2", 14), ("Heading 3", 12)):
        h = doc.styles[name]
        h.font.name = "Calibri"
        h.font.size = Pt(size)
        h.font.color.rgb = NAVY
        h.font.bold = True


def para(doc, text="", *, italic=False, bold=False, size=None, color=None, space_after=None):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.italic, r.bold = italic, bold
    if size:
        r.font.size = Pt(size)
    if color:
        r.font.color.rgb = color
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    return p


def bullets(doc, items, style="List Bullet"):
    for it in items:
        p = doc.add_paragraph(style=style)
        p.paragraph_format.space_after = Pt(3)
        if isinstance(it, tuple):
            r = p.add_run(it[0])
            r.bold = True
            p.add_run(it[1])
        else:
            p.add_run(it)


def code(doc, lines, color=None):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.25)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(8)
    for i, line in enumerate(lines):
        r = p.add_run(line)
        r.font.name = MONO
        r.font.size = Pt(9)
        if color:
            r.font.color.rgb = color
        if i < len(lines) - 1:
            r.add_break()
    return p


def table(doc, headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.LEFT
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(h)
        r.bold = True
        r.font.size = Pt(10)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(str(v))
            r.font.size = Pt(10)
    if widths:
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Inches(w)
    return t


def example(doc, title, verdict, verdict_color, lines, why):
    doc.add_heading(title, level=3)
    para(doc, verdict, bold=True, color=verdict_color)
    code(doc, lines)
    para(doc, why, italic=True, color=GREY, size=10)


def build() -> Path:
    doc = Document()
    setup(doc)

    h = doc.add_heading("S3 in one page", level=0)
    h.alignment = WD_ALIGN_PARAGRAPH.LEFT
    para(
        doc,
        "How to label manual dependency injection (S3), with worked examples",
        italic=True, color=GREY, size=12,
    )
    para(doc, "Companion to the DI Review Guide · one page of rules", color=GREY, size=10)

    doc.add_heading("The short version", level=1)
    para(
        doc,
        "S3 means the application hand-wires its dependencies instead of letting a "
        "framework resolve them. FastAPI resolves Depends, Security and Annotated "
        "itself — that is S2. When the app writes the wiring itself, that is S3.",
    )
    para(
        doc,
        "Ask one question: who turns an ambient input (the request, app state, a "
        "header, a session) into the object the handler needs? If FastAPI does it, "
        "S2. If the application's own code does it, S3. If a third-party container "
        "library does it, S4.",
    )

    doc.add_heading("Ordering rule", level=1)
    para(
        doc,
        "A repository can carry more than one mechanism, but the cell takes one "
        "label. Apply the first line that matches:",
    )
    bullets(doc, [
        ("S4 ", "if it really uses an external DI container (dependency_injector, "
                "dishka, punq, svcs, lagom, kani, wired, wireup and similar)."),
        ("S3 ", "if the app hand-wires dependencies, even if it also uses Depends."),
        ("S2 ", "if it uses FastAPI's Depends / Security / Annotated and nothing "
                "stronger applies."),
        ("S1 ", "if it has no DI at all."),
    ])
    para(
        doc,
        "So a repo that uses Depends and also reads request.app.state is S3, not S2. "
        "A repo that uses Depends and imports dependency_injector is S4.",
        italic=True,
    )

    doc.add_heading("Worked examples", level=1)

    example(
        doc,
        "Example 1 — FastAPI resolves it",
        "S2 — framework-native DI",
        NAVY,
        [
            "def get_db():",
            "    conn = psycopg.connect(DB_URL)",
            "    yield conn",
            "    conn.close()",
            "",
            "@app.get('/reviews')",
            "async def list_reviews(conn=Depends(get_db)):",
            "    return await service.list_reviews(conn)",
        ],
        "get_db is defined in the repo, but FastAPI still calls it and injects the "
        "result. Writing your own provider function is the documented idiom, not "
        "hand-rolled DI. This is the single most common mistake — see the "
        "near-misses below.",
    )

    example(
        doc,
        "Example 2 — the app resolves it off the request",
        "S3 — manual DI (service locator)",
        RED,
        [
            "# startup",
            "app.state.session_store = SessionStore(engine)",
            "",
            "def get_session(request: Request) -> Session:",
            "    return request.app.state.session_store",
            "",
            "@app.get('/orders')",
            "async def orders(request: Request):",
            "    session = get_session(request)",
            "    return await service.orders(session)",
        ],
        "Nothing here goes through Depends. The app put the object on app.state and "
        "reaches in through the request to fetch it — that is a service locator, and "
        "it is manual DI.",
    )

    example(
        doc,
        "Example 3 — a hand-written dependency class",
        "S2 — framework-native DI (not S3)",
        NAVY,
        [
            "class ApiKeyAuth:",
            "    def __init__(self, required: bool = True):",
            "        self.required = required",
            "",
            "    async def __call__(self, api_key: str = Header(None)):",
            "        if not self.required:",
            "            return {'role': 'public'}",
            "        if api_key != settings.api_key:",
            "            raise HTTPException(401)",
            "        return {'role': 'admin'}",
            "",
            "async def current_user(user=Depends(ApiKeyAuth(required=True))):",
            "    return user",
        ],
        "This one looks hand-rolled because the class is written by hand and does "
        "the deciding itself — but it is still S2. FastAPI constructs the class and "
        "calls it, exactly as it calls a provider function. The class lives behind "
        "Depends, so the framework remains in charge of resolution. Rate it S2.",
    )

    example(
        doc,
        "Example 4 — request-scoped context built in middleware",
        "S3 — manual DI (request-scoped context)",
        RED,
        [
            "@app.middleware('http')",
            "async def build_ctx(request: Request, call_next):",
            "    user = await resolve_user(request)",
            "    request.state.ctx = Ctx(user, db_pool)",
            "    return await call_next(request)",
            "",
            "@app.get('/me')",
            "async def me(request: Request):",
            "    return await service.me(request.state.ctx)",
        ],
        "One object is assembled per request and handed to the handlers. FastAPI's "
        "Depends is bypassed entirely.",
    )

    example(
        doc,
        "Example 5 — a third-party container",
        "S4 — external DI",
        NAVY,
        [
            "from dependency_injector import containers, providers",
            "",
            "class Container(containers.DeclarativeContainer):",
            "    config = providers.Configuration()",
            "    db = providers.Singleton(Database, config.db.dsn)",
            "    users = providers.Factory(UserRepo, db=db)",
            "",
            "container = Container()",
            "container.config.from_env()",
            "",
            "@app.get('/users')",
            "async def users(users = Depends(container.users)):",
            "    return await users.all()",
        ],
        "A container library owns the wiring, not the application. That is S4, and "
        "it outranks everything else on this page.",
    )

    doc.add_heading("Near misses — these are NOT S3", level=1)
    para(
        doc,
        "Each of these looks hand-rolled but is not. All of them are S2 (or S1), and "
        "together they account for most of the mistakes we expect.",
        italic=True, color=GREY,
    )

    table(
        doc,
        ["Looks manual", "Actually", "Why"],
        [
            ["Depends(get_db) where get_db is in the repo",
             "S2",
             "FastAPI calls it. A local provider function is the documented idiom."],
            ["Depends(Security()) where Security is the app's own class",
             "S2 unless the class does its own resolution",
             "If it just wraps fastapi.Security, FastAPI is still resolving. Only a "
             "class that implements __call__ resolution itself counts as S3."],
            ["app.state.pool = create_pool(); app.state.pool.acquire()",
             "S1 / S2",
             "A shared resource handle, not a dependency. Resource lifecycle is not DI."],
            ["request.state.request_id = uuid4()",
             "S1 / S2",
             "Per-request scratch space. Nothing is being injected."],
            ["settings = get_settings() then used everywhere",
             "S1 / S2",
             "Configuration, not an injected collaborator."],
            ["auth_client.get_providers()",
             "S1 / S2",
             "An SDK method whose name happens to contain 'provider'."],
            ["Service object built once at import, imported by handlers",
             "S1",
             "A module-level global, not per-request assembly. No ambient lookup."],
        ],
        widths=[2.3, 1.4, 3.1],
    )

    doc.add_heading("What the analyser can and cannot do", level=1)
    para(
        doc,
        "Worth knowing, because it explains why your judgement is the measurement.",
        italic=True, color=GREY,
    )
    bullets(doc, [
        ("It detects S1 and S2 reliably. ",
         "It counts Depends, Security, Annotated and generator dependencies."),
        ("It detects S4 by import name plus API use. ",
         "An import alone is not trusted, because two library names collide with "
         "unrelated packages; the container's own API must actually be used."),
        ("It only guesses at S3. ",
         "Hand-rolled DI has no fixed shape, so the machine column flags candidates "
         "rather than deciding them. This is exactly the gap your ratings fill."),
    ])
    para(
        doc,
        "Any S-column value the machine sheet shows you is a starting point, not a "
        "verdict. Where it disagrees with what you read in the code, the code wins — "
        "and please say so in the NOTE column.",
        bold=True,
    )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    return OUT


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "analysis"))
    print(f"wrote {build()}")