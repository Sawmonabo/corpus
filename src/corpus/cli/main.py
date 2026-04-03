"""CLI entrypoint for the corpus tool.

All output is JSON for AI agent consumption.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Annotated

import typer

from corpus.engine.embeddings import EmbeddingEngine
from corpus.models.paper import PaperSummary
from corpus.models.results import (
    ErrorResponse,
    ListResponse,
)
from corpus.services.loader import CatalogLoader
from corpus.services.rag import RagService
from corpus.services.search import SearchService

app = typer.Typer(
    name="corpus",
    help=(
        "Semantic search and RAG over indexed"
        " research catalogs. All output is JSON."
    ),
    no_args_is_help=True,
    add_completion=False,
)

_CATALOGS_DIR = (
    Path(__file__).resolve().parents[3] / "catalogs"
)


def _resolve_catalogs_dir() -> Path:
    """Resolve the catalogs directory path.

    Uses ``CORPUS_CATALOGS_DIR`` env var if set,
    otherwise falls back to the ``catalogs/`` directory
    relative to the project root.

    :return: Resolved catalogs directory path.
    """
    env_path = os.environ.get("CORPUS_CATALOGS_DIR")
    if env_path:
        return Path(env_path)
    return _CATALOGS_DIR


def _emit(obj: object) -> None:
    """Serialise a pydantic model or dict to stdout.

    :param obj: Object with a model_dump method or dict.
    """
    if hasattr(obj, "model_dump"):
        data = obj.model_dump()  # type: ignore[union-attr]
    else:
        data = obj
    typer.echo(json.dumps(data))


def _fail(message: str, fix: str = "") -> None:
    """Emit an error response and exit.

    :param message: Error message.
    :param fix: Suggested fix action.
    :raises SystemExit: Always exits with code 1.
    """
    response = ErrorResponse(error=message, fix=fix)
    _emit(response)
    raise SystemExit(1)


def _build_services(
    catalog_name: str,
) -> tuple[SearchService, RagService]:
    """Build search and RAG services for a catalog.

    :param catalog_name: Catalog filename without ext.
    :return: Tuple of (SearchService, RagService).
    """
    catalogs_dir = _resolve_catalogs_dir()
    loader = CatalogLoader(catalogs_dir)

    try:
        catalog = loader.load_by_name(catalog_name)
    except FileNotFoundError:
        available = [
            p.stem for p in loader.list_catalogs()
        ]
        _fail(
            f"catalog not found: {catalog_name}",
            fix=(
                "available catalogs: "
                + ", ".join(available)
            )
            if available
            else "no catalogs in catalogs/",
        )
        sys.exit(1)

    engine = EmbeddingEngine()
    cache_dir = (
        catalogs_dir / f".cache-{catalog_name}"
    )
    search_service = SearchService(
        catalog, engine, cache_dir
    )
    rag_service = RagService(
        catalog, engine, cache_dir
    )
    return search_service, rag_service


CatalogArg = Annotated[
    str,
    typer.Option(
        "--catalog",
        "-c",
        help="Catalog name (filename without .json)",
    ),
]


@app.command()
def embed(
    catalog: CatalogArg = "arxiv-vuln-catalog",
) -> None:
    """Pre-compute and cache embeddings."""
    search_service, _ = _build_services(catalog)
    result = search_service.embed()
    _emit(result)


@app.command()
def search(
    query: Annotated[
        str,
        typer.Argument(help="Natural language query"),
    ],
    top_k: Annotated[
        int,
        typer.Option(
            "--top-k",
            "-k",
            help="Number of results",
        ),
    ] = 5,
    catalog: CatalogArg = (
        "arxiv-vuln-catalog"
    ),
) -> None:
    """Semantic search over papers."""
    search_service, _ = _build_services(catalog)
    try:
        result = search_service.search(query, top_k)
    except FileNotFoundError:
        _fail(
            "embeddings not cached",
            fix="run: corpus embed -c " + catalog,
        )
    _emit(result)


@app.command()
def rag(
    query: Annotated[
        str,
        typer.Argument(help="Natural language query"),
    ],
    top_k: Annotated[
        int,
        typer.Option(
            "--top-k",
            "-k",
            help="Papers to retrieve",
        ),
    ] = 5,
    catalog: CatalogArg = (
        "arxiv-vuln-catalog"
    ),
) -> None:
    """Retrieve papers as LLM context block."""
    _, rag_service = _build_services(catalog)
    try:
        result = rag_service.retrieve(query, top_k)
    except FileNotFoundError:
        _fail(
            "embeddings not cached",
            fix="run: corpus embed -c " + catalog,
        )
    _emit(result)


@app.command(name="filter")
def filter_cmd(
    tier: Annotated[
        int | None,
        typer.Option(
            "--tier",
            "-t",
            help="Filter by tier (1-5)",
        ),
    ] = None,
    category: Annotated[
        str | None,
        typer.Option(
            "--category",
            help="Filter by category tag",
        ),
    ] = None,
    catalog: CatalogArg = (
        "arxiv-vuln-catalog"
    ),
) -> None:
    """Filter papers by tier and/or category."""
    search_service, _ = _build_services(catalog)
    result = search_service.filter_papers(
        tier=tier, category=category
    )
    _emit(result)


@app.command()
def get(
    paper_id: Annotated[
        str,
        typer.Argument(help="Arxiv paper ID"),
    ],
    catalog: CatalogArg = (
        "arxiv-vuln-catalog"
    ),
) -> None:
    """Get full paper details by arxiv ID."""
    catalogs_dir = _resolve_catalogs_dir()
    loader = CatalogLoader(catalogs_dir)
    try:
        loaded_catalog = loader.load_by_name(catalog)
    except FileNotFoundError:
        _fail(f"catalog not found: {catalog}")
        return

    paper = next(
        (
            p
            for p in loaded_catalog.papers
            if p.id == paper_id
        ),
        None,
    )
    if paper is None:
        available_ids = [
            p.id for p in loaded_catalog.papers
        ]
        response = ErrorResponse(
            error=f"paper not found: {paper_id}",
            available_ids=available_ids,
        )
        _emit(response)
        raise SystemExit(1)
    _emit(paper)


@app.command(name="list")
def list_cmd(
    catalog: CatalogArg = (
        "arxiv-vuln-catalog"
    ),
) -> None:
    """List all papers with compact summaries."""
    catalogs_dir = _resolve_catalogs_dir()
    loader = CatalogLoader(catalogs_dir)
    try:
        loaded_catalog = loader.load_by_name(catalog)
    except FileNotFoundError:
        _fail(f"catalog not found: {catalog}")
        return

    results = [
        PaperSummary.from_paper(p)
        for p in loaded_catalog.papers
    ]
    tiers = loaded_catalog.taxonomy.get("tiers", {})
    response = ListResponse(
        count=len(results),
        tiers=tiers,
        results=results,
    )
    _emit(response)


@app.command()
def gaps(
    catalog: CatalogArg = (
        "arxiv-vuln-catalog"
    ),
) -> None:
    """Show identified research gaps."""
    catalogs_dir = _resolve_catalogs_dir()
    loader = CatalogLoader(catalogs_dir)
    try:
        loaded_catalog = loader.load_by_name(catalog)
    except FileNotFoundError:
        _fail(f"catalog not found: {catalog}")
        return

    gap_list = [
        g.model_dump()
        for g in loaded_catalog.gaps_identified
    ]
    _emit({"gaps": gap_list})


@app.command()
def patterns(
    catalog: CatalogArg = (
        "arxiv-vuln-catalog"
    ),
) -> None:
    """Show agentic architecture patterns."""
    catalogs_dir = _resolve_catalogs_dir()
    loader = CatalogLoader(catalogs_dir)
    try:
        loaded_catalog = loader.load_by_name(catalog)
    except FileNotFoundError:
        _fail(f"catalog not found: {catalog}")
        return

    cross_refs = loaded_catalog.cross_references
    _emit(cross_refs)


@app.command()
def catalogs() -> None:
    """List available catalog files."""
    catalogs_dir = _resolve_catalogs_dir()
    loader = CatalogLoader(catalogs_dir)
    catalog_files = loader.list_catalogs()
    result = {
        "catalogs_dir": str(catalogs_dir),
        "catalogs": [
            {"name": p.stem, "path": str(p)}
            for p in catalog_files
        ],
    }
    _emit(result)


def main() -> None:
    """CLI entrypoint."""
    app()
