import shlex
from dataclasses import dataclass
from typing import TYPE_CHECKING

from kloudkit.testshed.docker.probes.probe import Probe
from kloudkit.testshed.docker.runtime.shell import describe_failure


if TYPE_CHECKING:
  from kloudkit.testshed.docker.container import Container


@dataclass(slots=True)
class HttpProbe(Probe):
  url: str
  command: str = "curl"

  def check(self, container: "Container") -> None:
    """Single probe attempt. Raise on failure."""

    result = container.execute(
      f"{self.command} {shlex.quote(self.url)}", check=False
    )

    if not result.ok:
      raise RuntimeError(describe_failure(result))

  @property
  def failure_message(self) -> str:
    """What was not ready, shown when the wait times out."""

    return f"URL [{self.url}] was not reachable"
