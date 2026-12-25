"""Settings, each of which can be overridden with an environment variable."""

import os
from dataclasses import dataclass, field
from pathlib import Path


def _env(name: str, default: str):
    return field(default_factory=lambda: os.environ.get(name, default))


@dataclass(frozen=True)
class Settings:
    chat_model: str = _env("ASKPDF_CHAT_MODEL", "llama3.2:3b")
    embed_model: str = _env("ASKPDF_EMBED_MODEL", "nomic-embed-text")
    index_dir: Path = field(
        default_factory=lambda: Path(os.environ.get("ASKPDF_INDEX_DIR", ".askpdf"))
    )
