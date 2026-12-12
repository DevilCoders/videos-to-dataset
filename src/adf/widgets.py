"""Presentation-only widgets. All displayed series come from project queries."""

import html
import math
from pathlib import Path

import qtawesome
from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

GREEN = "#00ed82"
INK = "#03100e"
ACCENTS = [GREEN, "#00bf85", "#29decc", "#19a276", "#148978", "#3a716a"]
LIGHT = False


def theme(light):
    global LIGHT
    LIGHT = light
    base, panel, well, edge, fg, muted, hover, accent = (
        ("#eff5f3", "#ffffff", "#f6faf8", "#c7ddd5", "#08211c", "#46645a", "#dff7e9", "#00734e")
        if light
        else ("#040d0c", "#091917", "#061311", "#173a32", "#ebf6f2", "#9fbcb4", "#103128", GREEN)
    )
    return f"""
    QWidget {{font: 13px "Inter","Segoe UI","Noto Sans"; color:{fg}; background:transparent}}
    QMainWindow,QDialog,QMenu,QComboBox QAbstractItemView,QToolTip {{background:{base};color:{fg}}}
    #side,QStatusBar,QMenuBar {{background:{well};border:0;border-right:1px solid {edge}}}
    #panel,QPlainTextEdit,QComboBox,QSpinBox,QLineEdit,QMenu,QToolTip {{
        background:{panel};border:1px solid {edge};border-radius:6px;}}
    QLabel#heading {{font-size:14px;font-weight:650}}
    QLabel#brand {{font-size:18px;font-weight:800;line-height:1}}
    QLabel#count {{font-size:24px;font-weight:700}}
    QLabel#muted {{color:{muted};font-size:12px}}
    QLabel#accent {{color:{accent};font-weight:600}}
    QLabel#section {{color:{muted};font-size:10px;font-weight:700;letter-spacing:1.6px}}
    QMenuBar::item {{padding:5px 10px}}
    QMenu::item {{padding:7px 28px}}
    QPushButton {{text-align:center;background:{panel};border:1px solid {edge};
                 border-radius:5px;padding:7px 10px;font-weight:500}}
    QPushButton#nav {{text-align:left;background:transparent;border-color:transparent;padding:8px 11px}}
    QPushButton:disabled {{color:{muted};background:{well}}}
    QPushButton#nav:hover,QPushButton:hover,QMenuBar::item:selected,QMenu::item:selected {{background:{hover}}}
    QPushButton#primary,QPushButton:checked,QPushButton#nav:checked {{
        background:{GREEN};color:{INK};border-color:{GREEN};font-weight:500}}
    QPushButton#primary:hover,QPushButton:checked:hover {{background:#40f79e}}
    QPlainTextEdit,QLineEdit,QComboBox,QSpinBox {{padding:6px;selection-background-color:#157551}}
    QPlainTextEdit {{font:13px "DejaVu Sans Mono","Consolas";background:{well}}}
    QPushButton:focus,QLineEdit:focus,QTableWidget:focus,QComboBox:focus {{border:1px solid {accent}}}
    QTableWidget {{border:none;outline:0;background:{panel};alternate-background-color:{well};
        selection-background-color:{hover};selection-color:{fg};gridline-color:{edge}}}
    QTableWidget::item {{padding:2px 6px;border-bottom:1px solid {edge}}}
    QTableWidget::item:selected {{color:{accent}}}
    QHeaderView::section {{background:{well};color:{muted};border:0;
        border-bottom:1px solid {edge};padding:6px;font-weight:600;font-size:12px;text-align:left}}
    QProgressBar {{border:0;border-radius:4px;background:{hover};max-height:7px}}
    QProgressBar::chunk {{border-radius:4px;background:{accent}}}
    QTabWidget::pane {{border:0}}
    QTabBar::tab {{color:{muted};padding:8px 14px;border-bottom:2px solid {edge}}}
    QTabBar::tab:selected {{color:{fg};background:{hover};border-bottom:2px solid {accent}}}
    QScrollBar {{background:{well};width:11px;height:11px}}
    QScrollBar::handle {{background:{edge};border-radius:4px;min-height:20px;min-width:20px}}
    QScrollBar::add-line,QScrollBar::sub-line {{width:0;height:0}}
    QSplitter::handle {{background:{edge}}}
    QStatusBar::item {{border:none}}
    """


def icon(name, color=None):
    color = color or ("#195441" if LIGHT else "#c1ddd4")
    return qtawesome.icon(
        "mdi6." + name, color=color, color_active=color, color_on=INK, color_on_active=INK
    )


def label(text, style=""):
    w = QLabel()
    w.setTextFormat(Qt.TextFormat.PlainText)
    w.setText(text)
    w.setObjectName(style)
    return w


def button(text, callback, symbol=None, style=""):
    b = QPushButton(text)
    b.setObjectName(style)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    if symbol:
        b.setProperty("symbol", symbol)
        b.setIcon(icon(symbol, INK if style == "primary" else None))
        b.setIconSize(QSize(18, 18))
    b.clicked.connect(callback)
    return b


def layout(parent=None, horizontal=False, margin=0, space=8):
    box = (QHBoxLayout if horizontal else QVBoxLayout)(parent)
    box.setContentsMargins(margin, margin, margin, margin)
    box.setSpacing(space)
    return box


def panel(title="", margin=12):
    widget = QFrame()
    widget.setObjectName("panel")
    box = layout(widget, margin=margin)
    if title:
        box.addWidget(label(title, "heading"))
    return widget, box


def brand():
    pix = QPixmap(120, 120)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(
        QPen(
            QColor(GREEN),
            5,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
    )
    p.setBrush(QColor("#06382b"))
    points = [
        QPointF(60 + math.sin(i * math.pi / 3) * 52, 60 - math.cos(i * math.pi / 3) * 52)
        for i in range(6)
    ]
    p.drawPolygon(points)
    for dy in (14, 0, -14):
        p.setBrush(QColor("#007b55" if dy else "#06c573"))
        p.drawPolygon([QPointF(x, y + dy) for x, y in [(60, 34), (92, 50), (60, 66), (28, 50)]])
    p.end()
    return QIcon(pix)


class Banner(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(82)
        box = layout(self, margin=16, space=0)
        title = label("Universal AI Dataset Factory")
        title.setStyleSheet("font-size:25px;font-weight:750;color:#f0fff8")
        box.addWidget(title)
        caption = label("Extract, review and compose traceable pretraining datasets.")
        caption.setStyleSheet("color:#bde4d8")
        box.addWidget(caption)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        w = r.width()
        g = QLinearGradient(0, 0, w, 0)
        g.setColorAt(0, QColor("#092b21"))
        g.setColorAt(0.55, QColor("#041913"))
        g.setColorAt(1, QColor("#064934"))
        p.setBrush(g)
        p.setPen(QColor("#13523d"))
        p.drawRoundedRect(r, 7, 7)
        p.setBrush(Qt.BrushStyle.NoBrush)
        for x in range(int(w * 0.48), int(w) - 6, 14):
            for dot in range(9, 80, 14):
                p.drawPoint(x, dot)
        for i in range(20):
            path = QPainterPath()
            for j in range(151):
                t = j / 150
                y = (
                    53
                    + math.sin(t * 10 + i * 0.09) * 18
                    + math.cos(t * 18 - i * 0.07) * 10
                    + (i - 10) * 1.7
                )
                pt = QPointF(w * (0.48 + 0.515 * t), y)
                if j:
                    path.lineTo(pt)
                else:
                    path.moveTo(pt)
            ink = QLinearGradient(w * 0.48, 0, w, 0)
            ink.setColorAt(0, QColor(0, 250, 140, 0))
            ink.setColorAt(0.65, QColor(0, 250, 140, 85 + i * 5))
            ink.setColorAt(1, QColor(0, 250, 170, 15))
            p.setPen(QPen(ink, 1))
            p.drawPath(path)
        p.end()


class Chart(QWidget):
    def __init__(self, donut=False):
        super().__init__()
        self.donut = donut
        self.series = []
        self.setMinimumHeight(116)

    def load(self, series):
        self.series = series
        desc = ", ".join(f"{key}: {value}" for key, value in series)
        self.setAccessibleName(desc or "No data")
        self.setToolTip(desc)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        fg = QColor("#14513e" if LIGHT else "#d7f0e9")
        p.setPen(fg)
        w, h = self.width(), self.height()
        if not self.series:
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No observations yet")
        elif self.donut:
            total = sum(v for _, v in self.series)
            entries = self.series[:5]
            if len(self.series) > 5:
                entries.append(("Other", total - sum(v for _, v in entries)))
            d = min(h - 20, int(w * 0.39), 130)
            rect = QRectF(9, (h - d) / 2, d, d)
            angle = 90 * 16
            p.setFont(QFont("Sans Serif", 9))
            for i, (name, value) in enumerate(entries):
                span = round(360 * 16 * value / total)
                color = QColor(ACCENTS[i])
                p.setPen(QPen(color, d * 0.16))
                p.drawArc(rect, angle, -max(0, span - 12))
                angle -= span
                y = round((h - len(entries) * 18) / 2 + i * 18)
                p.fillRect(d + 27, y + 4, 9, 9, color)
                p.setPen(fg)
                p.drawText(
                    d + 42,
                    y + 13,
                    p.fontMetrics().elidedText(
                        name, Qt.TextElideMode.ElideRight, max(5, w - d - 90)
                    ),
                )
                p.drawText(
                    0,
                    y,
                    w - 2,
                    18,
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                    f"{value / total:.0%}",
                )
            p.setFont(QFont("Sans Serif", 13, QFont.Weight.Bold))
            p.drawText(rect, Qt.AlignmentFlag.AlignCenter, f"{total:,}")
        else:
            top = self.series[: min(6, max(1, w // 46))]
            maximum = max(v for _, v in top)
            width = w / len(top)
            p.setFont(QFont("Sans Serif", 8))
            for j in range(5):
                p.setPen(QColor("#286951" if LIGHT else "#15342d"))
                p.drawLine(0, round(16 + j * (h - 39) / 4), w, round(16 + j * (h - 39) / 4))
            for i, (name, v) in enumerate(top):
                height = (h - 39) * v / maximum
                rect = QRectF(width * (i + 0.22), h - 23 - height, width * 0.56, height)
                grad = QLinearGradient(0, rect.top(), 0, rect.bottom())
                grad.setColorAt(0, QColor(GREEN))
                grad.setColorAt(1, QColor("#027051"))
                p.fillRect(rect, grad)
                p.setPen(fg)
                p.drawText(
                    QRectF(i * width, rect.top() - 16, width, 16),
                    Qt.AlignmentFlag.AlignCenter,
                    str(v),
                )
                p.drawText(
                    QRectF(i * width, h - 20, width, 18),
                    Qt.AlignmentFlag.AlignCenter,
                    p.fontMetrics().elidedText(name, Qt.TextElideMode.ElideRight, int(width - 2)),
                )
        p.end()


class Grid(QTableWidget):
    def __init__(self):
        super().__init__()
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setAlternatingRowColors(True)
        self.setShowGrid(False)
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(32)
        self.horizontalHeader().setDefaultAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        self.horizontalHeader().setMinimumSectionSize(38)
        self.setMinimumHeight(80)
        self.rows = []

    def current(self):
        index = self.currentRow()
        return self.rows[index] if 0 <= index < len(self.rows) else None

    def load(self, rows, keys, stretch=1):
        self.blockSignals(True)
        self.clear()
        self.rows = rows
        self.setColumnCount(len(keys))
        self.setHorizontalHeaderLabels([k.replace("_", " ").title() for k in keys])
        self.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, key in enumerate(keys):
                value = str(row.get(key, "")) if row.get(key) is not None else "–"
                if key == "path":
                    value = Path(value).name
                if key == "bytes":
                    value = f"{int(value) / 1024:,.1f} KiB" if int(value) >= 1024 else f"{value} B"
                if key == "labels":
                    value = value.replace('"', "").strip("[]")
                cell = QTableWidgetItem(" ".join(value.splitlines()))
                cell.setToolTip(html.escape(str(row.get(key, ""))[:600]))
                if value in ("granted", "ready", "approved", "complete"):
                    cell.setForeground(QColor("#008551" if LIGHT else GREEN))
                if value in (
                    "blocked",
                    "rejected",
                    "denied",
                    "wrong-password",
                    "password-required",
                ):
                    cell.setForeground(QColor("#b9472d" if LIGHT else "#ffac74"))
                self.setItem(i, j, cell)
        for j, key in enumerate(keys):
            self.horizontalHeader().setSectionResizeMode(
                j,
                QHeaderView.ResizeMode.Stretch
                if j == stretch
                else QHeaderView.ResizeMode.Interactive,
            )
            if j != stretch:
                self.setColumnWidth(
                    j,
                    {
                        "id": 54,
                        "source": 72,
                        "start_ms": 100,
                        "end_ms": 100,
                        "status": 140,
                        "started": 168,
                        "labels": 140,
                        "state": 99,
                        "kind": 82,
                        "bytes": 106,
                        "quality": 76,
                        "records": 85,
                        "format": 84,
                        "rights": 90,
                        "at": 165,
                        "created": 165,
                        "method": 86,
                        "warnings": 210,
                    }.get(key, 78),
                )
        self.setCurrentCell(-1, -1)
        self.blockSignals(False)
