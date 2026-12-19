"""Grundig generator page."""

from __future__ import annotations

import html
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PySide6.QtCore import QRegularExpression, QSize, Qt, QTimer
from PySide6.QtGui import QGuiApplication, QRegularExpressionValidator
from PySide6.QtWidgets import (
    QButtonGroup,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from app.theme import ThemeManager
from app.widgets.components import Banner, ByteField, Card, make_label, repolish
from generators.grundig import dump as dump_mod
from generators.grundig.catalog import FAMILY_ORDER, MODELS, get_model
from generators.grundig.engine import DEFAULT, GrundigInputError
from generators.grundig.guide import build_guide_html, step_lines
from generators.grundig.service import Analysis, GrundigService


class GrundigPage(QWidget):
    def __init__(self, i18n, theme: ThemeManager, settings=None, parent=None):
        super().__init__(parent)
        self.i18n = i18n
        self.theme = theme
        self.settings = settings
        self.service = GrundigService()
        self.dump: Optional[dump_mod.DumpImage] = None
        self.extra_message: Optional[Tuple[str, dict, str]] = None
        self._last_dir = ""
        self._filter_mode = "all"
        self._copy_timer = QTimer(self)
        self._copy_timer.setSingleShot(True)
        self._copy_timer.timeout.connect(self._restore_copy_text)
        self._dividers: List[QFrame] = []

        self._load_settings()
        self._build_ui()
        self._connect_signals()
        self.retranslate()
        self._rebuild_model_list()

    # ------------------------------------------------------------ settings

    def _load_settings(self) -> None:
        if self.settings is None:
            return
        try:
            model_id = int(self.settings.value("grundig/model", 0))
        except (TypeError, ValueError):
            model_id = 0
        if model_id in MODELS:
            self.service.select_model(model_id)

    def _save_settings(self) -> None:
        if self.settings is not None:
            self.settings.setValue("grundig/model", self.service.state.selected_model)

    # ------------------------------------------------------------------ UI

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(14)

        header = QHBoxLayout()
        header.setSpacing(12)
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        self.title_label = make_label("", "pageTitle")
        self.subtitle_label = make_label("", "pageSubtitle")
        title_box.addWidget(self.title_label)
        title_box.addWidget(self.subtitle_label)
        header.addLayout(title_box)
        header.addStretch()

        tab_frame = QFrame()
        tab_frame.setObjectName("Segment")
        tab_layout = QHBoxLayout(tab_frame)
        tab_layout.setContentsMargins(3, 3, 3, 3)
        tab_layout.setSpacing(2)
        self.tab_group = QButtonGroup(self)
        self.tab_group.setExclusive(True)
        self.tab_gen_btn = QPushButton()
        self.tab_guide_btn = QPushButton()
        for button in (self.tab_gen_btn, self.tab_guide_btn):
            button.setProperty("variant", "segment")
            button.setCheckable(True)
            tab_layout.addWidget(button)
        self.tab_gen_btn.setChecked(True)
        self.tab_group.addButton(self.tab_gen_btn, 0)
        self.tab_group.addButton(self.tab_guide_btn, 1)
        self.tab_group.idClicked.connect(self._switch_view)
        header.addWidget(tab_frame)
        root.addLayout(header)

        self.stack = QStackedWidget()
        root.addWidget(self.stack, 1)

        self.stack.addWidget(self._build_generator_view())
        self.stack.addWidget(self._build_guide_view())

    def _build_generator_view(self) -> QWidget:
        page = QWidget()
        layout = QHBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        # --- Left: model selector -------------------------------------
        models_card = Card(margins=(14, 14, 14, 14), spacing=10)
        models_card.setFixedWidth(288)
        header_row = QHBoxLayout()
        self.models_title_label = make_label("", "sectionTitle")
        self.models_count_label = make_label("", "small")
        header_row.addWidget(self.models_title_label)
        header_row.addStretch()
        header_row.addWidget(self.models_count_label)
        models_card.body.addLayout(header_row)

        self.search_edit = QLineEdit()
        self.search_edit.setClearButtonEnabled(True)
        models_card.body.addWidget(self.search_edit)

        filter_row = QHBoxLayout()
        filter_row.setSpacing(6)
        self.filter_group = QButtonGroup(self)
        self.filter_group.setExclusive(True)
        self.filter_buttons: List[QPushButton] = []
        for index in range(3):
            button = QPushButton()
            button.setProperty("variant", "chip")
            button.setCheckable(True)
            self.filter_group.addButton(button, index)
            self.filter_buttons.append(button)
            filter_row.addWidget(button)
        self.filter_buttons[0].setChecked(True)
        self.filter_group.idClicked.connect(self._on_filter_clicked)
        models_card.body.addLayout(filter_row)

        self.model_list = QListWidget()
        self.model_list.setSelectionMode(QListWidget.SingleSelection)
        self.model_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.model_list.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.model_list.setSpacing(0)
        models_card.body.addWidget(self.model_list, 1)
        layout.addWidget(models_card)

        # --- Right: scrollable workspace ------------------------------
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content = QWidget()
        workspace = QVBoxLayout(content)
        workspace.setContentsMargins(0, 0, 8, 4)
        workspace.setSpacing(14)
        scroll.setWidget(content)
        layout.addWidget(scroll, 1)

        workspace.addWidget(self._build_model_header())
        workspace.addWidget(self._build_bytes_card())
        workspace.addWidget(self._build_actions_card())
        self.banner = Banner()
        workspace.addWidget(self.banner)
        workspace.addWidget(self._build_result_card())
        workspace.addWidget(self._build_analysis_card())
        workspace.addStretch()
        return page

    def _build_model_header(self) -> Card:
        card = Card(margins=(18, 14, 18, 14), spacing=8)
        self.model_name_label = make_label("", "modelTitle")
        card.body.addWidget(self.model_name_label)

        badges = QHBoxLayout()
        badges.setSpacing(8)
        self.badge_range = make_label("", "badgeAccent")
        self.badge_eeprom = make_label("", "badge")
        self.badge_layout = make_label("", "badge")
        badges.addWidget(self.badge_range)
        badges.addWidget(self.badge_eeprom)
        badges.addWidget(self.badge_layout)
        badges.addStretch()
        card.body.addLayout(badges)

        self.hint_label = make_label("", "hint", wrap=True)
        card.body.addWidget(self.hint_label)
        return card

    def _build_bytes_card(self) -> Card:
        card = Card()
        head = QHBoxLayout()
        head.setSpacing(8)
        titles = QVBoxLayout()
        titles.setSpacing(2)
        self.bytes_title_label = make_label("", "sectionTitle")
        self.bytes_subtitle_label = make_label("", "muted")
        titles.addWidget(self.bytes_title_label)
        titles.addWidget(self.bytes_subtitle_label)
        head.addLayout(titles)
        head.addStretch()

        self.dump_apply_btn = QPushButton()
        self.dump_export_btn = QPushButton()
        self.dump_load_btn = QPushButton()
        for button in (self.dump_apply_btn, self.dump_export_btn, self.dump_load_btn):
            button.setProperty("variant", "secondary")
            head.addWidget(button)
        card.body.addLayout(head)

        self.dump_status_label = make_label("", "small")
        card.body.addWidget(self.dump_status_label)

        groups_row = QHBoxLayout()
        groups_row.setSpacing(10)
        self.byte_fields: Dict[int, ByteField] = {}
        field_groups = [
            ("key", 1, 2),
            ("control", 3, 4),
            ("safe", 5, 6),
            ("mirror", 7, 8),
        ]
        self.group_labels: Dict[str, QLabel] = {}
        for group_key, first, second in field_groups:
            group_widget = QWidget()
            group_layout = QVBoxLayout(group_widget)
            group_layout.setContentsMargins(0, 0, 0, 0)
            group_layout.setSpacing(5)
            label = make_label("", "cardTitle")
            self.group_labels[group_key] = label
            group_layout.addWidget(label)
            fields_row = QHBoxLayout()
            fields_row.setSpacing(6)
            for index in (first, second):
                field = ByteField(index, self.i18n, self.theme, readonly=index in (7, 8))
                self.byte_fields[index] = field
                fields_row.addWidget(field, 1)
            group_layout.addLayout(fields_row)
            groups_row.addWidget(group_widget, 1)
        card.body.addLayout(groups_row)
        return card

    def _build_actions_card(self) -> Card:
        card = Card(margins=(18, 14, 18, 14), spacing=10)
        self.actions_title_label = make_label("", "sectionTitle")
        card.body.addWidget(self.actions_title_label)

        row = QHBoxLayout()
        row.setSpacing(8)
        self.check_btn = QPushButton()
        self.check_btn.setProperty("variant", "primary")
        self.repair_btn = QPushButton()
        self.swap_btn = QPushButton()
        self.active_btn = QPushButton()
        self.clear_btn = QPushButton()
        self.repair_btn.setProperty("variant", "secondary")
        self.swap_btn.setProperty("variant", "secondary")
        self.active_btn.setProperty("variant", "secondary")
        self.clear_btn.setProperty("variant", "ghost")
        for button in (self.check_btn, self.repair_btn, self.swap_btn, self.active_btn, self.clear_btn):
            row.addWidget(button)
        row.addStretch()
        card.body.addLayout(row)

        fav_row = QHBoxLayout()
        fav_row.setSpacing(8)
        self.fav_label = make_label("", "muted")
        self.fav_edit = QLineEdit()
        self.fav_edit.setMaxLength(4)
        self.fav_edit.setFixedWidth(86)
        self.fav_edit.setAlignment(Qt.AlignCenter)
        self.fav_edit.setValidator(
            QRegularExpressionValidator(QRegularExpression(r"^[0-9]{0,4}$"), self.fav_edit)
        )
        self.calc_btn = QPushButton()
        self.calc_btn.setProperty("variant", "secondary")
        fav_row.addWidget(self.fav_label)
        fav_row.addWidget(self.fav_edit)
        fav_row.addWidget(self.calc_btn)
        fav_row.addStretch()
        card.body.addLayout(fav_row)
        return card

    def _add_vline(self, layout: QHBoxLayout) -> None:
        line = QFrame()
        line.setFixedWidth(1)
        line.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
        self._dividers.append(line)
        layout.addWidget(line)

    def _build_result_card(self) -> Card:
        card = Card(margins=(20, 14, 20, 14), spacing=8)
        row = QHBoxLayout()
        row.setSpacing(22)

        code_box = QVBoxLayout()
        code_box.setSpacing(0)
        self.code_label = make_label("", "resultLabel")
        code_box.addWidget(self.code_label)
        code_row = QHBoxLayout()
        code_row.setSpacing(8)
        self.code_value = make_label("----", "code")
        self.code_value.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.copy_btn = QPushButton()
        self.copy_btn.setProperty("variant", "ghost")
        code_row.addWidget(self.code_value)
        code_row.addWidget(self.copy_btn, 0, Qt.AlignBottom)
        code_box.addLayout(code_row)
        row.addLayout(code_box)

        self._add_vline(row)

        safe_box = QVBoxLayout()
        safe_box.setSpacing(2)
        self.safe_label = make_label("", "resultLabel")
        safe_box.addWidget(self.safe_label)
        safe_row = QHBoxLayout()
        safe_row.setSpacing(8)
        self.safe_minus_btn = QPushButton("−")
        self.safe_minus_btn.setProperty("variant", "step")
        self.safe_value = make_label("–", "resultValue")
        self.safe_plus_btn = QPushButton("+")
        self.safe_plus_btn.setProperty("variant", "step")
        safe_row.addWidget(self.safe_minus_btn)
        safe_row.addWidget(self.safe_value)
        safe_row.addWidget(self.safe_plus_btn)
        safe_box.addLayout(safe_row)
        row.addLayout(safe_box)

        or_box = QVBoxLayout()
        or_box.setSpacing(2)
        self.or_label = make_label("", "resultLabel")
        self.or_value = make_label("–", "resultSub")
        or_box.addWidget(self.or_label)
        or_box.addWidget(self.or_value)
        row.addLayout(or_box)

        row.addStretch()
        self._add_vline(row)

        state_box = QVBoxLayout()
        state_box.setSpacing(4)
        self.state_label = make_label("", "resultLabel")
        self.state_badge = make_label("", "bigState")
        self.state_badge.setAlignment(Qt.AlignCenter)
        state_box.addWidget(self.state_label)
        state_box.addWidget(self.state_badge)
        state_box.addStretch()
        row.addLayout(state_box)
        card.body.addLayout(row)
        return card

    def _build_analysis_card(self) -> Card:
        card = Card()
        self.analysis_title_label = make_label("", "sectionTitle")
        self.analysis_subtitle_label = make_label("", "muted")
        card.body.addWidget(self.analysis_title_label)
        card.body.addWidget(self.analysis_subtitle_label)

        self.analysis_placeholder = make_label("", "muted", wrap=True)
        card.body.addWidget(self.analysis_placeholder)

        self.analysis_content = QWidget()
        content_layout = QHBoxLayout(self.analysis_content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(18)

        notes_col = QVBoxLayout()
        notes_col.setSpacing(6)
        self.notes_title = make_label("", "cardTitle")
        self.notes_label = make_label("", "analysisText", wrap=True)
        self.notes_label.setTextFormat(Qt.RichText)
        self.notes_label.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        notes_col.addWidget(self.notes_title)
        notes_col.addWidget(self.notes_label, 1)
        content_layout.addLayout(notes_col, 1)

        steps_col = QVBoxLayout()
        steps_col.setSpacing(6)
        self.steps_title = make_label("", "cardTitle")
        self.steps_label = make_label("", "formula", wrap=True)
        self.steps_label.setTextFormat(Qt.RichText)
        self.steps_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        steps_col.addWidget(self.steps_title)
        steps_col.addWidget(self.steps_label)
        steps_col.addStretch()
        content_layout.addLayout(steps_col, 1)

        card.body.addWidget(self.analysis_content)
        return card

    def _build_guide_view(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        self.guide_view = QTextBrowser()
        self.guide_view.setOpenExternalLinks(False)
        self.guide_view.setFrameShape(QFrame.NoFrame)
        layout.addWidget(self.guide_view)
        return page

    # ------------------------------------------------------------- signals

    def _connect_signals(self) -> None:
        self.search_edit.textChanged.connect(self._on_search_changed)
        self.model_list.currentItemChanged.connect(self._on_current_item_changed)
        for index, field in self.byte_fields.items():
            field.text_changed.connect(self._on_byte_edited)
        self.fav_edit.textEdited.connect(lambda text: self.service.set_favourite(text))
        self.check_btn.clicked.connect(lambda: self._run(self.service.check_dump))
        self.repair_btn.clicked.connect(lambda: self._run(self.service.repair_dump))
        self.swap_btn.clicked.connect(lambda: self._run(self.service.swap))
        self.active_btn.clicked.connect(lambda: self._run(self.service.toggle_active))
        self.clear_btn.clicked.connect(self._on_clear)
        self.calc_btn.clicked.connect(
            lambda: self._run(lambda: self.service.calc_favourite(self.fav_edit.text()))
        )
        self.copy_btn.clicked.connect(self._on_copy_code)
        self.safe_minus_btn.clicked.connect(lambda: self._on_safe_step(-1))
        self.safe_plus_btn.clicked.connect(lambda: self._on_safe_step(1))
        self.dump_load_btn.clicked.connect(self._on_load_dump_clicked)
        self.dump_apply_btn.clicked.connect(self._on_apply_dump_clicked)
        self.dump_export_btn.clicked.connect(self._on_export_dump_clicked)
        self.i18n.language_changed.connect(self.retranslate)
        self.theme.changed.connect(self.apply_theme)

    # ------------------------------------------------------- model selector

    def _rebuild_model_list(self) -> None:
        self.model_list.blockSignals(True)
        self.model_list.clear()

        search = self.search_edit.text().strip().lower()
        selected_item: Optional[QListWidgetItem] = None
        shown = 0

        grouped: Dict[str, List[int]] = {}
        for model_id, model in MODELS.items():
            if self._filter_mode == "0" and model.mode != 0:
                continue
            if self._filter_mode == "1" and model.mode != 1:
                continue
            if search:
                haystack = " ".join(
                    [model.name, model.eeprom, model.range_label, model.layout, str(model.id)]
                ).lower()
                if search not in haystack:
                    continue
            grouped.setdefault(model.family, []).append(model_id)

        families = [f for f in FAMILY_ORDER if f in grouped]
        families += sorted(f for f in grouped if f not in FAMILY_ORDER)

        for family in families:
            header_item = QListWidgetItem()
            header_item.setFlags(Qt.NoItemFlags)
            header_item.setSizeHint(QSize(0, 26))
            header_widget = QWidget()
            header_layout = QVBoxLayout(header_widget)
            header_layout.setContentsMargins(0, 0, 0, 0)
            header_label = make_label(family, "familyHeader")
            header_layout.addWidget(header_label)
            self.model_list.addItem(header_item)
            self.model_list.setItemWidget(header_item, header_widget)

            for model_id in grouped[family]:
                model = get_model(model_id)
                shown += 1
                item = QListWidgetItem()
                item.setData(Qt.UserRole, model_id)
                item.setSizeHint(QSize(0, 46))
                row_widget = QWidget()
                row_widget.setAttribute(Qt.WA_TranslucentBackground, True)
                row_layout = QVBoxLayout(row_widget)
                row_layout.setContentsMargins(8, 4, 8, 4)
                row_layout.setSpacing(0)
                name = make_label(model.name, "modelName")
                sub = make_label(f"{model.eeprom}  ·  {model.range_label}", "modelSub")
                row_layout.addWidget(name)
                row_layout.addWidget(sub)
                self.model_list.addItem(item)
                self.model_list.setItemWidget(item, row_widget)
                if model_id == self.service.state.selected_model:
                    selected_item = item

        if not families:
            empty_item = QListWidgetItem()
            empty_item.setFlags(Qt.NoItemFlags)
            empty_item.setSizeHint(QSize(0, 40))
            empty_widget = QWidget()
            empty_layout = QVBoxLayout(empty_widget)
            empty_layout.setContentsMargins(0, 0, 0, 0)
            self._empty_label = make_label("", "muted")
            self._empty_label.setAlignment(Qt.AlignCenter)
            empty_layout.addWidget(self._empty_label)
            self.model_list.addItem(empty_item)
            self.model_list.setItemWidget(empty_item, empty_widget)

        if selected_item is not None:
            self.model_list.setCurrentItem(selected_item)
        self.model_list.blockSignals(False)
        self.models_count_label.setText(
            self.i18n.t("models.count", shown=shown, total=len(MODELS))
        )
        if hasattr(self, "_empty_label") and not families:
            self._empty_label.setText(self.i18n.t("models.empty"))

    def _on_search_changed(self, text: str) -> None:
        self._rebuild_model_list()

    def _on_filter_clicked(self, index: int) -> None:
        self._filter_mode = {0: "all", 1: "0", 2: "1"}.get(index, "all")
        self._rebuild_model_list()

    def _on_current_item_changed(self, current: Optional[QListWidgetItem], _previous) -> None:
        if current is None:
            return
        model_id = current.data(Qt.UserRole)
        if model_id is None:
            return
        if model_id != self.service.state.selected_model:
            self.service.select_model(int(model_id))
            self.service.state.reset_results()
            self.extra_message = None
            self._save_settings()
            self.refresh()

    # ---------------------------------------------------------- field edits

    def _on_byte_edited(self, index: int, text: str) -> None:
        clean = "".join(ch for ch in text if ch in "0123456789abcdefABCDEF")[:2]
        self.service.set_field(index, clean)
        if clean != text:
            self.byte_fields[index].set_value(clean)
        if index in (5, 6):
            self.byte_fields[7].set_value(self.service.state.fields[7])
            self.byte_fields[8].set_value(self.service.state.fields[8])

    def _on_clear(self) -> None:
        self.extra_message = None
        self.service.clear_form()
        self.refresh()

    def _run(self, action) -> None:
        self.extra_message = None
        try:
            action()
        except GrundigInputError:
            self.extra_message = ("notice.input_error", {}, "error")
        self.refresh()

    def _on_safe_step(self, delta: int) -> None:
        safe = self.service.state.fields.get(10, "")
        if not safe.isdigit():
            return
        value = int(safe)
        if value < 1 or value > 9:
            return
        new_value = value + delta
        if new_value < 1 or new_value > 9:
            return
        self._run(lambda: self.service.step_safe(new_value))

    def _on_copy_code(self) -> None:
        code = self.service.state.fields.get(9, "")
        if not code:
            return
        QGuiApplication.clipboard().setText(code)
        self.copy_btn.setText(self.i18n.t("result.copied"))
        self._copy_timer.start(1400)

    def _restore_copy_text(self) -> None:
        self.copy_btn.setText(self.i18n.t("result.copy"))

    # ---------------------------------------------------------------- dumps

    def _on_load_dump_clicked(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, self.i18n.t("dump.open_title"), self._last_dir, self.i18n.t("dump.open_filter")
        )
        if path:
            self.load_dump(path)

    def load_dump(self, path: str) -> bool:
        self.extra_message = None
        try:
            image = dump_mod.load_dump(path)
        except dump_mod.DumpError as exc:
            self.extra_message = (exc.key, exc.params, "error")
            self.refresh()
            return False
        self.dump = image
        self._last_dir = str(Path(path).parent)
        self._apply_current_dump()
        self.refresh()
        return True

    def _apply_current_dump(self) -> None:
        if self.dump is None:
            return
        result = self.service.extract_from_dump(self.dump)
        count = len(result.applied)
        if result.missing:
            self.extra_message = (
                "dump.applied_missing",
                {"count": count, "missing": ", ".join(result.missing)},
                "warn",
            )
        else:
            self.extra_message = ("dump.applied", {"count": count}, "ok")
        state = self.service.state
        if all(len(state.fields.get(i, "")) == 2 for i in range(1, 7)):
            self.service.check_dump()

    def _on_apply_dump_clicked(self) -> None:
        if self.dump is None:
            return
        self.extra_message = None
        self._apply_current_dump()
        self.refresh()

    def _on_export_dump_clicked(self) -> None:
        if self.dump is None:
            return
        base_dir = Path(self._last_dir) if self._last_dir else Path("")
        suggested = str(base_dir / Path(self.dump.source_name).with_suffix(".bin").name)
        filters = ";;".join(
            [self.i18n.t("dump.save_bin_filter"), self.i18n.t("dump.save_txt_filter")]
        )
        path, selected = QFileDialog.getSaveFileName(
            self, self.i18n.t("dump.save_title"), suggested, filters
        )
        if not path:
            return
        fmt = "hexdump" if (path.lower().endswith(".txt") or "txt" in selected.lower()) else "bin"
        self.export_dump(path, fmt)

    def export_dump(self, path: str, fmt: str = "bin") -> bool:
        self.extra_message = None
        if self.dump is None:
            return False
        values, _invalid = self.service.patch_values()
        if not values:
            self.extra_message = ("dump.no_data", {}, "error")
            self.refresh()
            return False
        try:
            if fmt == "hexdump":
                dump_mod.save_hexdump(path, self.dump, values)
            else:
                dump_mod.save_binary(path, self.dump, values)
        except OSError as exc:
            self.extra_message = ("dump.write_error", {"error": str(exc)}, "error")
            self.refresh()
            return False
        self._last_dir = str(Path(path).parent)
        self.extra_message = ("dump.exported", {"path": path}, "ok")
        self.refresh()
        return True

    # --------------------------------------------------------------- views

    def _switch_view(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        if index == 1:
            self._refresh_guide()

    def _refresh_guide(self) -> None:
        self.guide_view.setHtml(build_guide_html(self.i18n, self.theme))

    # ---------------------------------------------------------- translation

    def retranslate(self) -> None:
        t = self.i18n.t
        self.title_label.setText(t("grundig.title"))
        self.subtitle_label.setText(t("grundig.subtitle"))
        self.tab_gen_btn.setText(t("tab.generator"))
        self.tab_guide_btn.setText(t("tab.guide"))

        self.models_title_label.setText(t("models.title"))
        self.search_edit.setPlaceholderText(t("models.search_placeholder"))
        self.filter_buttons[0].setText(t("models.filter_all"))
        self.filter_buttons[1].setText(t("models.filter_mode0"))
        self.filter_buttons[2].setText(t("models.filter_mode1"))

        self.bytes_title_label.setText(t("bytes.title"))
        self.bytes_subtitle_label.setText(t("bytes.subtitle"))
        group_texts = {
            "key": ("group.key", "group.key_tip"),
            "control": ("group.control", "group.control_tip"),
            "safe": ("group.safe", "group.safe_tip"),
            "mirror": ("group.mirror", "group.mirror_tip"),
        }
        for key, (title_key, tip_key) in group_texts.items():
            label = self.group_labels[key]
            label.setText(t(title_key))
            label.setToolTip(t(tip_key))
        for field in self.byte_fields.values():
            field._apply_style()

        self.dump_load_btn.setText(t("dump.load"))
        self.dump_apply_btn.setText(t("dump.apply"))
        self.dump_export_btn.setText(t("dump.export"))

        self.actions_title_label.setText(t("actions.title"))
        self.check_btn.setText(t("action.check"))
        self.repair_btn.setText(t("action.repair"))
        self.swap_btn.setText(t("action.swap"))
        self.clear_btn.setText(t("action.clear"))
        self.calc_btn.setText(t("action.calc"))
        self.fav_label.setText(t("action.favourite_label"))
        self.fav_edit.setPlaceholderText(t("action.favourite_placeholder"))
        self.check_btn.setToolTip(t("action.check_tip"))
        self.repair_btn.setToolTip(t("action.repair_tip"))
        self.swap_btn.setToolTip(t("action.swap_tip"))
        self.clear_btn.setToolTip(t("action.clear_tip"))
        self.active_btn.setToolTip(t("action.active_tip"))
        self.calc_btn.setToolTip(t("action.calc_tip"))
        self.fav_edit.setToolTip(t("action.favourite_tip"))

        self.code_label.setText(t("result.code_label"))
        self.safe_label.setText(t("result.safe_label"))
        self.or_label.setText(t("result.or_label"))
        self.state_label.setText(t("result.state_label"))
        self.safe_minus_btn.setToolTip(t("result.safe_minus_tip"))
        self.safe_plus_btn.setToolTip(t("result.safe_plus_tip"))
        self.copy_btn.setToolTip(t("result.copy_tip"))
        if not self._copy_timer.isActive():
            self.copy_btn.setText(t("result.copy"))

        self.analysis_title_label.setText(t("analysis.title"))
        self.analysis_subtitle_label.setText(t("analysis.subtitle"))
        self.analysis_placeholder.setText(t("analysis.placeholder"))
        self.notes_title.setText(t("analysis.bytes_title"))
        self.steps_title.setText(t("analysis.steps_title"))

        self._rebuild_model_list()
        self._refresh_guide()
        self.refresh()

    # -------------------------------------------------------------- refresh

    def _refresh_model_header(self) -> None:
        t = self.i18n.t
        model = self.service.model
        self.model_name_label.setText(model.name)
        self.badge_range.setText(model.range_label)
        self.badge_eeprom.setText(f"{t('model.eeprom_label')} · {model.eeprom}")
        self.badge_layout.setText(f"{t('model.layout_label')} {model.layout}")
        self.badge_layout.setToolTip(" · ".join(model.addresses))
        if model.hint_addresses:
            self.hint_label.setText(t("model.hint", addresses=model.hint_addresses))
            self.hint_label.show()
        else:
            self.hint_label.hide()
        self.swap_btn.setVisible(model.uses_93c46)

    def _refresh_fields(self, analysis: Analysis) -> None:
        state = self.service.state
        addresses = self.service.model.addresses
        for index in range(1, 9):
            field = self.byte_fields[index]
            field.set_address(addresses[index - 1])
            field.set_value(state.fields.get(index, ""))
            note = analysis.notes.get(index)
            note_text = self.i18n.t(note.key, **note.params) if note is not None else ""
            field.set_status(state.colors.get(index, DEFAULT), note_text)

    def _refresh_result(self, analysis: Analysis) -> None:
        t = self.i18n.t
        state = self.service.state
        code = state.fields.get(9, "")
        self.code_value.setText(code if code else "----")
        self.code_value.setProperty("empty", "false" if code else "true")
        repolish(self.code_value)
        self.copy_btn.setEnabled(bool(code))

        safe = state.fields.get(10, "")
        self.safe_value.setText(safe if safe else "–")
        timer = state.fields.get(12, "")
        self.or_value.setText(timer if timer else "–")

        valid_safe = safe.isdigit() and 1 <= int(safe) <= 9
        self.safe_minus_btn.setEnabled(valid_safe and int(safe) > 1)
        self.safe_plus_btn.setEnabled(valid_safe and int(safe) < 9)

        colors = self.theme.palette()
        if analysis.code_state == "active":
            text, fg, bg = t("state.active"), colors["green"], colors["green_bg"]
        elif analysis.code_state == "inactive":
            text, fg, bg = t("state.inactive"), colors["yellow"], colors["yellow_bg"]
        else:
            text, fg, bg = t("state.unknown"), colors["muted"], colors["card2"]
        self.state_badge.setText(text)
        self.state_badge.setStyleSheet(
            f"color: {fg}; background: {bg}; border: 1px solid {fg}; "
            f"border-radius: 9px; padding: 6px 12px; font-size: 15px; font-weight: 800;"
        )

        self.active_btn.setEnabled(analysis.toggle_enabled)
        if analysis.code_state == "active":
            self.active_btn.setText(t("action.active_active"))
        elif analysis.code_state == "inactive":
            self.active_btn.setText(t("action.active_inactive"))
        else:
            self.active_btn.setText(t("action.active_unknown"))
        if self.fav_edit.text() != state.fields.get(11, ""):
            self.fav_edit.blockSignals(True)
            self.fav_edit.setText(state.fields.get(11, ""))
            self.fav_edit.blockSignals(False)

    def _refresh_banner(self) -> None:
        notice_levels = {
            "notice.check_incomplete": "info",
            "notice.repair_need_bytes": "warn",
            "notice.favourite_short": "warn",
            "notice.favourite_out_of_range": "warn",
            "notice.favourite_impossible": "error",
            "notice.input_error": "error",
        }
        if self.extra_message is not None:
            key, params, level = self.extra_message
            self.banner.show_text(self.i18n.t(key, **params), level)
            return
        notice = self.service.notice
        if notice is not None:
            level = notice_levels.get(notice.key, "info")
            self.banner.show_text(self.i18n.t(notice.key, **notice.params), level)
            return
        self.banner.clear_message()

    def _refresh_analysis(self, analysis: Analysis) -> None:
        if not analysis.has_results:
            self.analysis_content.hide()
            self.analysis_placeholder.show()
            return
        self.analysis_placeholder.hide()
        self.analysis_content.show()

        c = self.theme.palette()
        t = self.i18n.t
        level_styles = {
            "ok": (c["green"], "✓"),
            "warn": (c["yellow"], "!"),
            "bad": (c["red"], "✕"),
        }
        lines: List[str] = []
        for index in range(1, 9):
            note = analysis.notes.get(index)
            if note is None:
                continue
            color, icon = level_styles.get(note.level, (c["muted"], "•"))
            text = html.escape(t(note.key, **note.params))
            lines.append(
                f"<span style='color:{color}; font-weight:800;'>{icon}</span> "
                f"<b>E{index}</b> — {text}"
            )
        if lines:
            self.notes_label.setText("<br>".join(lines))
        else:
            self.notes_label.setText("—")

        if analysis.steps:
            step_text = "<br>".join(
                html.escape(line).replace("  ", "&nbsp;&nbsp;")
                for line in step_lines(self.i18n, analysis.steps)
            )
            self.steps_label.setText(step_text)
            self.steps_title.show()
            self.steps_label.show()
        else:
            self.steps_title.hide()
            self.steps_label.hide()

    def _refresh_dump_ui(self) -> None:
        t = self.i18n.t
        if self.dump is None:
            self.dump_status_label.setText(t("dump.none"))
        else:
            self.dump_status_label.setText(
                t("dump.loaded", name=self.dump.source_name, size=self.dump.size)
            )
        self.dump_apply_btn.setEnabled(self.dump is not None)
        self.dump_export_btn.setEnabled(self.dump is not None)

    def apply_theme(self) -> None:
        c = self.theme.palette()
        for line in self._dividers:
            line.setStyleSheet(f"background: {c['border']}; border: none;")
        self._refresh_guide()
        self.refresh()

    def refresh(self) -> None:
        analysis = self.service.analysis()
        self._refresh_model_header()
        self._refresh_fields(analysis)
        self._refresh_result(analysis)
        self._refresh_banner()
        self._refresh_analysis(analysis)
        self._refresh_dump_ui()
