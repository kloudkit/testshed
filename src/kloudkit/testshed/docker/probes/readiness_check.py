import contextlib
import time
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from kloudkit.testshed.docker.probes.probe import Probe


if TYPE_CHECKING:
  from kloudkit.testshed.docker.container import Container


class ReadinessCheck:
  LOG_TAIL = 20
  TIMEOUT = 30.0

  def __init__(
    self,
    container: "Container",
    check: Probe | Callable[[], Any],
    *,
    timeout: float | None = None,
    message: str | None = None,
  ):
    self._container: Container = container
    self._check = check

    if isinstance(check, Probe):
      self._message = message or check.failure_message
      self._timeout = check.timeout if timeout is None else timeout
    else:
      self._message = message or "Condition was not met"
      self._timeout = self.TIMEOUT if timeout is None else timeout

  def wait(self) -> Any:
    """Retry the check until it passes, and return what it returned."""

    deadline = time.monotonic() + self._timeout

    while True:
      try:
        if value := self._attempt():
          return value

        detail = repr(value)
      except Exception as error:
        detail = str(error)

      exit_code = self._exit_code()

      if exit_code is not None:
        self._container._fail(self._exited_message(exit_code))

      if time.monotonic() >= deadline:
        self._container._fail(
          f"{self._message} within {self._timeout}s\nLast attempt: {detail}"
        )

      time.sleep(0.1)

  def _attempt(self) -> Any:
    """Run the check once; a probe passes when it does not raise."""

    if not isinstance(self._check, Probe):
      return self._check()

    self._check.check(self._container)

    return True

  def _exit_code(self) -> int | None:
    """Exit code of the container once it stopped, `None` while it runs."""

    try:
      self._container.reload()
      state = self._container.state
    except Exception:
      return None

    return None if state.running else state.exit_code

  def _exited_message(self, exit_code: int) -> str:
    """Failure message for a container that exited while being waited on."""

    message = (
      f"Container exited with code {exit_code} while waiting: {self._message}"
    )

    with contextlib.suppress(Exception):
      logs = self._container.logs(tail=self.LOG_TAIL).rstrip()

      if logs:
        message += f"\n--- last {self.LOG_TAIL} lines of its logs ---\n{logs}"

    return message
