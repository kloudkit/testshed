from unittest.mock import MagicMock

from kloudkit.testshed.docker.probes.shell_probe import ShellProbe
from kloudkit.testshed.docker.runtime.shell import Result

import pytest


def _container(result=None):
  container = MagicMock()
  container.execute.return_value = result or Result(0, "", "")

  return container


def test_command_is_positional_and_timeout_keyword_only():
  probe = ShellProbe("docker info", timeout=60.0)

  assert (probe.command, probe.timeout) == ("docker info", 60.0)


@pytest.mark.parametrize(
  "command", ["grep -q 'a  b' /f", ["pg_isready", "-U", "postgres"]]
)
def test_check_passes_the_command_unchanged(command):
  container = _container()

  ShellProbe(command).check(container)

  container.execute.assert_called_once_with(command, check=False)


def test_check_raises_with_the_failure():
  container = _container(Result(1, "", "no response"))

  with pytest.raises(RuntimeError, match="no response"):
    ShellProbe("false").check(container)


def test_failure_message():
  assert ShellProbe("pg_isready -U postgres").failure_message == (
    "Command 'pg_isready -U postgres' did not succeed"
  )
