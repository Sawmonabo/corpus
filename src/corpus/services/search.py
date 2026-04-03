"""Semantic search service over paper catalogs."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from corpus.engine.embeddings import EmbeddingEngine
from corpus.models.catalog import Catalog
from corpus.models.paper import Paper, PaperSummary
from corpus.models.results import (
    EmbedResponse,
    FilterResponse,
    SearchResponse,
)


class SearchService:
    """Provides semantic search over a loaded catalog.

    :param catalog: Loaded catalog instance.
    :param engine: Embedding engine instance.
    :param cache_dir: Directory for embedding caches.
    """

    def __init__(
        self,
        catalog: Catalog,
        engine: EmbeddingEngine,
        cache_dir: Path,
    ) -> None:
        """Initialise the search service.

        :param catalog: Loaded catalog instance.
        :param engine: Embedding engine.
        :param cache_dir: Cache directory path.
        """
        self._catalog = catalog
        self._engine = engine
        self._cache_dir = cache_dir

    @property
    def cache_path(self) -> Path:
        """Return the embeddings cache file path.

        :return: Path to the npz cache file.
        """
        return self._cache_dir / ".embeddings.npz"

    def _paper_by_id(self, paper_id: str) -> Paper:
        """Look up a paper by its arxiv ID.

        :param paper_id: Arxiv identifier.
        :return: Matching Paper instance.
        :raises KeyError: If paper ID not found.
        """
        for paper in self._catalog.papers:
            if paper.id == paper_id:
                return paper
        msg = f"paper not found: {paper_id}"
        raise KeyError(msg)

    def embed(self) -> EmbedResponse:
        """Compute and cache embeddings for all papers.

        :return: Embed operation response.
        """
        papers = self._catalog.papers
        corpus = self._engine.build_corpus(papers)
        paper_ids = [p.id for p in papers]

        embeddings = self._engine.encode(corpus)
        self._cache_dir.mkdir(
            parents=True, exist_ok=True
        )
        self._engine.save_cache(
            self.cache_path, embeddings, paper_ids
        )

        return EmbedResponse(
            status="ok",
            papers_embedded=len(papers),
            model=self._engine.model_name,
            embedding_dim=int(embeddings.shape[1]),
            cache_path=str(self.cache_path),
        )

    def search(
        self,
        query: str,
        top_k: int = 5,
    ) -> SearchResponse:
        """Run semantic search over the catalog.

        :param query: Natural language search query.
        :param top_k: Number of results to return.
        :return: Ranked search results.
        :raises FileNotFoundError: If not embedded.
        """
        corpus_embeddings, cached_ids = (
            self._engine.load_cache(self.cache_path)
        )
        query_embedding = self._engine.encode([query])
        scores = self._engine.cosine_similarity(
            query_embedding, corpus_embeddings
        )

        ranked_indices = np.argsort(scores)[::-1][
            :top_k
        ]
        results: list[PaperSummary] = []
        for index in ranked_indices:
            paper_id = cached_ids[int(index)]
            paper = self._paper_by_id(paper_id)
            summary = PaperSummary.from_paper(
                paper,
                score=round(float(scores[index]), 4),
            )
            results.append(summary)

        return SearchResponse(
            query=query,
            top_k=top_k,
            results=results,
        )

    def filter_papers(
        self,
        *,
        tier: int | None = None,
        category: str | None = None,
    ) -> FilterResponse:
        """Filter papers by tier and/or category.

        :param tier: Optional tier filter (1-5).
        :param category: Optional category tag filter.
        :return: Filtered paper summaries.
        """
        filtered = list(self._catalog.papers)
        if tier is not None:
            filtered = [
                p for p in filtered if p.tier == tier
            ]
        if category is not None:
            filtered = [
                p
                for p in filtered
                if category in p.categories
            ]

        results = [
            PaperSummary.from_paper(p)
            for p in filtered
        ]
        return FilterResponse(
            filters={
                "tier": tier,
                "category": category,
            },
            count=len(results),
            results=results,
        )
