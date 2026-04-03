"""Catalog loading service."""

from __future__ import annotations

import json
from pathlib import Path

from corpus.models.catalog import Catalog


class CatalogLoader:
    """Loads and validates catalog JSON files.

    :param data_dir: Directory containing catalog files.
    """

    def __init__(self, data_dir: Path) -> None:
        """Initialise the loader with a data directory.

        :param data_dir: Path to the data directory.
        """
        self._data_dir = data_dir

    @property
    def data_dir(self) -> Path:
        """Return the configured data directory.

        :return: Path to the data directory.
        """
        return self._data_dir

    def list_catalogs(self) -> list[Path]:
        """List all catalog JSON files in data_dir.

        :return: Sorted list of catalog file paths.
        """
        if not self._data_dir.exists():
            return []
        catalog_files = sorted(
            self._data_dir.glob("*.json")
        )
        return catalog_files

    def load(self, catalog_path: Path) -> Catalog:
        """Load and validate a single catalog file.

        :param catalog_path: Path to the JSON file.
        :return: Validated Catalog instance.
        :raises FileNotFoundError: If file is missing.
        :raises ValueError: If JSON is invalid.
        """
        if not catalog_path.exists():
            msg = f"catalog not found: {catalog_path}"
            raise FileNotFoundError(msg)
        raw_text = catalog_path.read_text(
            encoding="utf-8"
        )
        raw_data = json.loads(raw_text)
        return Catalog.model_validate(raw_data)

    def load_by_name(self, name: str) -> Catalog:
        """Load a catalog by filename (without .json).

        :param name: Catalog name without extension.
        :return: Validated Catalog instance.
        :raises FileNotFoundError: If not found.
        """
        catalog_path = self._data_dir / f"{name}.json"
        return self.load(catalog_path)
