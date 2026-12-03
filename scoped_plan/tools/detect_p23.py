#!/usr/bin/env python3
"""Separate detector passes for pattern 2 and pattern 3.

This is additive. It does not touch the frozen classifier, the extractor, or the
per-repository reports. It reads the checked-out corpus directly.

Two passes:

  pass-a  pattern 2, a blocking call inside ``async def`` on a request path
  pass-b  pattern 3, a heavy object built inside a per-request dependency

Each pass writes one match table with evidence. A third subcommand draws the
30-row blinded hand-check sheet from a match table.

Usage:
  python detect_p23.py pass-a --limit 40 --out analysis/out/p2_pilot.csv
  python detect_p23.py pass-a --jobs 6 --out analysis/out/p2_matches.csv
  python detect_p23.py sample --matches analysis/out/p2_matches.csv \
      --pattern P2 --out scoped_plan/handcheck/pattern2_sheet.csv
"""
from __future__ import annotations

import argparse
import ast
import csv
import os
import random
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPOS = ROOT / "study_repos" / "corpus"
OUT_DIR = ROOT / "analysis" / "out"

DETECTOR_VERSION = "p23-0.1"

SKIP_PARTS = {
    ".git", ".hg", ".svn", ".venv", "venv", "env", "site-packages", "node_modules",
    "__pycache__", ".mypy_cache", ".pytest_cache", ".tox", "build", "dist",
    "tests", "test", "migrations", "alembic", ".eggs",
}

ROUTE_ATTRS = {
    "get", "post", "put", "delete", "patch", "head", "options",
    "api_route", "websocket", "websocket_route", "route",
}

DEP_CALLS = {"Depends", "Security"}

OFFLOAD_CALLS = {
    "run_in_threadpool", "run_sync", "to_thread", "run_in_executor",
    "starlette.concurrency.run_in_threadpool", "anyio.to_thread.run_sync",
    "asyncio.to_thread", "loop.run_in_executor",
}

ASYNC_RECEIVER_TYPES = {
    "AsyncClient", "ClientSession", "AsyncSession", "AsyncConnection",
    "AsyncEngine", "AsyncIOMotorClient", "aiohttp.ClientSession",
    "AsyncKernelManager", "AsyncGenerator", "aiosqlite.Connection",
    "AsyncMongoClient", "AsyncRedis", "aioredis.Redis",
}

SYNC_RECEIVER_TYPES = {
    "Client", "Session", "Connection", "Engine", "MongoClient", "Redis",
    "Database", "sqlite3.Connection", "psycopg2.extensions.connection",
}

# final-attribute blocking calls; a match on a bare method name is only used
# when the receiver cannot be resolved as async.
BLOCKING_METHODS = {
    "execute", "executemany", "executescript",
    "acquire", "sendall", "recv", "connect_ex",
}

LOCK_TYPES = {
    "Lock", "RLock", "Semaphore", "BoundedSemaphore", "Condition", "Event",
    "Barrier", "Queue", "LifoQueue", "PriorityQueue",
}

SOCKET_TYPES = {"socket", "SSLSocket", "Connection"}

BLOCKING_MODULE_PREFIXES = {
    "requests", "urllib", "http.client", "httplib", "ftplib", "smtplib",
    "telnetlib", "subprocess", "os.system", "os.popen", "socket",
    "sqlite3", "psycopg2", "pymysql", "MySQLdb", "pymongo", "boto3",
    "botocore", "s3fs", "paramiko", "fabric", "pyodbc", "cx_Oracle",
}

BLOCKING_MODULE_METHODS = {
    "time.sleep", "json.load", "json.dump", "pickle.load", "pickle.dump",
    "joblib.load", "joblib.dump", "torch.load", "torch.save",
    "numpy.load", "yaml.safe_load", "yaml.load",
    "pandas.read_csv", "pandas.read_parquet", "pandas.read_excel",
}

HEAVY_CTORS = {
    "create_engine", "create_async_engine", "sessionmaker", "async_sessionmaker",
    "MongoClient", "AsyncMongoClient", "Redis", "ConnectionPool",
    "Client", "AsyncClient", "Session", "ClientSession",
    "client", "resource", "SentenceTransformer", "AutoModel", "AutoTokenizer",
    "AutoModelForCausalLM", "pipeline", "InferenceSession", "load_model",
    "read_csv", "read_parquet", "read_excel", "read_json", "load", "loads",
    "open", "GenerativeModel", "OpenAI", "Anthropic", "Groq", "Cohere",
    "genai", "BedrockRuntime", "S3", "Boto3",
}

CACHE_DECORATORS = {"lru_cache", "cache", "cached", "cached_property", "singleton"}


# --------------------------------------------------------------------------
# naming helpers
# --------------------------------------------------------------------------

def dotted(node: ast.AST) -> str:
    """Flatten a Name/Attribute/Call/Subscript chain to a dotted string."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = dotted(node.value)
        return f"{base}.{node.attr}" if base else node.attr
    if isinstance(node, ast.Call):
        return dotted(node.func)
    if isinstance(node, ast.Subscript):
        return dotted(node.value)
    if isinstance(node, ast.Constant):
        return str(node.value) if isinstance(node.value, str) else ""
    return ""


def last_part(name: str) -> str:
    return name.rsplit(".", 1)[-1]


def is_route_decorator(dec: ast.AST) -> bool:
    func = dec.func if isinstance(dec, ast.Call) else dec
    name = dotted(func)
    return bool(name) and last_part(name) in ROUTE_ATTRS


def dep_target(call: ast.Call) -> str:
    """First positional argument of a Depends/Security call, if identifiable."""
    if last_part(dotted(call.func)) not in DEP_CALLS:
        return ""
    if not call.args:
        return ""
    arg = call.args[0]
    if isinstance(arg, ast.Lambda):
        return "<lambda>"
    target = dotted(arg)
    return last_part(target) if target else ""


def decorator_names(node: ast.AST) -> list[str]:
    out = []
    for dec in getattr(node, "decorator_list", []):
        func = dec.func if isinstance(dec, ast.Call) else dec
        name = dotted(func)
        if name:
            out.append(name)
    return out


# --------------------------------------------------------------------------
# per-file scan: definitions, dependency edges, receiver types
# --------------------------------------------------------------------------

class FileScan(ast.NodeVisitor):
    def __init__(self, rel: str, src: str) -> None:
        self.rel = rel
        self.src = src
        self.defs: list[dict] = []
        self.dep_uses: list[dict] = []      # where Depends(...) appears
        self.module_assigns: dict[str, str] = {}
        self._class_stack: list[str] = []

    # -- definitions -------------------------------------------------------
    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._record(node, is_async=False)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._record(node, is_async=True)
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self._class_stack.append(node.name)
        self.generic_visit(node)
        self._class_stack.pop()

    def visit_Assign(self, node: ast.Assign) -> None:
        if not self._class_stack and isinstance(node.value, ast.Call):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name):
                    self.module_assigns[tgt.id] = dotted(node.value.func)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        if not self._class_stack and isinstance(node.target, ast.Name):
            if isinstance(node.value, ast.Call):
                self.module_assigns[node.target.id] = dotted(node.value.func)
            elif node.annotation is not None:
                self.module_assigns.setdefault(
                    node.target.id, dotted(node.annotation)
                )
        self.generic_visit(node)

    def _record(self, node: ast.AST, is_async: bool) -> None:
        decs = decorator_names(node)
        self.defs.append(
            {
                "name": node.name,
                "file": self.rel,
                "line": node.lineno,
                "end_line": getattr(node, "end_lineno", node.lineno),
                "is_async": is_async,
                "decorators": decs,
                "route_like": any(is_route_decorator(d) for d in node.decorator_list),
                "node": node,
            }
        )

    # -- dependency uses ---------------------------------------------------
    def visit_Call(self, node: ast.Call) -> None:
        target = dep_target(node)
        if target:
            self.dep_uses.append(
                {"target": target, "file": self.rel, "line": node.lineno,
                 "call": dotted(node.func)}
            )
        self.generic_visit(node)


def parse_repo(repo_dir: Path) -> dict | None:
    """Parse every non-skipped .py file once. Returns index of the repo."""
    files: list[tuple[str, ast.AST, str]] = []
    for path in repo_dir.rglob("*.py"):
        parts = set(path.parts)
        if parts & SKIP_PARTS:
            continue
        try:
            src = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if len(src) > 2_000_000:
            continue
        try:
            tree = ast.parse(src)
        except (SyntaxError, ValueError, RecursionError):
            continue
        rel = str(path.relative_to(repo_dir))
        files.append((rel, tree, src))

    if not files:
        return None

    defs: list[dict] = []
    dep_uses: list[dict] = []
    module_assigns: dict[str, str] = {}
    for rel, tree, src in files:
        scan = FileScan(rel, src)
        scan.visit(tree)
        defs.extend(scan.defs)
        dep_uses.extend(scan.dep_uses)
        for k, v in scan.module_assigns.items():
            module_assigns.setdefault(k, v)

    return {
        "files": {rel: (tree, src) for rel, tree, src in files},
        "defs": defs,
        "dep_uses": dep_uses,
        "module_assigns": module_assigns,
    }


# --------------------------------------------------------------------------
# request-path resolution (name based, one repository at a time)
# --------------------------------------------------------------------------

def request_path_names(index: dict) -> dict[str, str]:
    """Map dependency name -> a route name that reaches it (best effort)."""
    by_name: dict[str, list[dict]] = defaultdict(list)
    for d in index["defs"]:
        by_name[d["name"]].append(d)

    # edges: owner function name -> dependency target name. The owner is the
    # innermost definition in the same file whose line range contains the use.
    defs_by_file: dict[str, list[dict]] = defaultdict(list)
    for d in index["defs"]:
        defs_by_file[d["file"]].append(d)
    for rel in defs_by_file:
        defs_by_file[rel].sort(key=lambda d: d["line"])

    edges: list[tuple[str, str]] = []
    for use in index["dep_uses"]:
        owner = ""
        best_span = None
        for d in defs_by_file.get(use["file"], []):
            if d["line"] <= use["line"] <= d["end_line"]:
                span = d["end_line"] - d["line"]
                if best_span is None or span < best_span:
                    best_span = span
                    owner = d["name"]
        edges.append((owner, use["target"]))

    routes = [d for d in index["defs"] if d["route_like"]]
    route_names = {d["name"] for d in routes}

    reached: dict[str, str] = {}
    for r in routes:
        reached.setdefault(r["name"], r["name"])

    frontier = [r["name"] for r in routes]
    seen = set(frontier)
    for _ in range(12):
        nxt: list[str] = []
        for owner in frontier:
            for src, tgt in edges:
                if src != owner:
                    continue
                if tgt in seen:
                    continue
                seen.add(tgt)
                reached[tgt] = reached.get(owner, owner)
                nxt.append(tgt)
        if not nxt:
            break
        frontier = nxt
    return reached, route_names


# --------------------------------------------------------------------------
# pass A: blocking call inside async def
# --------------------------------------------------------------------------

class CallScanner:
    """Walk one function body, tracking await / offload context."""

    def __init__(self, fn: dict, src: str, receivers: dict[str, str]) -> None:
        self.fn = fn
        self.src = src
        self.receivers = receivers
        self.hits: list[dict] = []
        self.offloads: list[dict] = []

    def scan(self) -> None:
        node = self.fn["get_node"]()
        body = getattr(node, "body", [])
        for child in body:
            self._walk(child, awaited=False, offloaded="")

    def _walk(self, node: ast.AST, awaited: bool, offloaded: str) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            return
        if isinstance(node, ast.Await):
            self._walk(node.value, awaited=True, offloaded=offloaded)
            return
        if isinstance(node, ast.AsyncWith):
            # ``async with pool.acquire() as c`` is an async context manager,
            # so its call is awaited, not blocking.
            for item in node.items:
                self._walk(item.context_expr, awaited=True, offloaded=offloaded)
                if item.optional_vars is not None:
                    self._walk(item.optional_vars, awaited=False, offloaded=offloaded)
            for child in node.body:
                self._walk(child, awaited=False, offloaded=offloaded)
            return
        if isinstance(node, ast.Call):
            name = dotted(node.func)
            lp = last_part(name)
            if lp in {last_part(o) for o in OFFLOAD_CALLS}:
                self.offloads.append({"line": node.lineno, "callee": name})
                for child in ast.iter_child_nodes(node):
                    self._walk(child, awaited=False, offloaded=name or "offload")
                return
            verdict, family, note = classify_blocking(node, name, self.receivers)
            if verdict == "blocking":
                if awaited and family not in {"sync-module", "sync-method", "file"}:
                    verdict, note = "awaited-async", ""
                elif offloaded:
                    verdict, note = "offloaded", offloaded
            if verdict == "blocking":
                self.hits.append(
                    {
                        "line": node.lineno,
                        "callee": name,
                        "family": family,
                        "note": note,
                        "awaited": awaited,
                        "offloaded": "",
                    }
                )
            for child in ast.iter_child_nodes(node):
                self._walk(child, awaited=False, offloaded=offloaded)
            return
        for child in ast.iter_child_nodes(node):
            self._walk(child, awaited=awaited, offloaded=offloaded)


def classify_blocking(call: ast.Call, name: str, receivers: dict[str, str]) -> tuple[str, str, str]:
    """Return (verdict, family, note) for one call site."""
    lp = last_part(name)
    root = name.split(".", 1)[0]
    receiver = dotted(call.func.value) if isinstance(call.func, ast.Attribute) else ""
    recv_type = last_part(resolve_receiver(receiver, call, receivers))

    # 1. explicit module-level blocking calls
    for mod, family in (
        ("time.sleep", "sleep"), ("json.load", "file"), ("json.dump", "file"),
        ("pickle.load", "file"), ("pickle.dump", "file"), ("joblib.load", "file"),
        ("joblib.dump", "file"), ("torch.load", "file"), ("torch.save", "file"),
        ("numpy.load", "file"), ("yaml.safe_load", "file"), ("yaml.load", "file"),
        ("pandas.read_csv", "data"), ("pandas.read_parquet", "data"),
        ("pandas.read_excel", "data"),
        ("urllib.request.urlopen", "http"), ("urllib.request.urlretrieve", "http"),
        ("urllib.urlopen", "http"),
    ):
        if name == mod or name.endswith("." + mod):
            return "blocking", family, "size_unknown" if family in {"file", "data"} else ""

    # 2. sync library prefixes
    if root == "os" and lp in {"system", "popen"}:
        return "blocking", "os", ""
    if root == "socket" and lp in {"create_connection", "socket", "getaddrinfo"}:
        return "blocking", "socket", ""
    if root in {"requests", "urllib", "http", "httplib", "subprocess",
                "sqlite3", "psycopg2", "pymysql", "pymongo", "boto3", "botocore",
                "paramiko", "ftplib", "smtplib", "pyodbc", "MySQLdb"}:
        if root == "urllib":
            return "", "", ""  # urlopen/urlretrieve handled above; Request is data
        if root == "httpx":
            return "", "", ""
        family = "http" if root in {"requests", "urllib", "http", "httplib",
                                    "paramiko", "ftplib", "smtplib"} else "db"
        if root == "subprocess":
            family = "subprocess"
        return "blocking", family, ""
    if root == "httpx" and recv_type and recv_type in SYNC_RECEIVER_TYPES:
        return "blocking", "http", ""

    # 3. file builtins and path methods
    if lp == "open" and root in {"", "io", "codecs", "builtins"}:
        return "blocking", "file", "size_unknown"
    if lp in {"read_text", "write_text", "read_bytes", "write_bytes"}:
        return "blocking", "file", "size_unknown"

    # 4. receiver methods, only when the family is plausible
    if isinstance(call.func, ast.Attribute) and lp in BLOCKING_METHODS:
        if recv_type and recv_type in ASYNC_RECEIVER_TYPES:
            return "", "", ""
        if lp in {"acquire"}:
            if recv_type in LOCK_TYPES or not recv_type:
                return "blocking", "lock", "" if recv_type else "receiver_unknown"
            return "", "", ""
        if lp in {"sendall", "recv", "connect_ex"}:
            if recv_type in SOCKET_TYPES or not recv_type:
                return "blocking", "socket", "" if recv_type else "receiver_unknown"
            return "", "", ""
        if lp in {"execute", "executemany", "executescript"}:
            if recv_type in SYNC_RECEIVER_TYPES:
                return "blocking", "db", ""
            if not recv_type:
                return "blocking", "db", "receiver_unknown"
            # a known non-DB receiver (e.g. a settings object) is not a DB call
            return "", "", ""
    return "", "", ""


def resolve_receiver(receiver: str, call: ast.Call, receivers: dict[str, str]) -> str:
    if not receiver:
        return ""
    if receiver in receivers:
        return last_part(receivers[receiver])
    return ""


def local_receivers(fn_node: ast.AST, module_assigns: dict[str, str]) -> dict[str, str]:
    """Collect name -> type-ish for locals, args, and module level names."""
    out: dict[str, str] = dict(module_assigns)
    for node in ast.walk(fn_node):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node is not fn_node:
            continue
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            ann = dotted(node.annotation)
            if ann:
                out[node.target.id] = ann
        elif isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name):
                    out[tgt.id] = dotted(node.value.func)
        elif isinstance(node, (ast.AsyncWith, ast.With)):
            for item in node.items:
                if item.optional_vars is None:
                    continue
                ctx = dotted(item.context_expr.func if isinstance(item.context_expr, ast.Call)
                             else item.context_expr)
                if isinstance(item.optional_vars, ast.Name) and ctx:
                    out[item.optional_vars.id] = ctx
    for arg in list(getattr(fn_node.args, "args", [])) + list(getattr(fn_node.args, "kwonlyargs", [])):
        ann = dotted(arg.annotation) if arg.annotation is not None else ""
        if ann:
            out.setdefault(arg.arg, ann)
    return out


def pass_a(repo: str, index: dict) -> list[dict]:
    reached, route_names = request_path_names(index)
    defs = index["defs"]
    by_name: dict[str, list[dict]] = defaultdict(list)
    for d in defs:
        by_name[d["name"]].append(d)
    rows: list[dict] = []

    def scan(fn: dict, depth: int, kind: str) -> list[dict]:
        tree, src = index["files"][fn["file"]]
        node = find_node(tree, fn["name"], fn["line"])
        if node is None:
            return []
        receivers = local_receivers(node, index["module_assigns"])
        scanner = CallScanner({**fn, "get_node": lambda n=node: n}, src, receivers)
        scanner.scan()
        out = []
        for hit in scanner.hits:
            out.append(
                {
                    "repo": repo,
                    "file": fn["file"],
                    "line": hit["line"],
                    "function": fn["name"],
                    "function_async": "yes" if fn["is_async"] else "no",
                    "kind": kind,
                    "callee": hit["callee"],
                    "call_depth": depth,
                    "route_or_dependency": reached.get(fn["name"], ""),
                    "reachable_from": reached.get(fn["name"], "unknown"),
                    "evidence": source_line(src, hit["line"]),
                    "exclusion_reason": hit["note"],
                    "family": hit["family"],
                    "detector_version": DETECTOR_VERSION,
                }
            )
        return out

    for fn in defs:
        if not fn["is_async"]:
            continue
        on_path = fn["route_like"] or fn["name"] in reached
        if not on_path:
            continue
        kind = "route" if fn["route_like"] else "dependency"
        rows.extend(scan(fn, 0, kind))

        # one level into local sync helpers called from this async function
        tree, _src = index["files"][fn["file"]]
        node = find_node(tree, fn["name"], fn["line"])
        if node is None:
            continue
        for callee_name in local_callees(node):
            for helper in by_name.get(callee_name, []):
                if helper["is_async"] or helper["route_like"]:
                    continue
                rows.extend(scan(helper, 1, "helper"))
    return rows


def local_callees(fn_node: ast.AST) -> set[str]:
    """Plain-name calls in a function body (one level, no nested defs)."""
    names: set[str] = set()
    for node in ast.walk(fn_node):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node is not fn_node:
            continue
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            names.add(node.func.id)
    return names


def find_node(tree: ast.AST, name: str, line: int) -> ast.AST | None:
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name == name and node.lineno == line:
                return node
    return None


def source_line(src: str, line: int) -> str:
    lines = src.splitlines()
    if 1 <= line <= len(lines):
        return lines[line - 1].strip()[:300]
    return ""


# --------------------------------------------------------------------------
# pass B: heavy object in a per-request dependency
# --------------------------------------------------------------------------

def pass_b(repo: str, index: dict) -> list[dict]:
    reached, route_names = request_path_names(index)
    defs = index["defs"]
    by_name: dict[str, list[dict]] = defaultdict(list)
    for d in defs:
        by_name[d["name"]].append(d)
    rows: list[dict] = []

    for fn in defs:
        if fn["route_like"] or fn["name"] not in reached:
            continue  # pattern 3 is about dependencies, not the route body itself
        tree, src = index["files"][fn["file"]]
        node = find_node(tree, fn["name"], fn["line"])
        if node is None:
            continue

        cached, cache_note = caching_kind(fn, node, index)
        if cached == "yes":
            continue

        for depth, call, src_line in heavy_calls(node, by_name, index, fn["file"], depth=0):
            rows.append(
                {
                    "repo": repo,
                    "file": fn["file"],
                    "line": call["line"],
                    "function": fn["name"],
                    "function_async": "yes" if fn["is_async"] else "no",
                    "kind": "dependency",
                    "callee": call["callee"],
                    "call_depth": depth,
                    "route_or_dependency": reached.get(fn["name"], ""),
                    "reachable_from": reached.get(fn["name"], "unknown"),
                    "evidence": src_line,
                    "exclusion_reason": call["note"],
                    "family": call["family"],
                    "cached": cached,
                    "detector_version": DETECTOR_VERSION,
                }
            )
    return rows


def caching_kind(fn: dict, node: ast.AST, index: dict) -> tuple[str, str]:
    for name in fn["decorators"]:
        if last_part(name) in CACHE_DECORATORS:
            return "yes", f"decorator {name}"
    body = getattr(node, "body", [])
    for stmt in body:
        if isinstance(stmt, ast.Return) and stmt.value is not None:
            val = stmt.value
            if isinstance(val, ast.Attribute) and "state" in dotted(val.value):
                return "yes", "app.state reuse"
            if isinstance(val, ast.Name) and val.id in index["module_assigns"]:
                return "yes", f"module-level {val.id}"
            if isinstance(val, ast.Call) and last_part(dotted(val.func)) == "getattr":
                return "unknown", "getattr on state"
        if isinstance(stmt, ast.If):
            seg = ast.dump(stmt.test)
            if "None" in seg and "is" in seg:
                return "unknown", "singleton guard"
    return "no", ""


def heavy_calls(fn_node: ast.AST, by_name: dict, index: dict, file: str, depth: int):
    """Yield (depth, call-info, source-line) for heavy construction sites."""
    tree, src = index["files"][file]
    for node in ast.walk(fn_node):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node is not fn_node:
            continue
        if isinstance(node, ast.Call):
            name = dotted(node.func)
            lp = last_part(name)
            root = name.split(".", 1)[0]
            family = heavy_family(name, lp, root)
            if family:
                yield depth, {
                    "line": node.lineno,
                    "callee": name,
                    "family": family,
                    "note": "opaque_constructor" if family == "opaque" else "",
                }, source_line(src, node.lineno)
            elif depth == 0 and lp in by_name and lp != fn_node.name:
                # follow one level into a local callee
                callee = by_name[lp][0]
                ctree, _ = index["files"][callee["file"]]
                cnode = find_node(ctree, callee["name"], callee["line"])
                if cnode is not None:
                    yield from heavy_calls(cnode, by_name, index, callee["file"], depth=1)


def current_file(node: ast.AST, index: dict) -> str:
    for rel, (tree, _src) in index["files"].items():
        if tree is node:
            return rel
    return ""


def heavy_family(name: str, lp: str, root: str) -> str:
    if lp in {"create_engine", "create_async_engine", "sessionmaker",
              "async_sessionmaker", "ConnectionPool", "MongoClient",
              "AsyncMongoClient", "Redis"}:
        return "db"
    if lp in {"Client", "AsyncClient", "ClientSession", "Session"} and root in {
        "httpx", "requests", "aiohttp", "boto3", "botocore", "fabric"
    }:
        return "http"
    if lp in {"client", "resource"} and root == "boto3":
        return "cloud"
    if lp in {"SentenceTransformer", "AutoModel", "AutoTokenizer",
              "AutoModelForCausalLM", "pipeline", "InferenceSession", "load_model"}:
        return "model"
    if lp in {"read_csv", "read_parquet", "read_excel", "read_json"}:
        return "data"
    if lp in {"GenerativeModel", "OpenAI", "Anthropic", "Groq", "Cohere"}:
        return "model"
    if lp == "open" and root in {"", "io", "codecs", "builtins"}:
        return "file"
    return ""


# --------------------------------------------------------------------------
# driver
# --------------------------------------------------------------------------

def run_repo(job: tuple[str, Path]) -> tuple[str, list[dict], list[dict], str]:
    repo, repo_dir = job
    started = time.time()
    try:
        index = parse_repo(repo_dir)
        if index is None:
            return repo, [], [], "no-python"
        a = pass_a(repo, index)
        b = pass_b(repo, index)
        return repo, a, b, f"ok {time.time()-started:.1f}s"
    except Exception as exc:  # keep the sweep alive; record the failure
        detail = f"{type(exc).__name__}: {exc}"
        if os.environ.get("P23_DEBUG"):
            import traceback
            detail += "\n" + traceback.format_exc()
        return repo, [], [], f"error {detail}"


def cmd_pass(args) -> int:
    repos = sorted(p.name for p in REPOS.iterdir() if p.is_dir())
    if args.repos:
        wanted = {line.strip() for line in Path(args.repos).read_text().splitlines() if line.strip()}
        repos = [r for r in repos if r in wanted]
    if args.limit:
        repos = repos[: args.limit]

    jobs = [(r, REPOS / r) for r in repos]
    a_rows: list[dict] = []
    b_rows: list[dict] = []
    failures: list[dict] = []
    print(f"repos: {len(jobs)}", flush=True)
    started = time.time()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        futures = {pool.submit(run_repo, j): j[0] for j in jobs}
        for i, fut in enumerate(as_completed(futures), 1):
            repo, a, b, status = fut.result()
            a_rows.extend(a)
            b_rows.extend(b)
            if not status.startswith("ok") and status not in {"no-python"}:
                failures.append({"repo": repo, "status": status})
            if i % 25 == 0 or i == len(jobs):
                print(f"  {i}/{len(jobs)} repos, p2={len(a_rows)} p3={len(b_rows)}, "
                      f"{time.time()-started:.0f}s", flush=True)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if args.out:
        write_rows(Path(args.out), a_rows)
    if args.out_b:
        write_rows(Path(args.out_b), b_rows)
    if failures:
        fail_path = Path(args.out).with_suffix(".failures.csv") if args.out else OUT_DIR / "p23_failures.csv"
        write_rows(fail_path, failures)

    print(f"\npattern 2 rows: {len(a_rows)}")
    print_counter(a_rows, "family")
    print(f"pattern 3 rows: {len(b_rows)}")
    print_counter(b_rows, "family")
    print(f"repos with p2: {len({r['repo'] for r in a_rows})}, "
          f"repos with p3: {len({r['repo'] for r in b_rows})}")
    if failures:
        print(f"failed repos: {len(failures)} -> {fail_path}")
    return 0


def print_counter(rows: list[dict], key: str) -> None:
    for k, v in Counter(r.get(key, "") for r in rows).most_common():
        print(f"  {key}={k or '<none>'}: {v}")


def write_rows(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("")
        return
    fields = sorted({k for r in rows for k in r})
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})
    print(f"wrote {path} ({len(rows)} rows)")


def stratified(pool: list[dict], n: int, rng: random.Random) -> list[dict]:
    """Proportional sample by callee family, at least one row per family."""
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in pool:
        groups[r.get("family", "") or "other"].append(r)

    total = len(pool)
    quotas: dict[str, int] = {}
    for fam, rows in groups.items():
        quotas[fam] = max(1, round(n * len(rows) / total)) if len(rows) > 1 else 1

    # trim or pad to exactly n, largest families first
    order = sorted(groups, key=lambda f: -len(groups[f]))
    guard = 0
    while sum(quotas.values()) > n and guard < 10_000:
        guard += 1
        for fam in reversed(order):
            if sum(quotas.values()) <= n:
                break
            if quotas[fam] > 1:
                quotas[fam] -= 1
    guard = 0
    while sum(quotas.values()) < n and guard < 10_000:
        guard += 1
        grew = False
        for fam in order:
            if sum(quotas.values()) >= n:
                break
            if quotas[fam] < len(groups[fam]):
                quotas[fam] += 1
                grew = True
        if not grew:
            break  # frame exhausted; do not spin

    chosen: list[dict] = []
    for fam, rows in groups.items():
        rng.shuffle(rows)
        chosen.extend(rows[: quotas.get(fam, 0)])
    rng.shuffle(chosen)
    return chosen[:n]


def cmd_sample(args) -> int:
    rows = list(csv.DictReader(open(args.matches)))
    if not rows:
        print("no rows")
        return 1
    key_fields = ("repo", "file", "line", "callee")
    seen_keys = set()
    deduped = []
    for r in rows:
        key = tuple(r.get(k, "") for k in key_fields)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        deduped.append(r)

    one_per_repo: dict[str, dict] = {}
    for r in deduped:
        one_per_repo.setdefault(r["repo"], r)
    pool = list(one_per_repo.values())
    frame = len(pool)
    rng = random.Random(args.seed)
    rng.shuffle(pool)

    if args.stratify:
        chosen = stratified(pool, args.n, rng)
    else:
        chosen = pool[: args.n]

    fields = [
        "match_id", "repo", "target", "file", "line", "function",
        "route_or_dependency", "snippet",
        "rater1_decision", "rater1_reason",
        "rater2_decision", "rater2_reason",
        "adjudication", "notes",
    ]
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for i, r in enumerate(chosen, 1):
            w.writerow(
                {
                    "match_id": f"{args.pattern}-{i:02d}",
                    "repo": r["repo"],
                    "target": r.get("callee", ""),
                    "file": r["file"],
                    "line": r["line"],
                    "function": r.get("function", ""),
                    "route_or_dependency": r.get("route_or_dependency", ""),
                    "snippet": r.get("evidence", ""),
                    "rater1_decision": "", "rater1_reason": "",
                    "rater2_decision": "", "rater2_reason": "",
                    "adjudication": "", "notes": "",
                }
            )
    print(f"deduped {len(deduped)}, one-per-repo frame {frame}, wrote {len(chosen)} -> {out}")
    if frame < args.n:
        print("WARNING: frame smaller than requested sample; do not pad.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    pa = sub.add_parser("pass-a")
    pa.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    pa.add_argument("--limit", type=int, default=0)
    pa.add_argument("--repos", default="")
    pa.add_argument("--out", default=str(OUT_DIR / "p2_matches.csv"))
    pa.add_argument("--out-b", default=str(OUT_DIR / "p3_matches.csv"))
    pa.set_defaults(func=cmd_pass)

    ps = sub.add_parser("sample")
    ps.add_argument("--matches", required=True)
    ps.add_argument("--pattern", default="P2")
    ps.add_argument("--n", type=int, default=30)
    ps.add_argument("--seed", type=int, default=20261203)
    ps.add_argument("--stratify", action="store_true")
    ps.add_argument("--out", required=True)
    ps.set_defaults(func=cmd_sample)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
