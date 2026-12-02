from types import SimpleNamespace
from unittest.mock import patch

from kloudkit.testshed.docker.container import Container
from kloudkit.testshed.docker.probes.shell_probe import ShellProbe

import pytest


def test_attach_wraps_existing_container():
  native = SimpleNamespace(id="abcdef012345", name="demo")

  with patch(
    "kloudkit.testshed.docker.container.docker.container.inspect",
    return_value=native,
  ) as inspect:
    container = Container.attach("demo")

  inspect.assert_called_once_with("demo")
  assert container.wrapped is native


def test_container_repr_uses_name_and_short_id():
  native = SimpleNamespace(id="304f3eaa024d1234", name="relaxed_satoshi")
  container = Container(native)

  assert repr(container) == "Container(name='relaxed_satoshi', id='304f3eaa')"


def test_container_repr_drops_noisy_kwargs():
  native = SimpleNamespace(id="abcdef012345", name="demo")
  container = Container(native, container_logs=lambda *_: None)

  result = repr(container)

  assert "container_logs" not in result
  assert result == "Container(name='demo', id='abcdef01')"


def test_container_repr_subclass_name():
  class _WSContainer(Container):
    pass

  native = SimpleNamespace(id="abcdef012345", name="demo")

  assert (
    repr(_WSContainer(native)) == "_WSContainer(name='demo', id='abcdef01')"
  )


def test_container_repr_falls_back_to_wrapped_repr():
  native = SimpleNamespace(id=None, name=None)
  container = Container(native)

  assert repr(container) == f"Container({native!r})"


def test_wait_uses_the_probe_the_container_started_with():
  probe = ShellProbe(command="true", timeout=5.0)
  container = Container(SimpleNamespace(), probe=probe)

  with patch("kloudkit.testshed.docker.container.ReadinessCheck") as check:
    container.wait()

  assert check.call_args.args == (container, probe)
  check.return_value.wait.assert_called_once_with()


def test_wait_resolves_probe_and_timeout_like_shed_config():
  container = Container(
    SimpleNamespace(), probe=ShellProbe(command="true", timeout=5.0)
  )

  with patch("kloudkit.testshed.docker.container.ReadinessCheck") as check:
    container.wait(probe=ShellProbe(command="test -e /ready"), timeout=1.0)

  assert check.call_args.args[1] == ShellProbe(
    command="test -e /ready", timeout=1.0
  )


def test_wait_without_any_probe_raises():
  with pytest.raises(ValueError, match="no probe"):
    Container(SimpleNamespace()).wait()

  with pytest.raises(ValueError, match="no probe"):
    Container(SimpleNamespace(), probe=ShellProbe(command="true")).wait(
      probe=None
    )


def _networked(networks, ip_address="10.0.0.9"):
  return SimpleNamespace(
    reload=lambda: None,
    network_settings=SimpleNamespace(networks=networks, ip_address=ip_address),
  )


def test_ip_prefers_the_session_network():
  native = _networked(
    {
      "other": SimpleNamespace(ip_address="10.0.0.1"),
      "session": SimpleNamespace(ip_address="10.0.0.2"),
    }
  )

  assert Container(native, session_network="session").ip() == "10.0.0.2"


def test_ip_falls_back_to_the_first_network():
  native = _networked({"other": SimpleNamespace(ip_address="10.0.0.1")})

  assert Container(native, session_network="session").ip() == "10.0.0.1"


@pytest.mark.parametrize("networks", [None, {}])
def test_ip_without_networks_uses_the_settings_address(networks):
  native = _networked(networks)

  assert Container(native, session_network="session").ip() == "10.0.0.9"
