"""Domain models for research papers and catalogs."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict


class Paper(BaseModel):
    """A single indexed research paper.

    :param id: Arxiv paper identifier.
    :param title: Full paper title.
    :param url: URL to the abstract page.
    :param pdf: URL to the PDF file.
    :param authors: List of author names.
    :param submitted: Submission date as ISO string.
    :param tier: Relevance tier (1 = highest).
    :param categories: List of category tags.
    :param abstract: Full paper abstract text.
    :param key_results: Quantitative results dict.
    :param relevance_notes: Curator notes on relevance.
    """

    model_config = ConfigDict(frozen=True)

    id: str
    title: str
    url: str
    pdf: str
    authors: list[str]
    submitted: str
    tier: int
    categories: list[str]
    abstract: str
    key_results: dict[str, Any] = {}
    relevance_notes: str = ""


class PaperSummary(BaseModel):
    """Compact paper summary for list/search output.

    :param id: Arxiv paper identifier.
    :param title: Full paper title.
    :param url: URL to the abstract page.
    :param tier: Relevance tier (1 = highest).
    :param categories: List of category tags.
    :param submitted: Submission date as ISO string.
    :param authors: List of author names.
    :param score: Similarity score (set during search).
    """

    model_config = ConfigDict(frozen=True)

    id: str
    title: str
    url: str
    tier: int
    categories: list[str]
    submitted: str
    authors: list[str]
    score: float | None = None

    @classmethod
    def from_paper(
        cls,
        paper: Paper,
        *,
        score: float | None = None,
    ) -> PaperSummary:
        """Create a summary from a full Paper.

        :param paper: Source paper instance.
        :param score: Optional similarity score.
        :return: Compact paper summary.
        """
        return cls(
            id=paper.id,
            title=paper.title,
            url=paper.url,
            tier=paper.tier,
            categories=paper.categories,
            submitted=paper.submitted,
            authors=paper.authors,
            score=score,
        )
