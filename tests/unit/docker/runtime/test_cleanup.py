from unittest.mock import Mock, call, patch

from python_on_whales.exceptions import DockerException

from kloudkit.testshed.docker.runtime.cleanup import Cleanup


def _state():
  return Mock(
    labels={"com.kloudkit.testshed": "key"},
    network="key",
    offline_network="key-offline",
  )


def _error():
  return DockerException(command_launched=[], return_code=1)


@patch("kloudkit.testshed.docker.runtime.cleanup.docker")
def test_removes_containers_with_the_session_label(docker):
  containers = [Mock(), Mock()]
  docker.container.list.return_value = containers

  Cleanup(_state()).run()

  docker.container.list.assert_called_once_with(
    all=True, filters=[("label", "com.kloudkit.testshed=key")]
  )

  for container in containers:
    container.remove.assert_called_once_with(force=True, volumes=True)

  docker.network.remove.assert_not_called()


@patch("kloudkit.testshed.docker.runtime.cleanup.docker")
def test_given_labels_replace_the_session_label(docker):
  docker.container.list.return_value = []

  Cleanup(_state()).run(labels={"team": "qa"})

  docker.container.list.assert_called_once_with(
    all=True, filters=[("label", "team=qa")]
  )


@patch("kloudkit.testshed.docker.runtime.cleanup.docker")
def test_given_containers_skip_the_label_lookup(docker):
  container = Mock()

  Cleanup(_state()).run([container])

  docker.container.list.assert_not_called()
  container.remove.assert_called_once_with(force=True, volumes=True)


@patch("kloudkit.testshed.docker.runtime.cleanup.docker")
def test_removes_both_networks_only_when_asked(docker):
  Cleanup(_state()).run([], network=True)

  assert docker.network.remove.call_args_list == [
    call("key"),
    call("key-offline"),
  ]


@patch("kloudkit.testshed.docker.runtime.cleanup.docker")
def test_a_missing_offline_network_still_removes_the_session_one(docker):
  docker.network.remove.side_effect = [None, _error()]

  Cleanup(_state()).run([], network=True)

  assert docker.network.remove.call_count == 2


@patch("kloudkit.testshed.docker.runtime.cleanup.docker")
def test_ignores_docker_errors(docker):
  failing, removed = Mock(), Mock()
  failing.remove.side_effect = _error()
  docker.network.remove.side_effect = _error()

  Cleanup(_state()).run([failing, removed], network=True)

  removed.remove.assert_called_once()
  assert docker.network.remove.call_count == 2
