from types import SimpleNamespace
from unittest.mock import Mock

from python_on_whales.exceptions import DockerException, NoSuchContainer

from kloudkit.testshed.docker.runtime.error_handler import (
  error_handler,
  error_message,
)

import pytest


def _create_docker_error(stdout=b"", stderr=b"", return_code=1):
  return DockerException(
    command_launched=[],
    return_code=return_code,
    stdout=stdout,
    stderr=stderr,
  )


def test_stderr_message():
  error = _create_docker_error(
    stderr=b"cat: can't open '/nonexistent/file': No such file or directory\n"
  )

  expected = "cat: can't open '/nonexistent/file': No such file or directory"

  assert error_message(error) == expected


def test_stdout_message():
  error = _create_docker_error(
    return_code=127,
    stdout=b"OCI runtime exec failed: exec failed: unable to start container "
    b'process: exec: "nonexistent_command": executable file not found '
    b"in $PATH: unknown\n",
  )

  expected = (
    'exec: "nonexistent_command": executable file not found in $PATH: unknown'
  )

  assert error_message(error) == expected


def test_empty_output():
  error = _create_docker_error()

  assert error_message(error) == "Command failed"


def test_prefers_stderr():
  error = _create_docker_error(
    stdout=b"some stdout content", stderr=b"stderr error message"
  )

  assert error_message(error) == "stderr error message"


def test_handles_none_bytes():
  error = _create_docker_error(stdout=None, stderr=None)

  assert error_message(error) == "Command failed"


class _Fake:
  def __init__(self, error=None, printer=None, logs="the logs"):
    self._error = error
    self._printer = printer
    self._wrapped = SimpleNamespace(logs=lambda: logs)

  def _get(self, name):
    return self._printer if name == "container_logs" else None

  @error_handler
  def run(self):
    if self._error:
      raise self._error

    return "ok"


def test_decorator_returns_the_result():
  assert _Fake().run() == "ok"


def test_decorator_fails_with_the_docker_message():
  fake = _Fake(_create_docker_error(stderr=b"boom"))

  with pytest.raises(pytest.fail.Exception, match="boom"):
    fake.run()


def test_decorator_reraises_with_raises_true():
  fake = _Fake(_create_docker_error(stderr=b"boom"))

  with pytest.raises(DockerException):
    fake.run(raises=True)


def test_decorator_fails_on_a_missing_container():
  error = NoSuchContainer(command_launched=[], return_code=1)
  fake = _Fake(error)

  with pytest.raises(pytest.fail.Exception) as failure:
    fake.run(raises=True)

  assert str(failure.value) == str(error)


def test_decorator_prints_the_logs_on_failure():
  printer = Mock()
  fake = _Fake(_create_docker_error(stderr=b"boom"), printer=printer)

  with pytest.raises(pytest.fail.Exception):
    fake.run()

  printer.assert_called_once_with("the logs")


def test_decorator_ignores_a_failing_printer():
  printer = Mock(side_effect=RuntimeError("no logs"))
  fake = _Fake(_create_docker_error(stderr=b"boom"), printer=printer)

  with pytest.raises(pytest.fail.Exception, match="boom"):
    fake.run()
