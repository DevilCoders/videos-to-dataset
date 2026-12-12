import os

import pytest

from adf.store import Project

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture
def project(tmp_path):
    with Project(tmp_path / "project") as db:
        yield db
