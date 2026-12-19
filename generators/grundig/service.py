"""High level operations around the Grundig engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from .catalog import MODELS, Model, parse_address
from .dump import DumpImage
from .engine import (
    DEFAULT,
    GrundigInputError,
    GrundigState,
    Notice,
    parse_hex,
)
from .explanations import FieldNote, field_notes, steps_for_state


@dataclass
class Analysis:
    code_text: str
    code_state: str
    toggle_enabled: bool
    colors: Dict[int, str]
    notes: Dict[int, FieldNote]
    steps: Optional[Dict[str, int]]
    has_results: bool


@dataclass
class ExtractionResult:
    fields: Dict[int, str]
    applied: List[int] = field(default_factory=list)
    missing: List[str] = field(default_factory=list)


class GrundigService:
    def __init__(self) -> None:
        self.state = GrundigState()

    # -- model -------------------------------------------------------------

    @property
    def model(self) -> Model:
        return MODELS[self.state.selected_model]

    def select_model(self, model_id: int) -> None:
        self.state.select_model(model_id)

    # -- inputs ------------------------------------------------------------

    def set_field(self, index: int, value: str) -> None:
        text = value.upper() if index in (7, 8) else value
        self.state.set_field(index, text)

    def set_favourite(self, text: str) -> None:
        self.state.set_field(11, text)

    # -- operations --------------------------------------------------------

    def clear_form(self) -> None:
        self.state.clear_form()

    def check_dump(self) -> None:
        self.state.check(8)

    def repair_dump(self) -> None:
        self.state.check(16)

    def swap(self) -> None:
        self.state.swap()

    def toggle_active(self) -> None:
        self.state.toggle_active()

    def step_safe(self, new_safe: int) -> bool:
        if new_safe < 1 or new_safe > 9:
            return False
        self.state.set_field(10, str(new_safe))
        self.state.updown_click()
        return True

    def calc_favourite(self, text: str) -> bool:
        self.state.set_field(11, text)
        return self.state.calc_favourite()

    # -- dump --------------------------------------------------------------

    def extract_from_dump(self, dump: DumpImage) -> ExtractionResult:
        addresses = self.model.addresses
        result = ExtractionResult(fields={})
        for index, label in enumerate(addresses, start=1):
            address = parse_address(label)
            hex_value = dump.read_hex(address)
            if hex_value is None:
                result.fields[index] = ""
                result.missing.append(label)
            else:
                result.fields[index] = hex_value
                result.applied.append(index)

        self.state.reset_results()
        for index in range(1, 9):
            self.state.set_field(index, result.fields[index], mirror=False)
        return result

    def patch_values(self) -> Tuple[Dict[int, int], List[str]]:
        values: Dict[int, int] = {}
        invalid: List[str] = []
        f = self.state.fields
        for index, label in enumerate(self.model.addresses, start=1):
            text = f.get(index, "")
            if len(text) != 2:
                invalid.append(label)
                continue
            try:
                values[parse_address(label)] = parse_hex(text)
            except (GrundigInputError, ValueError):
                invalid.append(label)
        return values, invalid

    # -- read model --------------------------------------------------------

    @property
    def notice(self) -> Optional[Notice]:
        return self.state.notice

    def analysis(self) -> Analysis:
        state = self.state
        has_results = bool(state.fields.get(9)) or any(
            color != DEFAULT for color in state.colors.values()
        )
        return Analysis(
            code_text=state.fields.get(9, ""),
            code_state=state.code_state,
            toggle_enabled=state.toggle_enabled,
            colors=dict(state.colors),
            notes=field_notes(state),
            steps=steps_for_state(state) if has_results else None,
            has_results=has_results,
        )
