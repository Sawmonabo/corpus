"""Domain models for catalog metadata and taxonomy."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, ConfigDict

if TYPE_CHECKING:
    from corpus.models.paper import Paper


class DateRange(BaseModel):
    """Date range for catalog coverage.

    :param start: Start date as ISO string.
    :param end: End date as ISO string.
    """

    model_config = ConfigDict(frozen=True)

    start: str
    end: str


class CatalogMetadata(BaseModel):
    """Metadata describing a catalog's provenance.

    :param description: Human-readable description.
    :param source_categories: Arxiv categories scraped.
    :param date_range: Date range of the scan.
    :param total_papers_scanned: Papers examined.
    :param total_relevant_found: Papers included.
    :param created: Catalog creation date.
    :param created_by: Creation method description.
    :param search_terms: Terms used during curation.
    """

    model_config = ConfigDict(frozen=True)

    description: str = ""
    source_categories: list[str] = []
    source_url_pattern: str = ""
    date_range: DateRange | None = None
    total_papers_scanned: int = 0
    total_relevant_found: int = 0
    created: str = ""
    created_by: str = ""
    search_terms: list[str] = []


class Gap(BaseModel):
    """An identified research gap.

    :param category: Gap category tag.
    :param description: Description of the gap.
    :param opportunity: Potential research direction.
    """

    model_config = ConfigDict(frozen=True)

    category: str
    description: str
    opportunity: str = ""


class ArchitecturePattern(BaseModel):
    """A reusable agentic architecture pattern.

    :param pattern: Pattern name/description.
    :param papers: Paper IDs exhibiting this pattern.
    """

    model_config = ConfigDict(frozen=True)

    pattern: str
    papers: list[str]


class KeyFinding(BaseModel):
    """A cross-cutting research finding.

    :param finding: Description of the finding.
    :param papers: Paper IDs supporting this finding.
    """

    model_config = ConfigDict(frozen=True)

    finding: str
    papers: list[str]


class CrossReferences(BaseModel):
    """Cross-reference data across the catalog.

    :param agentic_architecture_patterns: Patterns.
    :param key_findings: Cross-cutting findings.
    """

    model_config = ConfigDict(frozen=True)

    agentic_architecture_patterns: list[ArchitecturePattern] = []
    key_findings: list[KeyFinding] = []


class Catalog(BaseModel):
    """A complete research catalog with papers and meta.

    :param metadata: Catalog provenance metadata.
    :param taxonomy: Tier and category definitions.
    :param papers: List of indexed papers.
    :param gaps_identified: Known research gaps.
    :param cross_references: Patterns and findings.
    """

    model_config = ConfigDict(frozen=True)

    metadata: CatalogMetadata = CatalogMetadata()
    taxonomy: dict[str, Any] = {}
    papers: list[Paper] = []
    gaps_identified: list[Gap] = []
    cross_references: CrossReferences = CrossReferences()
