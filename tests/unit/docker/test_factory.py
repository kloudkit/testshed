from unittest.mock import MagicMock

from kloudkit.testshed.docker import ShellProbe
from kloudkit.testshed.docker.factory import Factory


def _probe_passed(shed_state, **kwargs):
  container_class = MagicMock()

  Factory(shed_state).build("img", container_class=container_class, **kwargs)

  return container_class.run.call_args.kwargs["probe"]


def test_timeout_is_applied_to_the_probe(shed_state):
  probe = _probe_passed(
    shed_state, probe=ShellProbe(command="true"), timeout=99
  )

  assert probe.timeout == 99


def test_timeout_without_probe_starts_no_probe(shed_state):
  assert _probe_passed(shed_state, timeout=99) is None


def _image_run(shed_state, image):
  container_class = MagicMock()

  Factory(shed_state).build(image, container_class=container_class)

  return container_class.run.call_args.args[0]


def test_declared_names_resolve_to_their_reference(shed_state):
  assert _image_run(shed_state, "shed") == shed_state.image


def test_other_images_pass_through(shed_state):
  assert _image_run(shed_state, "alpine:3.22") == "alpine:3.22"
