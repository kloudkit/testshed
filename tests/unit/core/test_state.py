import os
from pathlib import Path
from unittest.mock import patch

from kloudkit.testshed.core.state import ShedState

import pytest


def _create_test_state(project_name: str) -> ShedState:
  return ShedState.create(
    project_name=project_name,
    image="test:tests",
    src_path=Path("/test/src"),
    stubs_path=Path("/test/stubs"),
    container_logs=None,
  )


@pytest.mark.parametrize(
  ("environ", "worker"), [({}, []), ({"PYTEST_XDIST_WORKER": "gw0"}, ["gw0"])]
)
def test_generate_name(environ, worker):
  with patch.dict(os.environ, environ, clear=True):
    options = _create_test_state("myproject")

  parts = options.network.split("-")

  assert parts[:2] == ["testshed", "myproject"]
  assert len(parts[2]) == 8
  assert parts[3:] == worker

  assert options.network == options.instance_key
  assert options.offline_network == f"{options.instance_key}-offline"
  assert options.labels["com.kloudkit.testshed"] == options.instance_key


def test_generate_name_random_suffix():
  assert (
    _create_test_state("test").network != _create_test_state("test").network
  )


def test_images_include_shed():
  state = ShedState.create(
    project_name="test",
    image="myregistry/myimage@sha256:abc123",
    src_path=Path("/test/src"),
    stubs_path=Path("/test/stubs"),
    container_logs=None,
    images={"db": "testshed/db:0123"},
  )

  assert state.images == {
    "shed": "myregistry/myimage@sha256:abc123",
    "db": "testshed/db:0123",
  }
