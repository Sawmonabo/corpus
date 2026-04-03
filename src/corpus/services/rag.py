"""RAG context retrieval service."""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from corpus.models.results import RagPaper, RagResponse

if TYPE_CHECKING:
    from pathlib import Path

    from corpus.engine.embeddings import (
        EmbeddingEngine,
    )
    from corpus.models.catalog import Catalog
    from corpus.models.paper import Paper


class RagService:
    """Retrieves papers and formats as LLM context.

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
        """Initialise the RAG service.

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

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
    ) -> RagResponse:
        """Retrieve papers as structured LLM context.

        Performs semantic search and formats results
        as a complete RAG context block including
        cross-references and identified gaps.

        :param query: Natural language query.
        :param top_k: Number of papers to retrieve.
        :return: Full RAG context response.
        :raises FileNotFoundError: If not embedded.
        """
        corpus_embeddings, cached_ids = self._engine.load_cache(
            self.cache_path
        )
        query_embedding = self._engine.encode([query])
        scores = self._engine.cosine_similarity(
            query_embedding, corpus_embeddings
        )

        ranked_indices = np.argsort(scores)[::-1][:top_k]
        rag_papers: list[RagPaper] = []
        for index in ranked_indices:
            paper_id = cached_ids[int(index)]
            paper = self._paper_by_id(paper_id)
            rag_paper = RagPaper.from_paper(
                paper,
                similarity_score=float(scores[index]),
            )
            rag_papers.append(rag_paper)

        cross_refs = (
            self._catalog.cross_references
            if self._catalog.cross_references
            else None
        )
        gaps = (
            self._catalog.gaps_identified
            if self._catalog.gaps_identified
            else None
        )

        return RagResponse(
            query=query,
            retrieved_count=len(rag_papers),
            papers=rag_papers,
            cross_references=cross_refs,
            gaps=gaps,
        )
