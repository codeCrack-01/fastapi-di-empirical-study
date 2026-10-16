from __future__ import annotations

from pydantic import BaseModel, Field, field_serializer
from typing import Optional, Literal

DependsProvenance = Literal["fastapi", "local", "third_party", "unknown"]


class DependsCall(BaseModel):
    line: int
    col: int
    argument: str
    context_function: Optional[str] = None
    context_class: Optional[str] = None
    in_signature: bool = False
    provenance: DependsProvenance = "fastapi"


class SecurityCall(BaseModel):
    line: int
    col: int
    argument: str
    scopes: list[str] = Field(default_factory=list)
    context_function: Optional[str] = None
    provenance: DependsProvenance = "fastapi"


class AnnotatedDepends(BaseModel):
    line: int
    col: int
    annotated_type: str
    depends_argument: str
    context_function: Optional[str] = None
    provenance: DependsProvenance = "fastapi"


class YieldFunction(BaseModel):
    line: int
    col: int
    name: str
    used_as_dependency: bool = False


class RouterDepCall(BaseModel):
    line: int
    col: int
    router_name: str
    dependencies: list[str] = Field(default_factory=list)


class AppDepCall(BaseModel):
    line: int
    col: int
    app_name: str
    dependencies: list[str] = Field(default_factory=list)


class OverrideCall(BaseModel):
    line: int
    col: int
    original_dependency: str
    override_dependency: str


class CallableClassDep(BaseModel):
    line: int
    col: int
    class_name: str
    context_function: Optional[str] = None


class ManualDiSite(BaseModel):
    line: int
    col: int
    kind: str
    detail: str = ""
    context_function: Optional[str] = None
    handler_name: Optional[str] = None
    # Fowler-form evidence provenance. `evidence_type` mirrors the DI form
    # (constructor/setter/attribute/interface or the separate service_locator);
    # `confidence` separates a form whose consumer AND supplier halves were both
    # seen in the AST ("direct") from one inferred from a single half
    # ("heuristic"). Both are recorded so precision can be measured per form
    # instead of being averaged into one misleading number.
    evidence_type: str = ""
    confidence: str = "direct"


class RouteHandler(BaseModel):
    line: int
    col: int
    path: str = ""
    methods: list[str] = Field(default_factory=list)
    handler_name: str = ""
    obj_name: str = "app"


class ContainerWiringSite(BaseModel):
    line: int
    col: int
    kind: str = ""  # from_dishka_param|provide_param|inject_decorated_handler|depends_on_provide
    detail: str = ""
    handler_name: Optional[str] = None
    obj_name: str = "app"


class FileReport(BaseModel):
    path: str
    is_test: bool = False
    imports_fastapi: bool = False
    depends_calls: list[DependsCall] = Field(default_factory=list)
    security_calls: list[SecurityCall] = Field(default_factory=list)
    annotated_depends: list[AnnotatedDepends] = Field(default_factory=list)
    yield_functions: list[YieldFunction] = Field(default_factory=list)
    router_dep_calls: list[RouterDepCall] = Field(default_factory=list)
    app_dep_calls: list[AppDepCall] = Field(default_factory=list)
    override_calls: list[OverrideCall] = Field(default_factory=list)
    callable_class_deps: list[CallableClassDep] = Field(default_factory=list)
    function_defs_with_depends: list[str] = Field(default_factory=list)
    non_fastapi_depends_sources: dict[str, str] = Field(default_factory=dict)
    fastapi_app_count: int = 0
    manual_di_sites: list[ManualDiSite] = Field(default_factory=list)
    ambient_state_providers: list[str] = Field(default_factory=list)
    container_wiring_sites: list[ContainerWiringSite] = Field(default_factory=list)
    route_handlers: list[RouteHandler] = Field(default_factory=list)
    # These three are collected as sets (see manual_di.py) and serialized by
    # Pydantic in iteration order, which varies between processes because Python
    # randomizes str hashing per process. That makes a re-extraction of
    # unchanged source produce byte-different -- but semantically identical --
    # reports, which defeats byte-level reproducibility checks on the corpus.
    # Sorting on write fixes the order at serialization time without changing
    # the set semantics the scanner relies on.
    #
    # A set serializes as a JSON array, so field_serializer is the only place
    # this can be corrected; validating the sort in a validator would not
    # survive Pydantic's own serialization path.
    @field_serializer("called_names", "imported_modules", "symbols_used")
    def _sorted_names(self, value: set[str]) -> list[str]:
        return sorted(value)

    called_names: set[str] = Field(default_factory=set)
    imported_modules: set[str] = Field(default_factory=set)
    symbols_used: set[str] = Field(default_factory=set)


class GraphNode(BaseModel):
    id: str
    file: str
    kind: str = "function"


class GraphEdge(BaseModel):
    source: str
    target: str
    source_file: str
    target_file: str


class DependencyGraph(BaseModel):
    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)
    max_depth: int = 0
    scope: str = "production"
    unresolved_depends: int = 0


class RepoCoverage(BaseModel):
    files_total: int = 0
    files_production: int = 0
    files_test: int = 0
    pct_production: float = 0.0


class RepoMetadata(BaseModel):
    name: str
    commit_sha: str = ""
    analysis_date: str = ""


class RepoAggregate(BaseModel):
    files_importing_fastapi: int = 0
    fastapi_app_count: int = 0
    depends_total: int = 0
    security_total: int = 0
    annotated_depends_total: int = 0
    yield_dep_total: int = 0
    router_dep_total: int = 0
    app_dep_total: int = 0
    override_total: int = 0
    callable_class_dep_total: int = 0
    manual_di_site_total: int = 0
    ambient_state_provider_total: int = 0


class RepoReport(BaseModel):
    schema_version: str
    extractor_version: str
    repo: RepoMetadata
    coverage: RepoCoverage
    aggregate: RepoAggregate
    test_aggregate: Optional[RepoAggregate] = None
    file_details: list[FileReport] = Field(default_factory=list)
    dependency_graph: DependencyGraph = Field(default_factory=DependencyGraph)
    observations: list[str] = Field(default_factory=list)
