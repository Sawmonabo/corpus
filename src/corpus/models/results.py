"""Domain models for search and RAG output."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, ConfigDict

if TYPE_CHECKING:
    from corpus.models.catalog import (
        CrossReferences,
        Gap,
    )
    from corpus.models.paper import (
        Paper,
        PaperSummary,
    )


class SearchResponse(BaseModel):
    """Response from a semantic search query.

    :param query: The original search query.
    :param top_k: Number of results requested.
    :param results: Ranked list of paper summaries.
    """

    model_config = ConfigDict(frozen=True)

    query: str
    top_k: int
    results: list[PaperSummary]


class RagPaper(BaseModel):
    """A paper formatted for RAG context inclusion.

    :param id: Arxiv paper identifier.
    :param title: Full paper title.
    :param url: URL to the abstract page.
    :param pdf: URL to the PDF file.
    :param tier: Relevance tier.
    :param categories: Category tags.
    :param authors: Author names.
    :param submitted: Submission date.
    :param abstract: Full abstract text.
    :param key_results: Quantitative results.
    :param relevance_notes: Curator notes.
    :param similarity_score: Cosine similarity.
    """

    model_config = ConfigDict(frozen=True)

    id: str
    title: str
    url: str
    pdf: str
    tier: int
    categories: list[str]
    authors: list[str]
    submitted: str
    abstract: str
    key_results: dict[str, Any] = {}
    relevance_notes: str = ""
    similarity_score: float = 0.0

    @classmethod
    def from_paper(
        cls,
        paper: Paper,
        *,
        similarity_score: float,
    ) -> RagPaper:
        """Create a RAG paper from a full Paper.

        :param paper: Source paper instance.
        :param similarity_score: Cosine similarity.
        :return: Paper formatted for RAG context.
        """
        return cls(
            id=paper.id,
            title=paper.title,
            url=paper.url,
            pdf=paper.pdf,
            tier=paper.tier,
            categories=paper.categories,
            authors=paper.authors,
            submitted=paper.submitted,
            abstract=paper.abstract,
            key_results=paper.key_results,
            relevance_notes=paper.relevance_notes,
            similarity_score=round(similarity_score, 4),
        )


_RAG_INSTRUCTION = (
    "Use the papers above as context to answer"
    " the query. Cite papers by arxiv ID."
    " Prefer higher-tier and higher-similarity"
    " papers. If the query is not answerable"
    " from the retrieved papers, say so."
)


class RagResponse(BaseModel):
    """Full RAG context block for LLM consumption.

    :param query: The original query.
    :param retrieved_count: Papers retrieved.
    :param papers: Retrieved papers with scores.
    :param instruction: Prompt for the consuming LLM.
    :param cross_references: Patterns and findings.
    :param gaps: Identified research gaps.
    """

    model_config = ConfigDict(frozen=True)

    query: str
    retrieved_count: int
    papers: list[RagPaper]
    instruction: str = _RAG_INSTRUCTION
    cross_references: CrossReferences | None = None
    gaps: list[Gap] | None = None


class FilterResponse(BaseModel):
    """Response from a filter query.

    :param filters: Applied filter parameters.
    :param count: Number of matching papers.
    :param results: Matching paper summaries.
    """

    model_config = ConfigDict(frozen=True)

    filters: dict[str, int | str | None]
    count: int
    results: list[PaperSummary]


class ListResponse(BaseModel):
    """Response from a list-all query.

    :param count: Total number of papers.
    :param tiers: Tier definitions from taxonomy.
    :param results: All paper summaries.
    """

    model_config = ConfigDict(frozen=True)

    count: int
    tiers: dict[str, str] = {}
    results: list[PaperSummary]


class EmbedResponse(BaseModel):
    """Response from the embed command.

    :param status: Operation status.
    :param papers_embedded: Number of papers.
    :param model: Embedding model name.
    :param embedding_dim: Embedding dimensionality.
    :param cache_path: Path to cached embeddings.
    """

    model_config = ConfigDict(frozen=True)

    status: str
    papers_embedded: int
    model: str
    embedding_dim: int
    cache_path: str


class ErrorResponse(BaseModel):
    """Structured error for agent consumption.

    :param error: Error message.
    :param fix: Suggested fix action.
    :param available_ids: Valid IDs if applicable.
    """

    model_config = ConfigDict(frozen=True)

    error: str
    fix: str = ""
    available_ids: list[str] = []
