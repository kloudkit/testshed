from dataclasses import dataclass
from typing import Self

import pytest


@dataclass(frozen=True, slots=True)
class ContainerConfig:
  envs: dict[str, str]
  volumes: tuple[str, ...]
  args: dict[str, str]
  test_name: str
  mutable: bool = False

  @property
  def has_overrides(self) -> bool:
    """If the test asked for a container of its own."""

    return bool(self.envs or self.volumes or self.args or self.mutable)

  def to_dict(self) -> dict:
    """Return a plain dict with merged configs."""

    return dict(
      envs=self.envs,
      volumes=self.volumes,
      test_name=self.test_name,
      **self.args,
    )

  def merge(
    self,
    *,
    envs: dict | None = None,
    volumes: tuple | None = None,
    args: dict | None = None,
  ) -> Self:
    """Return a new config with call-time overrides merged in."""

    return type(self)(
      envs={**self.envs, **(envs or {})},
      volumes=self.volumes + tuple(volumes or ()),
      args={**self.args, **(args or {})},
      mutable=self.mutable,
      test_name=self.test_name,
    )

  @classmethod
  def create(cls, request: pytest.FixtureRequest) -> Self:
    """Merge the `shed` markers of a test, from its module down to itself."""

    envs, volumes, args, mutable = {}, (), {}, False

    for marker in reversed(list(request.node.iter_markers("shed"))):
      settings = dict(marker.kwargs)

      envs = {**envs, **settings.pop("envs", {})}
      volumes += tuple(settings.pop("volumes", ()))
      mutable = settings.pop("mutable", False) or mutable
      args = {**args, **settings}

    return cls(
      envs=envs,
      volumes=volumes,
      args=args,
      mutable=mutable,
      test_name=request.node.nodeid,
    )
