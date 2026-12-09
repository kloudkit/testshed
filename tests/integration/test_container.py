from kloudkit.testshed import HttpProbe, Result, ShellProbe

import pytest


def test_run_string(docker_sidecar):
  result = docker_sidecar("alpine", command=["echo", "test"], detach=False)

  assert result == "test"


def test_run_to_completion_fails_the_test(docker_sidecar):
  with pytest.raises(pytest.fail.Exception, match="boom"):
    docker_sidecar(
      "alpine", command=["sh", "-c", "echo boom; exit 3"], detach=False
    )


def test_run_to_completion_check_false_returns_a_result(docker_sidecar):
  result = docker_sidecar(
    "alpine",
    command=["sh", "-c", "echo out; exit 3"],
    detach=False,
    check=False,
  )

  assert result.exit_code == 3
  assert result.stdout == "out"
  assert isinstance(result, Result)


def test_ip(docker_sidecar):
  container = docker_sidecar(
    "alpine", command=["sleep", "infinity"], detach=True
  )

  ip = container.ip()

  assert ip
  assert all(part.isdigit() for part in ip.split("."))


def test_whoami(docker_sidecar):
  container = docker_sidecar(
    "alpine", command=["sleep", "infinity"], detach=True
  )

  assert container.whoami() == "root"


def test_readiness_timeout(docker_sidecar):
  container = docker_sidecar(
    "alpine", command=["sleep", "infinity"], detach=True
  )

  with pytest.raises(pytest.fail.Exception) as exc_info:
    container.wait(HttpProbe("http://unreachable", timeout=0.1))

  assert "http://unreachable" in str(exc_info.value)
  assert "0.1s" in str(exc_info.value)


def test_env_returns_the_shell_environment(shed):
  environ = shed.env(envs={"MULTI": "a\nb", "EMPTY": ""})

  assert environ["PATH"]
  assert environ["MULTI"] == "a\nb"
  assert environ["EMPTY"] == ""


def test_env_returns_one_value(shed):
  assert shed.env("HOME") == "/root"
  assert shed.env("HOME", user="nobody") == "/nonexistent"
  assert shed.env("NOT_SET") is None


def test_wait_polls_a_probe_mid_test(shed):
  shed.execute("(sleep 1; touch /tmp/ready) > /dev/null 2>&1 &")

  shed.wait(ShellProbe("test -e /tmp/ready"), timeout=10.0)


def test_wait_returns_what_a_function_found(shed):
  shed.execute("(sleep 1; echo up > /tmp/fn-ready) > /dev/null 2>&1 &")

  def ready():
    return shed.execute("cat /tmp/fn-ready", check=False).stdout

  assert shed.wait(ready, timeout=10.0) == "up"
