from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import TYPE_CHECKING


if TYPE_CHECKING:
  from kloudkit.testshed.docker.container import Container


@dataclass(slots=True)
class Probe(ABC):
  timeout: float = field(default=30.0, kw_only=True)

  @abstractmethod
  def check(self, container: "Container") -> None:
    """Single probe attempt. Raise on failure."""

  @property
  @abstractmethod
  def failure_message(self) -> str:
    """What was not ready, shown when the wait times out."""
