import contextlib
import shlex
import time
from collections.abc import Callable
from types import EllipsisType
from typing import Any, NoReturn

from python_on_whales import Container as NativeContainer
from python_on_whales.exceptions import NoSuchContainer

from kloudkit.testshed.core.wrapper import Wrapper
from kloudkit.testshed.docker.probes.probe import Probe
from kloudkit.testshed.docker.runtime.file_system import FileSystem
from kloudkit.testshed.docker.runtime.process import Process
from kloudkit.testshed.docker.runtime.shell import (
  Result,
  describe_failure,
  docker_exec,
)

import pytest


class Container(Wrapper[NativeContainer]):
  LOG_TAIL = 20
  WAIT_TIMEOUT = 30.0

  def ip(self) -> str:
    """Retrieve the container's address on the session's network."""

    self._wrapped.reload()
    settings = self._wrapped.network_settings
    networks = settings.networks or {}
    shed = self._get("shed")
    endpoint = networks.get(shed.network if shed else None) or next(
      iter(networks.values()), None
    )

    return endpoint.ip_address if endpoint else settings.ip_address

  def whoami(self) -> str:
    """Retrieve the current user inside the container."""

    return self.execute(["whoami"])

  def env(self, name: str | None = None, **kwargs) -> dict | str | None:
    """Retrieve the environment commands see, after shell activation."""

    environ = self.proc._environ("self", **kwargs)

    return environ if name is None else environ.get(name)

  def execute(
    self,
    command: str | list[str],
    *,
    user: str | None | EllipsisType = ...,
    shell: str | None = None,
    envs: dict[str, str] | None = None,
    workdir: str | None = None,
    detach: bool = False,
    check: bool = True,
  ) -> str | Result:
    """Run a command through the container's shell."""

    defaults = self._get("exec") or {}
    shell = shell or defaults.get("shell") or "sh"

    if not isinstance(command, str):
      command = shlex.join(command)

    try:
      result = docker_exec(
        self._wrapped,
        [*shlex.split(shell), "-c", command],
        user=defaults.get("user") if user is ... else user,
        envs=envs,
        workdir=workdir,
        detach=detach,
      )
    except NoSuchContainer as error:
      self._fail(str(error))

    if not check:
      return result

    if not result.ok:
      self._fail(describe_failure(result))

    return result.stdout

  def http_status(self, url: str, *curl_args: str, timeout: float = 10) -> int:
    """Status code curl gets for `url` inside the container, `0` if none."""

    result = self.execute(
      [
        "curl",
        "-s",
        "-o",
        "/dev/null",
        "-w",
        "%{http_code}",
        "--max-time",
        str(timeout),
        *curl_args,
        url,
      ],
      check=False,
    )

    if not result.stdout.isdigit():
      self._fail(describe_failure(result))

    return int(result.stdout)

  def wait(
    self,
    check: Probe | Callable[[], Any] | None = None,
    *,
    timeout: float | None = None,
  ) -> Any:
    """Wait for a probe, or until a function returns something truthy."""

    check = self._get("probe") if check is None else check

    if check is None:
      raise ValueError("no probe to wait for: pass one, or start with one")

    if isinstance(check, Probe):
      probe = check
      timeout = probe.timeout if timeout is None else timeout
      message = probe.failure_message

      def attempt() -> bool:
        probe.check(self)

        return True

    else:
      timeout = self.WAIT_TIMEOUT if timeout is None else timeout
      message = "Condition was not met"
      attempt = check

    deadline = time.monotonic() + timeout

    while True:
      try:
        if value := attempt():
          return None if isinstance(check, Probe) else value

        detail = repr(value)
      except Exception as error:
        detail = str(error)

      exit_code = self._exit_code()

      if exit_code is not None:
        self._fail(self._exited_message(exit_code, message))

      if time.monotonic() >= deadline:
        self._fail(f"{message} within {timeout}s\nLast attempt: {detail}")

      time.sleep(0.1)

  @property
  def fs(self) -> FileSystem:
    """Higher order file system."""

    return FileSystem(self)

  @property
  def proc(self) -> Process:
    """Higher order process inspection."""

    return Process(self)

  def _exit_code(self) -> int | None:
    """Exit code of the container once it stopped, `None` while it runs."""

    try:
      self._wrapped.reload()
      state = self._wrapped.state
    except Exception:
      return None

    return None if state.running else state.exit_code

  def _exited_message(self, exit_code: int, waiting_for: str) -> str:
    """Failure message for a container that exited while being waited on."""

    message = (
      f"Container exited with code {exit_code} while waiting: {waiting_for}"
    )

    with contextlib.suppress(Exception):
      logs = self._wrapped.logs(tail=self.LOG_TAIL).rstrip()

      if logs:
        message += f"\n--- last {self.LOG_TAIL} lines of its logs ---\n{logs}"

    return message

  def _fail(self, message: str) -> NoReturn:
    """Fail the test, printing the container's logs when asked to."""

    shed = self._get("shed")

    if shed and shed.container_logs:
      with contextlib.suppress(Exception):
        shed.container_logs(self._wrapped.logs())

    pytest.fail(message, pytrace=False)

  def __repr__(self) -> str:
    name = getattr(self._wrapped, "name", None)
    cid = getattr(self._wrapped, "id", None)

    parts = []

    if name:
      parts.append(f"name={name!r}")

    if cid:
      parts.append(f"id={cid[:8]!r}")

    inner = ", ".join(parts) if parts else repr(self._wrapped)

    return f"{type(self).__name__}({inner})"
