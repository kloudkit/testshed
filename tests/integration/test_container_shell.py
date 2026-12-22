from kloudkit.testshed import Result

import pytest


def test_execute_runs_through_sh_by_default(shed):
  result = shed.execute("echo $0")

  assert result == "sh" or result.endswith("/sh")


def test_execute_runs_through_a_named_shell(shed):
  result = shed.execute("echo $0", shell="bash")

  assert result == "bash" or result.endswith("/bash")


def test_execute_passes_shell_flags(shed):
  assert "e" in shed.execute("echo $-", shell="bash -e")


def test_execute_quotes_a_list(shed):
  command = ["printf", "%s|", "a b", "c;d", "$HOME"]

  assert shed.execute(command) == "a b|c;d|$HOME|"


@pytest.mark.parametrize("shell", [None, "bash"])
def test_check_false_returns_the_exit_code_and_both_streams(shed, shell):
  result = shed.execute(
    "echo out; echo err >&2; exit 3", shell=shell, check=False
  )

  assert result == Result(3, "out", "err")
  assert not result.ok
  assert result.output == "out\nerr"


def test_failure_fails_the_test_with_stderr(shed):
  with pytest.raises(pytest.fail.Exception, match="the error"):
    shed.execute("echo the error >&2; exit 1")


def test_check_false_keeps_stderr_on_success(shed):
  result = shed.execute("echo warn >&2", check=False)

  assert result.ok
  assert result.stderr == "warn"


@pytest.mark.parametrize("check", [True, False])
def test_execute_passes_exec_options(shed, check):
  result = shed.execute(
    "echo $(whoami) $(pwd) $GREETING",
    check=check,
    user="nobody",
    workdir="/tmp",
    envs={"GREETING": "hi"},
  )

  assert (result if check else result.stdout) == "nobody /tmp hi"


def test_detach_returns_before_the_command_ends(shed):
  marker = "/tmp/detached-marker"

  assert shed.execute(f"sleep 1; touch {marker}", detach=True) == ""
  assert not shed.fs.exists(marker)
  assert shed.wait(lambda: shed.fs.exists(marker), timeout=10)


@pytest.mark.parametrize("data", ["a\nb", b"a\nb"])
def test_execute_writes_to_stdin(shed, data):
  assert shed.execute("cat", stdin=data) == "a\nb"


def test_execute_closes_stdin_after_writing(shed):
  assert shed.execute(["wc", "-l"], stdin="") == "0"
