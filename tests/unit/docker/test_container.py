from dataclasses import dataclass, field
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, call

from python_on_whales.exceptions import NoSuchContainer

from kloudkit.testshed.docker.container import Container
from kloudkit.testshed.docker.probes.probe import Probe
from kloudkit.testshed.docker.runtime.shell import Result

import pytest


@dataclass(slots=True)
class _Probe(Probe):
  errors: list = field(default_factory=list)

  def check(self, container) -> None:
    if self.errors:
      raise self.errors.pop(0)

  @property
  def failure_message(self) -> str:
    return "Probe was not ready"


def _native(*, running=True, exit_code=0, logs="boom\n"):
  native = MagicMock()
  native.state = SimpleNamespace(running=running, exit_code=exit_code)
  native.logs.return_value = logs

  return native


@pytest.fixture
def shell(monkeypatch):
  shell = Mock()
  shell.execute.return_value = Result(0, "out", "")

  monkeypatch.setattr(
    "kloudkit.testshed.docker.container.Shell", Mock(return_value=shell)
  )

  return shell


def _execution(command, *, shell=None, user=None, **kwargs):
  return call(
    command,
    shell=shell,
    user=user,
    **{"envs": None, "workdir": None, "detach": False, **kwargs},
  )


def test_container_repr_uses_name_and_short_id():
  native = SimpleNamespace(id="304f3eaa024d1234", name="relaxed_satoshi")
  container = Container(native)

  assert repr(container) == "Container(name='relaxed_satoshi', id='304f3eaa')"


def test_container_repr_drops_session_details():
  native = SimpleNamespace(id="abcdef012345", name="demo")
  container = Container(native, shed=SimpleNamespace(network="n"))

  assert repr(container) == "Container(name='demo', id='abcdef01')"


def test_container_repr_subclass_name():
  class _AppContainer(Container):
    pass

  native = SimpleNamespace(id="abcdef012345", name="demo")

  assert (
    repr(_AppContainer(native)) == "_AppContainer(name='demo', id='abcdef01')"
  )


def test_container_repr_falls_back_to_wrapped_repr():
  native = SimpleNamespace(id=None, name=None)
  container = Container(native)

  assert repr(container) == f"Container({native!r})"


def test_execute_runs_without_defaults(shell):
  assert Container(_native()).execute("echo hi") == "out"

  assert shell.execute.call_args == _execution("echo hi")


def test_execute_uses_the_exec_defaults(shell):
  container = Container(_native(), exec={"user": "app", "shell": "zsh -li"})

  container.execute("echo hi")

  assert shell.execute.call_args == _execution(
    "echo hi", shell="zsh -li", user="app"
  )


def test_execute_overrides_the_exec_defaults_per_call(shell):
  container = Container(_native(), exec={"user": "app", "shell": "zsh -li"})

  container.execute("echo hi", user="root", shell="bash")

  assert shell.execute.call_args == _execution(
    "echo hi", shell="bash", user="root"
  )


def test_execute_user_none_runs_as_the_image_user(shell):
  Container(_native(), exec={"user": "app"}).execute("id -u", user=None)

  assert shell.execute.call_args.kwargs["user"] is None


def test_execute_passes_envs_workdir_and_detach(shell):
  Container(_native()).execute(
    ["true"], envs={"A": "1"}, workdir="/w", detach=True
  )

  assert shell.execute.call_args == _execution(
    ["true"], envs={"A": "1"}, workdir="/w", detach=True
  )


def test_execute_check_false_returns_the_result(shell):
  shell.execute.return_value = Result(2, "out", "err")

  assert Container(_native()).execute("false", check=False) == Result(
    2, "out", "err"
  )


def test_execute_fails_the_test_with_stderr(shell):
  shell.execute.return_value = Result(1, "", "boom")

  with pytest.raises(pytest.fail.Exception, match="boom"):
    Container(_native()).execute("false")


def test_execute_failure_prints_the_logs_when_asked(shell):
  shell.execute.return_value = Result(1, "", "boom")
  printer = Mock()
  container = Container(_native(), shed=SimpleNamespace(container_logs=printer))

  with pytest.raises(pytest.fail.Exception):
    container.execute("false")

  printer.assert_called_once_with("boom\n")


@pytest.mark.parametrize("check", [True, False])
def test_execute_fails_the_test_for_a_missing_container(shell, check):
  shell.execute.side_effect = NoSuchContainer([], 1, b"", b"gone")

  with pytest.raises(pytest.fail.Exception):
    Container(_native()).execute("true", check=check)


def test_whoami_runs_whoami(shell):
  shell.execute.return_value = Result(0, "app", "")

  assert Container(_native()).whoami() == "app"
  assert shell.execute.call_args.args[0] == ["whoami"]


@pytest.mark.parametrize(
  ("result", "status"),
  [(Result(0, "200", ""), 200), (Result(7, "000", ""), 0)],
)
def test_http_status(shell, result, status):
  shell.execute.return_value = result

  assert Container(_native()).http_status("localhost:8080", "-k") == status

  command = shell.execute.call_args.args[0]

  assert command[:2] == ["curl", "-s"]
  assert command[-4:] == ["--max-time", "10", "-k", "localhost:8080"]


def test_http_status_fails_without_curl(shell):
  shell.execute.return_value = Result(127, "", "sh: curl: not found")

  with pytest.raises(pytest.fail.Exception, match="curl: not found"):
    Container(_native()).http_status("localhost")


def test_wait_returns_once_the_probe_passes():
  native = _native()

  assert Container(native).wait(_Probe(timeout=1.0)) is None

  native.reload.assert_not_called()


def test_wait_uses_the_probe_the_container_started_with():
  probe = _Probe(errors=[RuntimeError("not yet")], timeout=5.0)

  Container(_native(), probe=probe).wait()

  assert probe.errors == []


def test_wait_fails_with_the_probe_message_on_timeout():
  probe = _Probe(errors=[RuntimeError("not ready")] * 100, timeout=0.3)

  with pytest.raises(pytest.fail.Exception) as error:
    Container(_native()).wait(probe)

  assert "Probe was not ready within 0.3s\nLast attempt: not ready" in str(
    error.value
  )


def test_wait_timeout_overrides_the_probe_timeout():
  probe = _Probe(errors=[RuntimeError("no")] * 100, timeout=30.0)

  with pytest.raises(pytest.fail.Exception, match="within 0.2s"):
    Container(_native()).wait(probe, timeout=0.2)


def test_wait_fails_at_once_with_exit_code_and_logs_when_container_exits():
  native = _native(running=False, exit_code=3)
  probe = _Probe(errors=[RuntimeError("no")], timeout=30.0)

  with pytest.raises(pytest.fail.Exception) as error:
    Container(native).wait(probe)

  message = str(error.value)

  assert "Container exited with code 3 while waiting" in message
  assert "Probe was not ready" in message
  assert "boom" in message
  native.logs.assert_any_call(tail=Container.LOG_TAIL)


def test_wait_omits_the_log_section_when_logs_are_empty():
  native = _native(running=False, exit_code=1, logs="")

  with pytest.raises(pytest.fail.Exception) as error:
    Container(native).wait(_Probe(errors=[RuntimeError("no")]))

  assert "last 20 lines" not in str(error.value)


def test_wait_keeps_waiting_when_state_is_unavailable():
  native = _native()
  native.reload.side_effect = RuntimeError("inspect failed")
  probe = _Probe(errors=[RuntimeError("no")] * 100, timeout=0.3)

  with pytest.raises(pytest.fail.Exception, match="not ready within"):
    Container(native).wait(probe)


def test_wait_prints_full_logs_when_asked():
  printer = Mock()
  container = Container(
    _native(running=False, exit_code=2),
    shed=SimpleNamespace(container_logs=printer),
  )

  with pytest.raises(pytest.fail.Exception):
    container.wait(_Probe(errors=[RuntimeError("no")]))

  printer.assert_called_once_with("boom\n")


def test_wait_returns_the_first_truthy_value_of_a_function():
  values = iter([0, None, "ready"])

  assert Container(_native()).wait(lambda: next(values)) == "ready"


def test_wait_retries_a_function_that_raises():
  calls = iter([RuntimeError("not yet"), 5])

  def check():
    value = next(calls)

    if isinstance(value, Exception):
      raise value

    return value

  assert Container(_native()).wait(check) == 5


def test_wait_fails_when_a_function_stays_falsy():
  with pytest.raises(pytest.fail.Exception) as error:
    Container(_native()).wait(lambda: False, timeout=0.2)

  assert "Condition was not met within 0.2s\nLast attempt: False" in str(
    error.value
  )


def test_wait_without_any_probe_raises():
  with pytest.raises(ValueError, match="no probe"):
    Container(_native()).wait()


def _networked(networks, ip_address="10.0.0.9"):
  return SimpleNamespace(
    reload=lambda: None,
    network_settings=SimpleNamespace(networks=networks, ip_address=ip_address),
  )


_SESSION = SimpleNamespace(network="session")


def test_ip_prefers_the_session_network():
  native = _networked(
    {
      "other": SimpleNamespace(ip_address="10.0.0.1"),
      "session": SimpleNamespace(ip_address="10.0.0.2"),
    }
  )

  assert Container(native, shed=_SESSION).ip() == "10.0.0.2"


def test_ip_falls_back_to_the_first_network():
  native = _networked({"other": SimpleNamespace(ip_address="10.0.0.1")})

  assert Container(native, shed=_SESSION).ip() == "10.0.0.1"


def test_ip_without_a_session_uses_the_first_network():
  native = _networked({"other": SimpleNamespace(ip_address="10.0.0.1")})

  assert Container(native).ip() == "10.0.0.1"


@pytest.mark.parametrize("networks", [None, {}])
def test_ip_without_networks_uses_the_settings_address(networks):
  native = _networked(networks)

  assert Container(native, shed=_SESSION).ip() == "10.0.0.9"
