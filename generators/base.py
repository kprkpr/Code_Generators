"""Shared contract for generator pages."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class GeneratorSpec:
    """Describes a generator shown in the application sidebar."""

    id: str
    title_key: str
    subtitle_key: str
    page_factory: Callable
