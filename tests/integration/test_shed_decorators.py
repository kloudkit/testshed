from kloudkit.testshed import (
  InlineVolume,
  RemoteVolume,
  shed_config,
  shed_env,
  shed_mutable,
  shed_volumes,
)

import pytest


@shed_env(HELLO="world")
def test_env_decorator(shed):
  assert shed.execute("echo $HELLO") == "world"


@shed_volumes(("sample.txt", "/test/sample.txt"))
def test_volume_pointing_to_stubs(shed):
  assert shed.execute(["cat", "/test/sample.txt"]) == "Hello from stub file"


@shed_volumes(("/etc/hostname", "/test/hostname"))
def test_volume_pointing_to_absolute_path(shed):
  assert shed.execute(["cat", "/test/hostname"])


@shed_volumes(InlineVolume("/test/inline.txt", "test content"))
def test_volume_with_inline_volume(shed):
  assert shed.execute(["cat", "/test/inline.txt"]) == "test content"


@shed_volumes(
  RemoteVolume(
    "/test/LICENSE",
    "https://raw.githubusercontent.com/kloudkit/testshed/main/LICENSE",
  )
)
def test_volume_with_remote_volume(shed):
  assert "MIT License" in shed.execute(["cat", "/test/LICENSE"])


@shed_config(workdir="/tmp")
def test_config(shed):
  assert shed.execute(["pwd"]) == "/tmp"


def test_default(shed, shed_default):
  assert shed == shed_default


@shed_mutable()
def test_mutable(shed, shed_default):
  assert shed != shed_default


@shed_env(HELLO="world")
@shed_mutable()
def test_mutable_keeps_env(shed, shed_default):
  assert shed != shed_default
  assert shed.execute("echo $HELLO") == "world"


@pytest.mark.shed(mutable=True)
def test_native_shed_marker(shed, shed_default):
  assert shed != shed_default


@shed_env(LEVEL="class", WHO="class")
class TestMarkersMergeAcrossLevels:
  @shed_env(WHO="test")
  @shed_config(workdir="/tmp")
  def test_nearest_level_wins(self, shed):
    assert shed.execute("echo $LEVEL $WHO $(pwd)") == "class test /tmp"
