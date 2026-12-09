from unittest.mock import MagicMock

from kloudkit.testshed.docker.probes.http_probe import HttpProbe
from kloudkit.testshed.docker.runtime.shell import Result

import pytest


def _container(result=None):
  container = MagicMock()
  container.execute.return_value = result or Result(0, "", "")

  return container


def test_url_is_positional_and_timeout_keyword_only():
  probe = HttpProbe("localhost:8080/health", timeout=60.0)

  assert probe.url == "localhost:8080/health"
  assert probe.command == "curl"
  assert probe.timeout == 60.0

  with pytest.raises(TypeError):
    HttpProbe("localhost", "curl", 60.0)


def test_check_runs_the_command_on_the_quoted_url():
  container = _container()

  HttpProbe("http://localhost:8080/x?a=1&b=2").check(container)

  container.execute.assert_called_once_with(
    "curl 'http://localhost:8080/x?a=1&b=2'", check=False
  )


def test_check_uses_a_custom_command():
  container = _container()

  HttpProbe("http://127.0.0.1", command="wget").check(container)

  container.execute.assert_called_once_with(
    "wget http://127.0.0.1", check=False
  )


def test_check_raises_with_the_failure():
  container = _container(Result(7, "", "curl: (7) Failed to connect"))

  with pytest.raises(RuntimeError, match="Failed to connect"):
    HttpProbe("localhost:8080").check(container)


def test_failure_message():
  assert HttpProbe("localhost:8080/health").failure_message == (
    "URL [localhost:8080/health] was not reachable"
  )
