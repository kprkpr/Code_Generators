"""Generator registry."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .base import GeneratorSpec


def get_generators():
    """Return the list of available generators."""
    from .base import GeneratorSpec
    from .grundig.page import GrundigPage

    return [
        GeneratorSpec(
            id="grundig",
            title_key="nav.grundig",
            subtitle_key="nav.grundig_sub",
            page_factory=GrundigPage,
        )
    ]


__all__ = ["get_generators", "GeneratorSpec"]
