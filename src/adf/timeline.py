"""Desktop navigation over verified sample positions and observed timed events."""

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QComboBox, QSpinBox, QWidget

from .widgets import button, label, layout


class Tracks(QWidget):
    moved = Signal(int)
    kinds = ("image", "subtitle", "speech")
    colors = ("#00cc80", "#30c4cf", "#bc87ff")
    margin = 86

    def __init__(self):
        super().__init__()
        self.events = []
        self.duration = 1
        self.position = 0
        self.truncated = None
        self.setFixedHeight(68)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName("Frame samples, captions and speech")
        self.setToolTip(
            "Click or drag to inspect a time. Orange marks rejected or blocked evidence."
        )

    def paintEvent(self, event):
        p = QPainter(self)
        width = max(1, self.width() - self.margin - 2)

        def x(ms):
            return self.margin + max(0, min(width, width * ms / self.duration))

        for i, name in enumerate(("Frames", "Captions", "Speech")):
            p.setPen(self.palette().windowText().color())
            p.drawText(4, 16 + 22 * i, name)
            p.fillRect(self.margin, 4 + 22 * i, width, 15, QColor("#25463f"))
        if self.truncated is not None:
            p.fillRect(
                QRectF(x(self.truncated), 4, x(self.duration) - x(self.truncated), 15),
                QColor("#673f26"),
            )
        for e in self.events:
            if e["kind"] not in self.kinds:
                continue
            row = self.kinds.index(e["kind"])
            a = x(e["start_ms"])
            b = x(e["end_ms"] or e["start_ms"])
            caution = e["state"] in ("rejected", "blocked")
            color = "#ffad70" if caution else self.colors[row]
            p.fillRect(
                QRectF(a, (14 if caution else 6) + row * 22, max(3, b - a), 4 if caution else 8),
                QColor(color),
            )
        p.setPen(QColor("#fbef75"))
        pos = round(x(self.position))
        p.drawLine(pos, 0, pos, self.height())
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.move_to(event.position().x())

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            self.move_to(event.position().x())

    def move_to(self, x):
        ratio = (x - self.margin) / max(1, self.width() - self.margin - 2)
        self.moved.emit(min(self.duration - 1, max(0, round(ratio * self.duration))))


class Timeline(QWidget):
    changed = Signal()

    def __init__(self):
        super().__init__()
        box = layout(self, space=4)
        head = layout(horizontal=True)
        self.plots = Tracks()
        self.time = QSpinBox()
        self.time.setSuffix(" ms")
        self.time.setSingleStep(100)
        self.time.setAccessibleName("Review timestamp in milliseconds")
        self.time.setKeyboardTracking(False)
        self.track = QComboBox()
        self.track.setAccessibleName("Region track")
        self.scope = button("At cursor", self.changed.emit)
        self.scope.setCheckable(True)
        self.description = label("", "muted")
        head.addWidget(label("Evidence timeline", "heading"))
        head.addWidget(self.description, 1)
        head.addWidget(self.track)
        head.addWidget(self.time)
        head.addWidget(self.scope)
        box.addLayout(head)
        box.addWidget(self.plots)
        self.time.valueChanged.connect(self.seek)
        self.track.currentIndexChanged.connect(lambda _: self.changed.emit())
        self.plots.moved.connect(self.seek)

    def bind(self, index: dict, reset=False):
        events = index["events"]
        duration = index["duration_ms"] or max(
            (e["end_ms"] or e["start_ms"] + 1 for e in events), default=1
        )
        duration = min(2**31 - 1, max(1, duration))
        self.plots.duration = duration
        self.plots.truncated = index["truncated_ms"]
        self.plots.events = events
        self.time.blockSignals(True)
        self.time.setRange(0, duration - 1)
        if reset:
            self.time.setValue(0)
            self.scope.setChecked(False)
        self.time.blockSignals(False)
        self.plots.position = self.time.value()
        old = self.track.currentData()
        self.track.blockSignals(True)
        self.track.clear()
        self.track.addItem("All evidence", None)
        for number in sorted({e["track"] for e in events if e["track"] is not None}):
            self.track.addItem(f"Region {number}", number)
        if not reset and old is not None:
            self.track.setCurrentIndex(max(0, self.track.findData(old)))
        self.track.blockSignals(False)
        self.description.setText(
            f"{duration / 1000:.2f} s   /   {len(events):,} events   •   Click to seek"
        )
        self.plots.update()

    def seek(self, ms):
        self.scope.setChecked(True)
        self.highlight(ms)
        self.changed.emit()

    def highlight(self, ms):
        self.time.blockSignals(True)
        self.time.setValue(ms)
        self.time.blockSignals(False)
        self.plots.position = self.time.value()
        self.plots.update()

    def filters(self):
        return {
            "at_ms": self.time.value() if self.scope.isChecked() else None,
            "track": self.track.currentData(),
        }
