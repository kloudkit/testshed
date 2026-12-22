import shlex
from unittest.mock import Mock

from python_on_whales.client_config import Command
from python_on_whales.exceptions import DockerException, NoSuchContainer

from kloudkit.testshed.docker.runtime.shell import Result, Shell

import pytest


def _error(stdout=b"", stderr=b"", return_code=1, kind=DockerException):
  return kind(
    command_launched=[],
    return_code=return_code,
    stdout=stdout,
    stderr=stderr,
  )


def _shell():
  return Shell(Mock(id="abc", docker_cmd=Command(["docker"])))


@pytest.fixture
def run(monkeypatch):
  run = Mock(return_value=("", ""))

  monkeypatch.setattr("kloudkit.testshed.docker.runtime.shell.run", run)

  return run


@pytest.mark.parametrize(("exit_code", "ok"), [(0, True), (1, False)])
def test_result_ok(exit_code, ok):
  assert Result(exit_code, "", "").ok is ok


@pytest.mark.parametrize(
  ("stdout", "stderr", "expected"),
  [
    ("out", "err", "out\nerr"),
    ("out", "", "out"),
    ("", "err", "err"),
    ("", "", ""),
  ],
)
def test_result_output_joins_the_streams(stdout, stderr, expected):
  assert Result(1, stdout, stderr).output == expected


def test_result_from_error_keeps_the_code_and_streams():
  assert Result.from_error(_error(b"out\n", b"err\n", 3)) == Result(
    3, "out", "err"
  )


def test_result_from_error_handles_missing_streams():
  assert Result.from_error(_error(None, None)) == Result(1, "", "")


def test_failure_uses_stderr():
  result = Result(1, "", "cat: can't open '/nope': No such file\n")

  assert result.failure == "cat: can't open '/nope': No such file"


def test_failure_strips_the_oci_prefix_from_stdout():
  result = Result(
    127,
    "OCI runtime exec failed: exec failed: unable to start container "
    'process: exec: "nope": executable file not found in $PATH: unknown\n',
    "",
  )

  assert result.failure == (
    'exec: "nope": executable file not found in $PATH: unknown'
  )


def test_failure_prefers_stderr():
  assert Result(1, "some stdout", "the error").failure == "the error"


def test_failure_without_output():
  assert Result(1, "", "").failure == "Command failed"


def test_execute_builds_the_command(run):
  run.return_value = ("out", "err")

  result = _shell().execute(
    "true",
    shell="bash -l",
    user="app",
    envs={"A": "1"},
    workdir="/w",
    detach=True,
  )

  assert result == Result(0, "out", "err")
  assert run.call_args.args[0] == [
    "docker",
    "exec",
    "--detach",
    "--user",
    "app",
    "--workdir",
    "/w",
    "--env",
    "A=1",
    "abc",
    "bash",
    "-l",
    "-c",
    "true",
  ]


def test_execute_runs_through_sh_without_options(run):
  _shell().execute("echo hi")

  assert run.call_args.args[0] == [
    "docker",
    "exec",
    "abc",
    "sh",
    "-c",
    "echo hi",
  ]


def test_execute_quotes_a_list_command(run):
  command = ["printf", "%s|", "a b", "c;d"]

  _shell().execute(command)

  assert run.call_args.args[0][-1] == shlex.join(command)


def test_execute_returns_a_failed_result(run):
  run.side_effect = _error(b"", b"boom\n", 2)

  assert _shell().execute("false") == Result(2, "", "boom")


def test_execute_raises_for_a_missing_container(run):
  run.side_effect = _error(kind=NoSuchContainer)

  with pytest.raises(NoSuchContainer):
    _shell().execute("true")


@pytest.mark.parametrize("data", ["a\nb\n", b"a\nb\n"])
def test_execute_writes_stdin_through_an_interactive_exec(run, data):
  _shell().execute("cat", stdin=data)

  assert run.call_args.args[0][:3] == ["docker", "exec", "--interactive"]
  assert run.call_args.kwargs["input"] == b"a\nb\n"


def test_execute_without_stdin_is_not_interactive(run):
  _shell().execute("cat")

  assert "--interactive" not in run.call_args.args[0]
  assert run.call_args.kwargs["input"] is None


def test_execute_rejects_stdin_for_a_detached_command(run):
  with pytest.raises(ValueError, match="no stdin"):
    _shell().execute("cat", detach=True, stdin="a")

  run.assert_not_called()
