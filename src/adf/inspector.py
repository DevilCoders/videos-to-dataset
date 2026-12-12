"""Linked raw and clean record inspector, pixel evidence and review actions."""

import json
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QInputDialog,
    QMessageBox,
    QPlainTextEdit,
    QSizePolicy,
    QTabWidget,
    QWidget,
)

from .store import Project
from .widgets import GREEN, button, label, layout, panel


def describe_location(row: dict) -> str:
    loc = row["locator"]
    parts = [row["method"].upper()]
    if row["confidence"] is not None:
        parts.append(f"{row['confidence']:.0%} confidence")
    if "start_ms" in loc:
        parts.append(f"{loc['start_ms'] / 1000:.3f} s")
    if "track" in loc:
        parts.append(f"Region {loc['track']}")
    if "audio_track" in loc:
        parts.append(f"Audio {loc['audio_track']}")
    if "page" in loc:
        parts.append(f"Page {loc['page']}")
    if "pdf_image" in loc:
        parts.append(f"Image {loc['pdf_image']}")
    if len(parts) == 1:
        parts.append(json.dumps(loc, ensure_ascii=False)[:60])
    return "   ·   ".join(parts)


class CropMap(QWidget):
    """Original pixel placement of the selected observation without decoding the source."""

    def __init__(self):
        super().__init__()
        self.loc: dict = {}
        self.setFixedHeight(58)

    def bind(self, loc):
        self.loc = loc
        self.setVisible("crop" in loc and "frame_pixels" in loc)
        self.update()

    def paintEvent(self, event):
        if not self.loc:
            return
        w, h = self.loc["frame_pixels"]
        x, y, right, bottom = self.loc["crop"]
        scale = min(self.width() * 0.5 / w, 54 / h)
        painter = QPainter(self)
        painter.fillRect(1, 1, round(w * scale), round(h * scale), QColor("#1a423a"))
        painter.fillRect(
            1 + round(x * scale),
            1 + round(y * scale),
            max(2, round((right - x) * scale)),
            max(2, round((bottom - y) * scale)),
            QColor(GREEN),
        )
        start = round(w * scale) + 10
        painter.setPen(self.palette().windowText().color())
        painter.drawText(start, 19, f"Frame {self.loc['frame']}")
        painter.drawText(start, 41, f"{right - x} × {bottom - y} px")
        painter.end()


class Inspector(QWidget):
    changed = Signal()

    def __init__(self, project: Project):
        super().__init__()
        self.project = project
        self.record: dict | None = None
        self.image = QPixmap()
        outer = layout(self, space=5)
        header = layout(horizontal=True)
        self.title = label("Evidence inspector", "heading")
        self.title.setMinimumWidth(100)
        self.title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        header.addWidget(self.title, 1)
        self.boxes = QCheckBox("OCR boxes")
        self.boxes.setChecked(True)
        self.boxes.toggled.connect(self.draw)
        header.addWidget(self.boxes)
        self.review_buttons = []
        for title, action, ico in [
            ("Tag", self.tag, "tag-multiple-outline"),
            ("Reset", lambda: self.decide("pending"), "refresh"),
            ("Reject", lambda: self.decide("rejected"), "close"),
            ("Approve", lambda: self.decide("approved"), "check"),
        ]:
            btn = button(title, action, ico, "primary" if title == "Approve" else "")
            self.review_buttons.append(btn)
            header.addWidget(btn)
        restore = button("Cleanup", self.cleanup, "tune-variant")
        self.review_buttons.append(restore)
        header.insertWidget(2, restore)
        outer.addLayout(header)
        panes = layout(horizontal=True)
        outer.addLayout(panes, 1)
        self.pages = QTabWidget()
        self.pages.setDocumentMode(True)

        def editor(name):
            view = QPlainTextEdit()
            view.setReadOnly(True)
            view.setAccessibleName(name)
            return view

        self.raw = editor("Original extraction")
        self.metadata = editor("Provenance and audit")
        self.preview = label("")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.pages.addTab(self.raw, "Raw evidence")
        self.pages.addTab(self.preview, "Preview")
        self.pages.addTab(self.metadata, "Provenance")
        panes.addWidget(self.pages, 4)
        right = layout(space=5)
        right.addWidget(label("Clean payload", "heading"))
        self.clean = editor("Clean payload")
        self.clean.setStyleSheet("color:#00eb88")
        right.addWidget(self.clean, 1)
        panes.addLayout(right, 4)
        box, info = panel("Record intelligence", 10)
        self.state = label("", "accent")
        self.where = label("", "muted")
        self.labels = label("")
        self.issues = label("", "muted")
        for field in [self.state, self.where, self.labels, self.issues]:
            field.setWordWrap(True)
            field.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            info.addWidget(field)
        self.crop_map = CropMap()
        info.addWidget(self.crop_map)
        info.addStretch()
        panes.addWidget(box, 3)
        self.load(None)

    def load(self, record):
        self.record = self.project.detail(record) if record is not None else None
        r = self.record
        for b in self.review_buttons:
            b.setEnabled(bool(r and r["state"] != "blocked"))
        self.title.setText(f"#{record}   {Path(r['path']).name}" if r else "Evidence inspector")
        self.raw.setPlainText(r["raw"] if r else "")
        self.raw.setPlaceholderText("Select a record to inspect its evidence.")
        self.clean.setPlainText(r["clean"] if r else "")
        self.metadata.setPlainText(
            json.dumps(
                {k: v for k, v in r.items() if k not in ("raw", "clean")},
                ensure_ascii=False,
                indent=2,
            )
            if r
            else ""
        )
        self.state.setText(
            f"{r['state'].upper()}    /    {r['quality']} quality" if r else "No selection"
        )
        self.where.setText(describe_location(r) if r else "")
        self.crop_map.bind(r["locator"] if r else {})
        self.labels.setText("   ·   ".join(r["labels"])[:70] if r else "")
        self.issues.setText(
            ("   /   ".join(["Rights " + r["rights"], *r["reasons"]]))[:80] if r else ""
        )
        self.image = QPixmap()
        if r:
            blob = self.project.db.execute(
                "SELECT bytes FROM previews WHERE record=?", (record,)
            ).fetchone()
            if blob:
                self.image.loadFromData(blob[0], "JPEG")
        visual = not self.image.isNull()
        self.pages.setTabEnabled(1, visual)
        self.pages.setCurrentIndex(1 if visual else 0)
        self.boxes.setVisible(visual and r is not None and bool(r["boxes"]))
        self.draw()

    def draw(self):
        if self.image.isNull() or self.record is None:
            self.preview.clear()
            return
        pix = self.image.copy()
        if self.boxes.isChecked():
            painter = QPainter(pix)
            w, h = self.record["locator"]["pixels"]
            painter.scale(pix.width() / w, pix.height() / h)
            for x, y, width, height, conf in self.record["boxes"]:
                painter.setPen(QPen(QColor(GREEN if conf >= 80 else "#ffac74"), 0))
                painter.drawRect(x, y, width, height)
            painter.end()
        if self.preview.width() > 0 and self.preview.height() > 0:
            self.preview.setPixmap(
                pix.scaled(
                    self.preview.size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.draw()

    def decide(self, state):
        row = self.record
        if row is None:
            return
        if (
            state == "approved"
            and QMessageBox.question(
                self,
                "Review for release",
                "Have you verified accuracy, privacy and suitability for unrestricted training?\n"
                "Source training rights must also be granted separately.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        self.project.decide(row["id"], state, expected=row["hash"])
        self.changed.emit()

    def cleanup(self):
        row = self.record
        if row is None:
            return
        mode, ok = QInputDialog.getItem(
            self,
            "Cleanup",
            "Reset review and use this version:",
            ["verbatim", "balanced"],
            0,
            False,
        )
        if ok:
            self.project.cleanup(row["id"], mode)
            self.changed.emit()

    def tag(self):
        row = self.record
        if row is None:
            return
        value, ok = QInputDialog.getText(
            self, "Knowledge label", "Label or path (for example science/math)"
        )
        if ok and value.strip():
            self.project.label(row["id"], value)
            self.changed.emit()
