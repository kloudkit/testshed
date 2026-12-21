from unittest.mock import MagicMock, patch

from python_on_whales.exceptions import DockerException

from kloudkit.testshed.docker.factory import Factory
from kloudkit.testshed.docker.probes.shell_probe import ShellProbe
from kloudkit.testshed.docker.runtime.shell import Result

import pytest


@pytest.fixture
def docker():
  with patch("kloudkit.testshed.docker.factory.docker") as docker:
    yield docker


def _build(shed_state, image="img", **kwargs):
  container_class = MagicMock()

  Factory(shed_state).build(image, container_class=container_class, **kwargs)

  return container_class


def test_timeout_is_applied_to_the_probe(shed_state, docker):
  container_class = _build(shed_state, probe=ShellProbe("true"), timeout=99)

  assert container_class.call_args.kwargs["probe"].timeout == 99
  container_class.return_value.wait.assert_called_once_with()


def test_timeout_without_probe_starts_no_probe(shed_state, docker):
  container_class = _build(shed_state, timeout=99)

  assert container_class.call_args.kwargs["probe"] is None
  container_class.return_value.wait.assert_not_called()


def test_container_gets_the_session_and_exec_defaults(shed_state, docker):
  container_class = _build(shed_state, exec={"user": "app"})

  assert container_class.call_args.kwargs["shed"] is shed_state
  assert container_class.call_args.kwargs["exec"] == {"user": "app"}
  assert "exec" not in docker.run.call_args.kwargs


def test_declared_names_resolve_to_their_reference(shed_state, docker):
  _build(shed_state, "shed")

  assert docker.run.call_args.args[0] == shed_state.image


def test_other_images_pass_through(shed_state, docker):
  _build(shed_state, "alpine:3.22")

  assert docker.run.call_args.args[0] == "alpine:3.22"


def test_run_to_completion_returns_stdout(shed_state, docker):
  docker.run.return_value = "done"

  assert Factory(shed_state).build("img", detach=False) == "done"
  assert docker.run.call_args.kwargs["remove"] is True


def test_run_to_completion_fails_the_test(shed_state, docker):
  docker.run.side_effect = DockerException([], 1, b"boom\n", b"")

  with pytest.raises(pytest.fail.Exception, match="boom"):
    Factory(shed_state).build("img", detach=False)


@pytest.mark.parametrize(
  ("outcome", "expected"),
  [
    ("done", Result(0, "done", "")),
    (DockerException([], 3, b"out\n", b"err\n"), Result(3, "out", "err")),
  ],
)
def test_run_to_completion_check_false_returns_a_result(
  shed_state, docker, outcome, expected
):
  if isinstance(outcome, Exception):
    docker.run.side_effect = outcome
  else:
    docker.run.return_value = outcome

  assert Factory(shed_state).build("img", detach=False, check=False) == expected


@pytest.fixture
def init_offline():
  with patch("kloudkit.testshed.docker.factory.init_offline_network") as init:
    yield init


def test_joins_the_session_network_by_default(shed_state, docker, init_offline):
  _build(shed_state)

  assert docker.run.call_args.kwargs["networks"] == [shed_state.network]
  init_offline.assert_not_called()


def test_given_networks_replace_the_session_network(
  shed_state, docker, init_offline
):
  _build(shed_state, networks=["mine"])

  assert docker.run.call_args.kwargs["networks"] == ["mine"]
  init_offline.assert_not_called()


@pytest.mark.parametrize("detach", [True, False])
def test_offline_joins_only_the_offline_network(
  shed_state, docker, init_offline, detach
):
  Factory(shed_state).build(
    "img", offline=True, detach=detach, container_class=MagicMock()
  )

  init_offline.assert_called_once_with(
    shed_state.offline_network, shed_state.labels
  )
  assert docker.run.call_args.kwargs["networks"] == [shed_state.offline_network]
  assert "offline" not in docker.run.call_args.kwargs


def test_offline_with_networks_is_refused(shed_state, docker, init_offline):
  with pytest.raises(pytest.UsageError, match="offline=True"):
    _build(shed_state, offline=True, networks=["mine"])

  init_offline.assert_not_called()
  docker.run.assert_not_called()
