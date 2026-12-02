from unittest.mock import MagicMock

from kloudkit.testshed.docker.probes.shell_probe import ShellProbe

import pytest


@pytest.mark.parametrize(
  "command", ["grep -q 'a  b' /f", ["pg_isready", "-U", "postgres"]]
)
def test_check_passes_the_command_unchanged(command):
  container = MagicMock()

  ShellProbe(command=command).check(container)

  container.execute.assert_called_once_with(command, raises=True)


def test_check_raises_on_failure():
  container = MagicMock()
  container.execute.side_effect = RuntimeError("command failed")
  probe = ShellProbe(command="false")

  with pytest.raises(RuntimeError, match="command failed"):
    probe.check(container)


def test_failure_message():
  probe = ShellProbe(command="pg_isready -U postgres", timeout=15.0)

  assert probe.failure_message == (
    "Command 'pg_isready -U postgres' did not succeed within 15.0s"
  )
