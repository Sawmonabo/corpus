"""Embedding engine for semantic vector operations."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from numpy.typing import NDArray
from sentence_transformers import SentenceTransformer

from corpus.models.paper import Paper

DEFAULT_MODEL = "all-MiniLM-L6-v2"


class EmbeddingEngine:
    """Manages embedding computation and caching.

    Wraps a sentence-transformer model to embed paper
    corpora and queries, with on-disk caching via npz.

    :param model_name: HuggingFace model identifier.
    """

    def __init__(
        self,
        model_name: str = DEFAULT_MODEL,
    ) -> None:
        """Initialise the embedding engine.

        :param model_name: Sentence-transformer model.
        """
        self._model_name = model_name
        self._model: SentenceTransformer | None = None

    @property
    def model_name(self) -> str:
        """Return the configured model name.

        :return: Model identifier string.
        """
        return self._model_name

    def _load_model(self) -> SentenceTransformer:
        """Lazy-load the sentence-transformer model.

        :return: Loaded model instance.
        """
        if self._model is None:
            self._model = SentenceTransformer(
                self._model_name
            )
        return self._model

    @staticmethod
    def build_corpus(papers: list[Paper]) -> list[str]:
        """Build searchable text from paper fields.

        Concatenates title, abstract, categories, and
        relevance notes into one string per paper.

        :param papers: List of Paper instances.
        :return: Corpus strings, one per paper.
        """
        corpus: list[str] = []
        for paper in papers:
            parts = [
                paper.title,
                paper.abstract,
                " ".join(paper.categories),
                paper.relevance_notes,
            ]
            corpus.append(" ".join(parts))
        return corpus

    def encode(
        self,
        texts: list[str],
    ) -> NDArray[np.float32]:
        """Encode texts into normalised embeddings.

        :param texts: List of text strings to embed.
        :return: Array of shape ``(n, dim)``.
        """
        model = self._load_model()
        embeddings: NDArray[np.float32] = model.encode(
            texts,
            show_progress_bar=False,
            normalize_embeddings=True,
        )
        return embeddings

    @staticmethod
    def save_cache(
        path: Path,
        embeddings: NDArray[np.float32],
        paper_ids: list[str],
    ) -> None:
        """Persist embeddings and IDs to disk.

        :param path: File path for the npz cache.
        :param embeddings: Embedding matrix.
        :param paper_ids: Corresponding paper IDs.
        """
        np.savez_compressed(
            path,
            embeddings=embeddings,
            paper_ids=np.array(paper_ids),
        )

    @staticmethod
    def load_cache(
        path: Path,
    ) -> tuple[NDArray[np.float32], list[str]]:
        """Load cached embeddings from disk.

        :param path: Path to the npz cache file.
        :return: Tuple of (embeddings, paper_ids).
        :raises FileNotFoundError: If cache is missing.
        """
        if not path.exists():
            msg = (
                f"embeddings cache not found: {path}"
            )
            raise FileNotFoundError(msg)
        data = np.load(path)
        paper_ids: list[str] = (
            data["paper_ids"].tolist()
        )
        embeddings: NDArray[np.float32] = data[
            "embeddings"
        ]
        return embeddings, paper_ids

    @staticmethod
    def cosine_similarity(
        query_embedding: NDArray[np.float32],
        corpus_embeddings: NDArray[np.float32],
    ) -> NDArray[np.float32]:
        """Compute cosine similarity scores.

        Both inputs must be L2-normalised.

        :param query_embedding: Query ``(1, dim)``.
        :param corpus_embeddings: Corpus ``(n, dim)``.
        :return: Similarity scores of shape ``(n,)``.
        """
        scores: NDArray[np.float32] = (
            corpus_embeddings @ query_embedding.T
        ).flatten()
        return scores
