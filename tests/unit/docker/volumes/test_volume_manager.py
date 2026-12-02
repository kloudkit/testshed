from pathlib import Path
from unittest.mock import Mock

from kloudkit.testshed.docker.volumes.inline_volume import InlineVolume
from kloudkit.testshed.docker.volumes.volume_manager import VolumeManager


def _manager() -> VolumeManager:
  return VolumeManager(Mock(stubs_path=Path("/stubs")))


def test_relative_sources_resolve_under_stubs():
  assert _manager().normalize([("conf/app.yaml", "/etc/app.yaml")]) == [
    ("/stubs/conf/app.yaml", "/etc/app.yaml", "ro")
  ]


def test_absolute_sources_are_kept():
  assert _manager().normalize([(Path("/data/x"), "/x")]) == [
    ("/data/x", "/x", "ro")
  ]


def test_volume_objects_are_created_then_cleaned_up():
  manager = _manager()
  volume = InlineVolume("/etc/motd", "hello")

  ((source, dest, mode),) = manager.normalize([volume])

  assert Path(source).read_text() == "hello"
  assert (dest, mode) == ("/etc/motd", "ro")

  manager.cleanup()

  assert not Path(source).exists()


def test_cleanup_forgets_the_volumes():
  manager = _manager()
  volume = Mock(spec=InlineVolume, path="/x")
  volume.create.return_value = "/tmp/x"

  manager.normalize([volume])
  manager.cleanup()
  manager.cleanup()

  volume.cleanup.assert_called_once()
