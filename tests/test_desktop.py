from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from adf.desktop import Window


def test_desktop_workflow(project, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "settings"))
    app = QApplication.instance() or QApplication([])
    w = Window(project.root)
    w.show()
    app.processEvents()
    assert w.metrics["records"].text() == "0"
    path = tmp_path / "topic.txt"
    path.write_text("One\n\nTwo")
    w.start_ingest([path])
    for _ in range(500):
        QTest.qWait(20)
        if w.task is None:
            break
    assert not w.task
    assert w.metrics["records"].text() == "2"
    assert w.inspector.clean.toPlainText() == "One"
    w.open_records.click()
    assert len(w.grid.rows) == 2
    w.grid.selectRow(1)
    assert w.inspector.clean.toPlainText() == "Two"
    w.inspector.review_buttons[2].click()
    assert project.detail(2)["state"] == "rejected"
    w.nav["Review Queue"].click()
    assert len(w.grid.rows) == 1
    w.search.setText("missing")
    w.finder.click()
    assert not w.grid.rows
    for light in (True, False):
        w.set_theme(light)
        for page, b in w.nav.items():
            b.click()
            app.processEvents()
            assert w.page == page and not w.grab().isNull()
    w.close()


def test_desktop_benchmark_gate(project, tmp_path, monkeypatch):
    from adf.engine import ingest

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    source = tmp_path / "chapter.txt"
    source.write_text("A small fact.")
    ingest(project, [source])
    project.decide(1, "approved")
    project.rights(1, "granted")
    ref = tmp_path / "benchmark.jsonl"
    ref.write_text('{"text":"A small fact."}')
    app = QApplication.instance() or QApplication([])
    w = Window(project.root)
    w.go("Dataset Builder")
    w.set_reference(ref)
    w.audit.click()
    for _ in range(250):
        QTest.qWait(20)
        if w.task is None:
            break
    assert w.task is None and "Benchmark hits 1" in w.notice.text()
    assert "Record IDs 1" in w.notice.text()
    w.clear_reference.click()
    app.processEvents()
    assert w.reference is None
    w.close()
