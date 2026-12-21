import os
import secrets
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Self


def _generate_instance_key(project_name: str) -> str:
  """Generate a unique instance identifier for containers and networks."""

  xdist_worker = os.getenv("PYTEST_XDIST_WORKER")
  random_suffix = secrets.token_hex(4)

  instance_parts = filter(
    None,
    ["testshed", project_name, random_suffix, xdist_worker],
  )

  return "-".join(instance_parts)


@dataclass(slots=True)
class ShedState:
  instance_key: str
  image: str
  src_path: Path
  stubs_path: Path
  container_logs: Callable[[str], None] | None
  images: dict[str, str] = field(default_factory=dict)

  @property
  def labels(self) -> dict[str, str]:
    """Labels for tracking Docker containers."""

    return {"com.kloudkit.testshed": self.instance_key}

  @property
  def network(self) -> str:
    """Network name for Docker containers."""

    return self.instance_key

  @property
  def offline_network(self) -> str:
    """Internal network name for containers without internet access."""

    return f"{self.instance_key}-offline"

  @classmethod
  def create(
    cls,
    project_name: str,
    image: str,
    src_path: Path,
    stubs_path: Path,
    container_logs: Callable[[str], None] | None,
    images: dict[str, str] | None = None,
  ) -> Self:
    """Create a ShedState instance with a dynamic instance key."""

    return cls(
      instance_key=_generate_instance_key(project_name),
      image=image,
      src_path=src_path,
      stubs_path=stubs_path,
      container_logs=container_logs,
      images={"shed": image, **(images or {})},
    )
