"""Domain models subpackage.

Imports all models and rebuilds Pydantic schemas that
use TYPE_CHECKING forward references.
"""

from corpus.models.catalog import (
    ArchitecturePattern,
    Catalog,
    CatalogMetadata,
    CrossReferences,
    DateRange,
    Gap,
    KeyFinding,
)
from corpus.models.paper import Paper, PaperSummary
from corpus.models.results import (
    EmbedResponse,
    ErrorResponse,
    FilterResponse,
    ListResponse,
    RagPaper,
    RagResponse,
    SearchResponse,
)

_TYPES_NS: dict[str, type] = {
    "Paper": Paper,
    "PaperSummary": PaperSummary,
    "CrossReferences": CrossReferences,
    "Gap": Gap,
}

Catalog.model_rebuild(_types_namespace=_TYPES_NS)
RagPaper.model_rebuild(_types_namespace=_TYPES_NS)
RagResponse.model_rebuild(_types_namespace=_TYPES_NS)
SearchResponse.model_rebuild(_types_namespace=_TYPES_NS)
FilterResponse.model_rebuild(_types_namespace=_TYPES_NS)
ListResponse.model_rebuild(_types_namespace=_TYPES_NS)

__all__ = [
    "ArchitecturePattern",
    "Catalog",
    "CatalogMetadata",
    "CrossReferences",
    "DateRange",
    "EmbedResponse",
    "ErrorResponse",
    "FilterResponse",
    "Gap",
    "KeyFinding",
    "ListResponse",
    "Paper",
    "PaperSummary",
    "RagPaper",
    "RagResponse",
    "SearchResponse",
]
