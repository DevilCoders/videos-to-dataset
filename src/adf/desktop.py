"""Native Qt client. Long-running operations own a separate project connection."""

from __future__ import annotations

import json
import os
import sys
import threading
from collections.abc import Callable
from functools import partial
from pathlib import Path

import psutil
from PySide6.QtCore import QSettings, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QInputDialog,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QWidget,
)

from . import bundle
from .engine import ingest
from .inspector import Inspector
from .models import Problem
from .store import Project
from .timeline import Timeline
from .widgets import GREEN, Banner, Chart, Grid, brand, button, icon, label, layout, panel, theme

NAV = {
    "Workspace": "view-dashboard-outline",
    "Source Library": "folder-multiple-outline",
    "Processing Jobs": "cog-outline",
    "Media Analysis": "file-video-outline",
    "Encrypted PDFs": "lock-outline",
    "Extracted Records": "layers-triple-outline",
    "Review Queue": "check-decagram-outline",
    "Quarantine": "shield-check-outline",
    "Knowledge Coverage": "graph-outline",
    "Deduplication": "content-copy",
    "Dataset Builder": "database-outline",
    "Exports": "tray-arrow-up",
    "Audit Trail": "history",
}
RECORDS = {"Extracted Records", "Review Queue", "Quarantine"}
SOURCES = {"Workspace", "Source Library", "Encrypted PDFs", "Media Analysis"}
PAGE = 100


class Task(QThread):
    progress = Signal(int, int, str)
    result = Signal(str)
    failed = Signal(str)

    def __init__(self, root, operation):
        super().__init__()
        self.root = root
        self.operation = operation
        self.cancel = threading.Event()
        self.paused = threading.Event()

    def checkpoint(self, i, total, name):
        self.progress.emit(i, total, name)
        while self.paused.is_set() and not self.cancel.wait(0.15):
            pass

    def run(self):
        try:
            with Project(self.root) as db:
                message = self.operation(db, self)
            self.result.emit(message)
        except Exception as exc:
            self.failed.emit(str(exc) if isinstance(exc, Problem) else type(exc).__name__)
        finally:
            self.operation = None


class Window(QMainWindow):
    def __init__(self, root):
        super().__init__()
        self.project = Project(root)
        self.project.db.execute("PRAGMA busy_timeout=1000")
        self.settings = QSettings("ADF", "Factory")
        self.light = self.settings.value("light", False, type=bool)
        self.task: Task | None = None
        self.page = "Workspace"
        self.offset = 0
        self.filters = {}
        self.setWindowTitle(
            f"AI Dataset Factory    /    {self.project.root.name}    —    Multimodal Dataset Engineering"
        )
        self.setWindowIcon(brand())
        self.resize(1450, 940)
        self.setMinimumSize(980, 650)
        self.setAcceptDrops(True)
        self.setStyleSheet(theme(self.light))
        central = QWidget()
        self.setCentralWidget(central)
        shell = layout(central, True, space=0)
        self.sidebar(shell)
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        shell.addWidget(area, 1)
        self.body = QWidget()
        area.setWidget(self.body)
        self.viewport_area = area
        self.main = layout(self.body, margin=12, space=9)
        self.toolbar()
        self.overview()
        self.builder()
        self.browser()
        self.menus()
        self.set_theme(self.light)
        self.notice = label("Local workspace   •   Drop authorized files or folders here", "muted")
        self.notice.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.statusBar().addWidget(self.notice, 1)
        self.telemetry = label("", "accent")
        self.statusBar().addPermanentWidget(self.telemetry)
        self.clock = QTimer(self)
        self.clock.timeout.connect(self.tick)
        self.clock.start(1500)
        self.tick()
        self.go("Workspace")

    def sidebar(self, shell):
        side = QWidget()
        side.setObjectName("side")
        side.setFixedWidth(219)
        bar = layout(side, margin=11, space=4)
        head = layout(horizontal=True, margin=4)
        logo = label("")
        logo.setPixmap(brand().pixmap(46, 46))
        head.addWidget(logo)
        head.addWidget(label("AI DATASET\nFACTORY", "brand"), 1)
        bar.addLayout(head)
        bar.addSpacing(8)
        self.nav = {}
        for name, symbol in NAV.items():
            if name in ("Extracted Records", "Dataset Builder"):
                bar.addSpacing(9)
                bar.addWidget(
                    label(
                        "   " + ("INTELLIGENCE" if name == "Extracted Records" else "DATASETS"),
                        "section",
                    )
                )
            b = button("  " + name, partial(self.go, name), symbol, "nav")
            b.setCheckable(True)
            self.nav[name] = b
            bar.addWidget(b)
        bar.addStretch()
        bar.addWidget(
            button(
                "  Switch theme", lambda: self.set_theme(not self.light), "theme-light-dark", "nav"
            )
        )
        scroll = QScrollArea()
        scroll.setFixedWidth(221)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidgetResizable(True)
        scroll.setWidget(side)
        shell.addWidget(scroll)

    def toolbar(self):
        row = layout(horizontal=True, space=6)
        self.tabs = {}
        for title, name in [
            ("Dashboard", "Workspace"),
            ("Processing", "Processing Jobs"),
            ("Sources", "Source Library"),
            ("Records", "Extracted Records"),
            ("Build", "Dataset Builder"),
        ]:
            b = button(" " + title, partial(self.go, name), NAV[name])
            b.setCheckable(True)
            self.tabs[name] = b
            row.addWidget(b)
        row.addStretch()
        self.folder = button("Folder", self.add_folder, "folder-plus-outline")
        self.add = button("Add files", self.add_files, "plus", "primary")
        row.addWidget(self.folder)
        row.addWidget(self.add)
        self.main.addLayout(row)
        self.live = QWidget()
        run = layout(self.live, True)
        self.current = label("", "accent")
        self.current.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        run.addWidget(self.current, 3)
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        run.addWidget(self.bar, 2)
        self.pause = button("Pause after file", self.toggle)
        self.stop = button("Cancel", self.cancel, "stop-circle-outline")
        run.addWidget(self.pause)
        run.addWidget(self.stop)
        self.live.hide()
        self.main.addWidget(self.live)

    def overview(self):
        self.home = QWidget()
        main = layout(self.home)
        main.addWidget(Banner())
        tiles = layout(horizontal=True)
        self.metrics = {}
        for field, title, symbol in [
            ("sources", "Sources", "layers-triple-outline"),
            ("running", "Processing", "cog-outline"),
            ("records", "Records", "database-outline"),
            ("duplicates", "Duplicates", "content-copy"),
            ("datasets", "Datasets", "archive-outline"),
            ("labels", "Labels", "graph-outline"),
        ]:
            card, box = panel(margin=10)
            hdr = layout(horizontal=True, space=5)
            glyph = label("")
            glyph.setPixmap(icon(symbol, "#00ca76").pixmap(21, 21))
            hdr.addWidget(glyph)
            hdr.addWidget(label(title, "heading"), 1)
            box.addLayout(hdr)
            self.metrics[field] = label("0", "count")
            box.addWidget(self.metrics[field])
            tiles.addWidget(card, 1)
        main.addLayout(tiles)
        middle = layout(horizontal=True)
        jobs, box = panel(margin=10)
        head = layout(horizontal=True)
        head.addWidget(label("Processing activity", "heading"), 1)
        head.addWidget(button("View jobs", partial(self.go, "Processing Jobs"), "chevron-right"))
        box.addLayout(head)
        self.recent = layout(space=5)
        box.addLayout(self.recent, 1)
        middle.addWidget(jobs, 6)
        types, box = panel("Source types")
        self.types = Chart(True)
        box.addWidget(self.types)
        middle.addWidget(types, 5)
        coverage, box = panel("Knowledge coverage")
        self.coverage = Chart()
        box.addWidget(self.coverage)
        middle.addWidget(coverage, 4)
        main.addLayout(middle)
        self.main.addWidget(self.home)

    def builder(self):
        self.composer, box = panel("Compose a dataset")
        msg = label(
            "Only approved records qualify. Every selected source needs verified training rights. "
            "Identical payloads share one example and retain their evidence links.",
            "muted",
        )
        msg.setWordWrap(True)
        box.addWidget(msg)
        controls = layout(horizontal=True)
        self.tag = QComboBox()
        self.minimum = QSpinBox()
        self.minimum.setRange(0, 100)
        self.shard = QSpinBox()
        self.shard.setRange(1, 1000000)
        self.shard.setValue(10000)
        for text, field in [
            ("Label", self.tag),
            ("Min. quality", self.minimum),
            ("Rows per shard", self.shard),
        ]:
            controls.addWidget(label(text))
            field.setAccessibleName(text)
            controls.addWidget(field, 1)
        self.publish = button("Export JSONL", self.publish_bundle, "tray-arrow-up", "primary")
        controls.addWidget(self.publish)
        box.addLayout(controls)
        self.reference: Path | None = None
        check = layout(horizontal=True)
        check.addWidget(button("Select holdout", self.select_reference, "file-search-outline"))
        self.reference_name = label("No benchmark selected", "muted")
        self.reference_name.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        check.addWidget(self.reference_name, 1)
        self.clear_reference = button("Clear", lambda: self.set_reference(None))
        self.clear_reference.setEnabled(False)
        check.addWidget(self.clear_reference)
        self.audit = button("Check overlap", self.audit_selection, "shield-check-outline")
        check.addWidget(self.audit)
        box.addLayout(check)
        self.summary = label("", "accent")
        box.addWidget(self.summary)
        self.tag.currentIndexChanged.connect(self.find_rows)
        self.minimum.valueChanged.connect(self.find_rows)
        self.main.addWidget(self.composer)

    def browser(self):
        self.timeline = Timeline()
        self.timeline.changed.connect(self.find_rows)
        self.main.addWidget(self.timeline)
        self.inspector = Inspector(self.project)
        self.inspector.changed.connect(self.review_changed)
        self.inspector.setMinimumHeight(208)
        self.main.addWidget(self.inspector, 3)
        frame, box = panel(margin=9)
        self.main.addWidget(frame, 4)
        controls = layout(horizontal=True, space=6)
        self.title = label("Sources", "heading")
        controls.addWidget(self.title)
        self.search = QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.search.setMaximumWidth(330)
        self.search.returnPressed.connect(self.find_rows)
        controls.addWidget(self.search, 1)
        self.finder = button("Search", self.find_rows, "magnify")
        controls.addWidget(self.finder)
        self.reset = button("Clear filters", lambda: self.go(self.page))
        controls.addWidget(self.reset)
        controls.addStretch()
        self.open_records = button("Records", self.drill)
        self.grant = button("Rights", self.change_rights, "shield-check-outline")
        self.audio = button("Audio track", self.choose_audio)
        controls.addWidget(self.audio)
        self.retry = button("Unlock PDF", self.unlock, "lock-outline")
        self.validate = button("Validate", self.check_bundle, "check")
        self.info = button("Details", self.source_info, "information-outline")
        for b in (self.open_records, self.grant, self.retry, self.validate, self.info):
            controls.addWidget(b)
        self.previous = button("‹", lambda: self.change_page(-PAGE))
        self.next = button("›", lambda: self.change_page(PAGE))
        self.previous.setAccessibleName("Previous page")
        self.next.setAccessibleName("Next page")
        self.position = label("", "muted")
        controls.addWidget(self.previous)
        controls.addWidget(self.position)
        controls.addWidget(self.next)
        controls.addWidget(button("Refresh", self.refresh, "refresh"))
        box.addLayout(controls)
        self.grid = Grid()
        self.grid.setMinimumHeight(140)
        self.grid.itemSelectionChanged.connect(self.selected)
        self.grid.cellDoubleClicked.connect(self.drill)
        box.addWidget(self.grid, 1)
        self.empty = label("", "muted")
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        box.addWidget(self.empty, 1)

    def menus(self):
        groups: list[tuple[str, list[tuple[str, Callable, str]]]] = [
            (
                "File",
                [
                    ("Add files…", self.add_files, "Ctrl+O"),
                    ("Add folder…", self.add_folder, "Ctrl+Shift+O"),
                    ("Quit", self.close, "Ctrl+Q"),
                ],
            ),
            (
                "Workspace",
                [
                    (n, partial(self.go, n), f"Ctrl+{i}" if i <= 9 else "")
                    for i, n in enumerate(NAV, 1)
                ],
            ),
            (
                "View",
                [
                    ("Refresh", self.refresh, "F5"),
                    ("Switch theme", lambda: self.set_theme(not self.light), "Ctrl+T"),
                ],
            ),
            ("Help", [("About this project", self.about, "F1")]),
        ]
        for name, items in groups:
            menu = self.menuBar().addMenu(name)
            for title, callback, key in items:
                action = QAction(title, self)
                if key:
                    action.setShortcut(key)
                action.triggered.connect(callback)
                menu.addAction(action)

    def about(self):
        QMessageBox.information(
            self,
            "AI Dataset Factory",
            f"Local project\n{self.project.root}\n\nIngest only authorized material. Review every record "
            "before approval. Training permission is separate from document access.\n\n"
            "CPU processing • Native documents, sampled frames, English OCR and audio levels. "
            "Quality is a heuristic. See README for format limits.",
        )

    def set_theme(self, light):
        self.light = light
        self.settings.setValue("light", light)
        self.setStyleSheet(theme(light))
        self.inspector.clean.setStyleSheet("color:" + ("#006740" if light else GREEN))
        for b in self.findChildren(QPushButton):
            if b.property("symbol") and b.objectName() != "primary":
                b.setIcon(icon(b.property("symbol")))

    def go(self, page, *_, **filters):
        self.page = page
        self.offset = 0
        self.filters = filters
        self.search.clear()
        self.timeline.setVisible("timeline" in filters)
        if "timeline" in filters:
            self.timeline.bind(self.project.timeline_index(filters["timeline"]), reset=True)
        self.viewport_area.verticalScrollBar().setValue(0)
        for group in (self.nav, self.tabs):
            for name, b in group.items():
                b.setChecked(name == page)
        self.home.setVisible(page == "Workspace")
        self.inspector.setMaximumHeight(216 if page == "Workspace" else 16777215)
        self.composer.setVisible(page == "Dataset Builder")
        self.inspector.setVisible(page == "Workspace" or page in RECORDS)
        self.title.setText("Sources" if page == "Workspace" else page)
        searchable = (page in RECORDS or page == "Source Library") and "timeline" not in filters
        self.search.setVisible(searchable)
        self.search.setPlaceholderText(
            "Search file paths" if page in SOURCES else "Search clean text"
        )
        self.finder.setVisible(searchable)
        self.reset.setVisible(bool(filters))
        self.open_records.setText("Timeline" if page == "Media Analysis" else "Records")
        self.open_records.setVisible(
            page in (SOURCES | {"Deduplication", "Knowledge Coverage"}) - {"Encrypted PDFs"}
        )
        self.grant.setVisible(page in SOURCES - {"Encrypted PDFs"})
        self.info.setVisible(page in SOURCES)
        self.retry.setVisible(page == "Encrypted PDFs")
        self.audio.setVisible(page == "Media Analysis")
        self.validate.setVisible(page == "Exports")
        self.refresh()

    def review_changed(self):
        if "timeline" in self.filters:
            self.timeline.bind(self.project.timeline_index(self.filters["timeline"]))
        self.refresh()

    def find_rows(self):
        self.offset = 0
        self.refresh()

    def change_page(self, delta):
        self.offset = max(0, self.offset + delta)
        self.refresh()

    def refresh(self):
        p = self.project
        page = self.page
        if page == "Workspace":
            stats = p.stats()
            for field, display in self.metrics.items():
                display.setText(f"{stats[field]:,}")
            self.types.load(
                [
                    (r["format"], r["n"])
                    for r in p.rows(
                        "SELECT format,count(*) n FROM sources GROUP BY format ORDER BY n DESC,format"
                    )
                ]
            )
            self.coverage.load([(r["label"], r["records"]) for r in p.coverage()])
            while self.recent.count():
                self.recent.takeAt(0).widget().deleteLater()
            jobs = p.history("jobs", 3)
            if not jobs:
                desc = label("No jobs yet. Add files or drop a course folder to start.", "muted")
                desc.setWordWrap(True)
                self.recent.addWidget(desc)
            for job in jobs:
                error_label = "error" if job["errors"] == 1 else "errors"
                w = QWidget()
                row = layout(w, True)
                row.addWidget(label(f"#{job['id']}  {job['state']}", "accent"))
                bar = QProgressBar()
                bar.setRange(0, job["total"])
                bar.setValue(job["done"])
                bar.setTextVisible(False)
                row.addWidget(bar, 1)
                row.addWidget(
                    label(
                        f"{job['done']}/{job['total']}   •   {job['errors']} {error_label}", "muted"
                    )
                )
                self.recent.addWidget(w)
        args = (PAGE + 1, self.offset)
        stretch = 1
        if page in ("Encrypted PDFs", "Media Analysis"):
            cond = (
                "status IN ('password-required','wrong-password','copy-restricted','unsupported-encryption') OR "
                "json_extract(metadata,'$.encrypted')=1"
                if page == "Encrypted PDFs"
                else "json_type(metadata,'$.streams')='array'"
            )
            rows = p.rows(f"SELECT * FROM sources WHERE {cond} ORDER BY id LIMIT ? OFFSET ?", *args)
            keys = ["id", "path", "format", "status", "warnings", "rights"]
        elif page in SOURCES:
            rows = p.sources(self.search.text(), *args)
            keys = ["id", "path", "format", "bytes", "status", "records", "rights"]
        elif "timeline" in self.filters:
            rows = p.timeline(self.filters["timeline"], *args, **self.timeline.filters())
            keys = ["id", "excerpt", "start_ms", "end_ms", "track", "kind", "source", "state"]
            self.title.setText("Timeline")
        elif page in RECORDS or page == "Dataset Builder":
            state = {
                "Review Queue": "pending",
                "Quarantine": "blocked",
                "Dataset Builder": "approved",
            }.get(page, "")
            keys = ["id", "excerpt", "kind", "method", "source", "state", "labels", "quality"]
            filters = self.filters
            if page == "Dataset Builder":
                current = self.tag.currentData() or ""
                self.tag.blockSignals(True)
                self.tag.clear()
                self.tag.addItem("All labels", "")
                for r in p.coverage():
                    self.tag.addItem(r["label"], r["label"])
                self.tag.setCurrentIndex(max(0, self.tag.findData(current)))
                self.tag.blockSignals(False)
                filters = {"label": self.tag.currentData(), "minimum": self.minimum.value()}
                counts = bundle.compose(p, **filters)
                self.summary.setText(
                    "{examples:,} unique examples    /    {observations:,} observations    /    "
                    "{sources:,} sources    /    {missing_rights:,} without training rights".format(
                        **counts
                    )
                )
                self.publish.setEnabled(bool(counts["examples"] and not counts["missing_rights"]))
                keys[5] = "rights"
            rows = p.records(self.search.text(), state, **filters, limit=args[0], offset=args[1])
        elif page == "Knowledge Coverage":
            rows = p.coverage()[self.offset : self.offset + PAGE + 1]
            keys = ["label", "records", "sources", "approved"]
            stretch = 0
        elif page == "Deduplication":
            rows = p.clusters(*args)
            keys = ["hash", "copies", "sources", "quality"]
            stretch = 0
        else:
            table = {"Exports": "exports", "Processing Jobs": "jobs", "Audit Trail": "events"}[page]
            rows = p.history(table, *args)
            keys = {
                "exports": ["id", "path", "created", "records"],
                "jobs": ["id", "started", "state", "total", "done", "cached", "errors"],
                "events": ["id", "at", "entity", "target", "action", "detail"],
            }[table]
            stretch = len(keys) - 1 if table == "events" else 1
        self.previous.setEnabled(self.offset > 0)
        self.next.setEnabled(len(rows) > PAGE)
        self.position.setText(str(1 + self.offset // PAGE))
        self.grid.load(rows[:PAGE], keys, stretch)
        self.grid.setVisible(bool(rows))
        self.empty.setVisible(not rows)
        self.empty.setText(
            "Drop files or add a folder to populate your source library."
            if page == "Workspace"
            else "No matching entries"
        )
        if rows:
            self.grid.selectRow(0)
        else:
            self.selected()

    def selected(self):
        r = self.grid.current()
        for b in (self.open_records, self.grant, self.retry, self.validate, self.info):
            b.setEnabled(bool(r))
        if self.page == "Media Analysis":
            self.audio.setEnabled(
                bool(r and len(json.loads(r["metadata"]).get("audio_tracks", [])) > 1)
            )
        if self.page == "Encrypted PDFs":
            self.retry.setEnabled(
                bool(r and r["status"] in ("password-required", "wrong-password"))
            )
        rid = None
        if r and self.page == "Workspace":
            first = self.project.records(source=r["id"], limit=1)
            if first:
                rid = first[0]["id"]
        elif r and self.page in RECORDS:
            rid = r["id"]
        if r and "timeline" in self.filters and not self.timeline.scope.isChecked():
            self.timeline.highlight(r["start_ms"])
        self.inspector.load(rid)

    def drill(self, *_):
        r = self.grid.current()
        if not r:
            return
        if self.page == "Media Analysis":
            self.go("Extracted Records", timeline=r["id"])
        elif self.page in SOURCES:
            self.go("Extracted Records", source=r["id"])
        elif self.page == "Deduplication":
            self.go("Extracted Records", cluster=r["hash"])
        elif self.page == "Knowledge Coverage":
            self.go("Extracted Records", label=r["label"])

    def source_info(self):
        row = self.project.one("SELECT * FROM sources WHERE id=?", self.grid.current()["id"])
        data = json.loads(row["metadata"])
        levels = data.pop("rms_dbfs", {})
        if levels:
            data["audio_seconds"] = len(levels)
            data["peak_second_rms_dbfs"] = max(levels.values())
            data["first_seconds_dbfs"] = list(levels[k] for k in sorted(levels, key=int))[:10]
        box = QMessageBox(self)
        box.setWindowTitle("Source details")
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText(f"{row['path']}\n{row['status']}   /   {row['format']}\n{row['warnings']}")
        box.setDetailedText(json.dumps({**row, "metadata": data}, ensure_ascii=False, indent=2))
        box.exec()

    def change_rights(self):
        row = self.grid.current()
        options = ["unknown", "granted", "denied"]
        status, ok = QInputDialog.getItem(
            self,
            "Training rights",
            f"Choose granted only if you have verified training rights.\nSource #{row['id']}",
            options,
            options.index(row["rights"]),
            False,
        )
        if ok:
            self.project.rights(row["id"], status)
            self.refresh()

    def unlock(self):
        path = Path(self.grid.current()["path"])
        secret, ok = QInputDialog.getText(
            self, "Authorized PDF access", "Document password", QLineEdit.EchoMode.Password
        )
        if ok and secret and "\0" not in secret:
            self.start_ingest([path], secret)

    def add_files(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Add authorized resources")
        if paths:
            self.start_ingest(list(map(Path, paths)))

    def add_folder(self):
        path = QFileDialog.getExistingDirectory(self, "Add an authorized folder")
        if path:
            self.start_ingest([Path(path)])

    def choose_audio(self):
        row = self.grid.current()
        data = json.loads(row["metadata"])
        options = [
            f"{t['track']}   •   {t['codec']}   •   {t['sample_rate']} Hz"
            for t in data["audio_tracks"]
        ]
        choice, ok = QInputDialog.getItem(
            self,
            "Select audio track",
            "Reprocessing a different track will reset this source’s rights and reviews.",
            options,
            data["audio_track"] - 1,
            False,
        )
        if ok and options.index(choice) + 1 != data["audio_track"]:
            self.start_ingest([Path(row["path"])], audio_track=options.index(choice) + 1)

    def start_ingest(self, paths, password=None, audio_track=None):
        def operation(p, task):
            job = ingest(
                p,
                paths,
                password=password,
                audio_track=audio_track,
                progress=task.checkpoint,
                cancel=task.cancel.is_set,
            )
            return f"Job #{job['id']}  {job['state']}   •   {job['done']} files   •   {job['cached']} cached   •   {job['errors']} errors"

        self.start(operation, True)

    def set_reference(self, path):
        self.reference = path
        self.reference_name.setText(path.name if path else "No benchmark selected")
        self.clear_reference.setEnabled(path is not None)

    def select_reference(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select authorized benchmark (JSONL with text fields)"
        )
        if path:
            self.set_reference(Path(path))

    def audit_selection(self):
        label = self.tag.currentData()
        minimum = self.minimum.value()
        reference = self.reference

        def operation(p, task):
            report = bundle.audit(p, label=label, minimum=minimum, holdout=reference)
            counts = "{examples} examples   /   {variants} variants".format(**report)
            if reference is None:
                return counts + "   /   No holdout selected"
            ids = ", ".join(str(i) for i in report["hit_record_ids"])
            return (
                counts
                + f"   /   Benchmark hits {report['holdout_hits']}"
                + (f"   /   Record IDs {ids}" if ids else "")
            )

        self.start(operation)

    def publish_bundle(self):
        path, _ = QFileDialog.getSaveFileName(self, "New dataset directory")
        if path:
            filters = {
                "label": self.tag.currentData(),
                "minimum": self.minimum.value(),
                "shard_size": self.shard.value(),
                "holdout": self.reference,
            }

            def operation(p, task):
                data = bundle.export(p, Path(path), **filters)
                return f"Published {sum(data['counts'].values())} verified rows"

            self.start(operation)

    def check_bundle(self):
        row = self.grid.current()
        path = Path(row["path"])
        reference = self.reference

        def operation(p, task):
            if bundle.checksum(path / "manifest.adf.json") != row["checksum"]:
                raise Problem("manifest-changed")
            meta = bundle.validate(path, holdout=reference)
            return f"Validation passed for {sum(meta['counts'].values())} records"

        self.start(operation)

    def start(self, operation, cancellable=False):
        if self.task:
            self.notice.setText("Finish the current operation before starting another.")
            return
        self.task = Task(self.project.root, operation)
        self.live.show()
        self.current.setText("Working…")
        self.bar.setRange(0, 0)
        self.pause.setVisible(cancellable)
        self.stop.setVisible(cancellable)
        self.pause.setText("Pause after file")
        self.task.progress.connect(self.progress)
        self.task.result.connect(self.notice.setText)
        self.task.failed.connect(self.error)
        self.task.finished.connect(self.finished)
        self.task.start()

    def error(self, reason):
        if reason == "matching-holdout-required":
            reason = "Select the original holdout file in Dataset Builder, then validate again."
        self.notice.setText("Operation failed   /   " + reason)
        QMessageBox.warning(self, "Operation failed", reason)

    def progress(self, i, n, name):
        self.current.setText(f"{i}/{n}    {name}")
        self.bar.setRange(0, n)
        self.bar.setValue(i)

    def toggle(self):
        if self.task is None:
            return
        if self.task.paused.is_set():
            self.task.paused.clear()
            self.pause.setText("Pause after file")
        else:
            self.task.paused.set()
            self.pause.setText("Resume")

    def cancel(self):
        if self.task is None:
            return
        self.task.cancel.set()
        self.current.setText("Cancelling…")

    def finished(self):
        if self.task is None:
            return
        self.live.hide()
        self.task.deleteLater()
        self.task = None
        self.refresh()

    def tick(self):
        mem = psutil.virtual_memory()
        free = psutil.disk_usage(str(self.project.root)).free / 2**30
        self.telemetry.setText(
            f"CPU  {psutil.cpu_percent():.0f}%      RAM  {mem.percent:.0f}%      Disk  {free:.1f} GiB free    "
        )
        if self.task and self.page == "Workspace":
            self.metrics["running"].setText(
                str(self.project.one("SELECT count(*) n FROM jobs WHERE state='running'")["n"])
            )

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls() and all(u.isLocalFile() for u in event.mimeData().urls()):
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.start_ingest(
            [Path(u.toLocalFile()) for u in event.mimeData().urls() if u.isLocalFile()]
        )

    def closeEvent(self, event):
        if self.task:
            self.notice.setText("Wait for completion or cancel the current job before closing.")
            event.ignore()
            return
        self.project.db.close()
        super().closeEvent(event)


def launch(root):
    app = QApplication.instance() or QApplication(["adf"])
    window = Window(root)

    def report(kind, value, trace):
        if issubclass(kind, Problem):
            window.error(str(value))
        else:
            window.error(kind.__name__)

    sys.excepthook = report
    window.show()
    return app.exec()


def main():
    return launch(Path(os.environ.get("ADF_PROJECT", ".adf")))
