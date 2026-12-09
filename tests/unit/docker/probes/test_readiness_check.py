from types import SimpleNamespace
from unittest.mock import MagicMock

from kloudkit.testshed.docker.probes.readiness_check import ReadinessCheck
from kloudkit.testshed.docker.probes.shell_probe import ShellProbe

import pytest


def _container(*, running=True, exit_code=0, logs="boom\n"):
  container = MagicMock()
  container.state = SimpleNamespace(running=running, exit_code=exit_code)
  container.logs.return_value = logs
  container.execute.side_effect = RuntimeError("not ready")
  container._fail.side_effect = pytest.fail

  return container


def test_returns_once_the_probe_passes():
  container = MagicMock()

  ReadinessCheck(container, ShellProbe(command="true", timeout=1.0)).wait()

  container.reload.assert_not_called()


def test_fails_with_probe_message_on_timeout():
  container = _container(running=True)
  probe = ShellProbe(command="false", timeout=0.3)

  with pytest.raises(pytest.fail.Exception) as error:
    ReadinessCheck(container, probe).wait()

  assert "did not succeed within 0.3s\nLast attempt: not ready" in str(
    error.value
  )


def test_fails_at_once_with_exit_code_and_logs_when_container_exits():
  container = _container(running=False, exit_code=3)
  probe = ShellProbe(command="false", timeout=30.0)

  with pytest.raises(pytest.fail.Exception) as error:
    ReadinessCheck(container, probe).wait()

  message = str(error.value)

  assert "Container exited with code 3 while waiting" in message
  assert "Command 'false' did not succeed" in message
  assert "boom" in message
  container.logs.assert_any_call(tail=ReadinessCheck.LOG_TAIL)


def test_omits_log_section_when_logs_are_empty():
  container = _container(running=False, exit_code=1, logs="")

  with pytest.raises(pytest.fail.Exception) as error:
    ReadinessCheck(container, ShellProbe(command="false")).wait()

  assert "last 20 lines" not in str(error.value)


def test_keeps_waiting_when_state_is_unavailable():
  container = _container(running=True)
  container.reload.side_effect = RuntimeError("inspect failed")
  probe = ShellProbe(command="false", timeout=0.3)

  with pytest.raises(pytest.fail.Exception, match="did not succeed within"):
    ReadinessCheck(container, probe).wait()


def test_fails_through_the_container():
  container = _container(running=False, exit_code=2)

  with pytest.raises(pytest.fail.Exception):
    ReadinessCheck(container, ShellProbe(command="false")).wait()

  container._fail.assert_called_once()


def test_timeout_overrides_the_probe_timeout():
  probe = ShellProbe(command="false", timeout=30.0)

  with pytest.raises(pytest.fail.Exception, match="within 0.2s"):
    ReadinessCheck(_container(), probe, timeout=0.2).wait()


def test_returns_the_first_truthy_value_of_a_function():
  values = iter([0, None, "ready"])

  assert ReadinessCheck(_container(), lambda: next(values)).wait() == "ready"


def test_retries_a_function_that_raises():
  calls = iter([RuntimeError("not yet"), 5])

  def check():
    value = next(calls)

    if isinstance(value, Exception):
      raise value

    return value

  assert ReadinessCheck(_container(), check).wait() == 5


def test_fails_when_a_function_stays_falsy():
  with pytest.raises(pytest.fail.Exception) as error:
    ReadinessCheck(_container(), lambda: False, timeout=0.2).wait()

  assert "Condition was not met within 0.2s\nLast attempt: False" in str(
    error.value
  )


@pytest.mark.parametrize(
  "check", [lambda: False, ShellProbe(command="false", timeout=0.2)]
)
def test_message_replaces_the_default_failure(check):
  with pytest.raises(pytest.fail.Exception) as error:
    ReadinessCheck(
      _container(), check, timeout=0.2, message="Editor never opened"
    ).wait()

  assert str(error.value).startswith("Editor never opened within 0.2s\n")


def test_message_names_the_wait_when_the_container_exits():
  container = _container(running=False, exit_code=1)

  with pytest.raises(pytest.fail.Exception, match="waiting: Editor never"):
    ReadinessCheck(
      container, lambda: False, message="Editor never opened"
    ).wait()
