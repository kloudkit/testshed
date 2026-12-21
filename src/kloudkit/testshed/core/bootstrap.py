from typing import Literal

from python_on_whales import docker
from python_on_whales.utils import run

from kloudkit.testshed.core.images import ImageSpec

import pytest


def _build(
  spec: ImageSpec,
  *,
  args: dict[str, str],
  pull: bool,
  builder: str | None = None,
) -> None:
  print(f"Building image [{spec.ref}]")
  docker.build(
    context_path=spec.context,
    file=spec.context / spec.dockerfile,
    build_args=args,
    target=spec.target,
    builder=builder,
    load=True,
    provenance=False,
    pull=pull,
    progress="plain",
    tags=spec.ref,
  )


def init_shed_network(network: str, labels: dict[str, str]) -> None:
  """Ensure the required Docker network exists."""

  if not docker.network.exists(network):
    docker.network.create(network, labels=labels)


def init_offline_network(network: str, labels: dict[str, str]) -> None:
  """Ensure the internal network, which has no route out, exists."""

  if docker.network.exists(network):
    return

  label_args = [
    arg
    for key, value in labels.items()
    for arg in ("--label", f"{key}={value}")
  ]

  # python_on_whales has no `internal` option, and `--opt` does not set one.
  run(
    [
      *docker.client_config.docker_cmd,
      "network",
      "create",
      "--internal",
      *label_args,
      network,
    ]
  )


def init_shed_image(
  spec: ImageSpec, policy: Literal["missing", "always", "never", "build"]
) -> None:
  """Acquire the shed image based on the pull policy."""

  match policy:
    case "never":
      if not docker.image.exists(spec.ref):
        raise pytest.UsageError(f"Required image [{spec.ref}] not found.")

    case "build":
      _build(spec, args=spec.args, pull=True)

    case "always":
      try:
        docker.pull(spec.ref)
      except Exception as e:
        raise pytest.UsageError(f"Pull of [{spec.ref}] failed ({e})") from e

    case "missing":
      if docker.image.exists(spec.ref):
        return

      try:
        print(f"Testing image [{spec.ref}] not found")
        print(f"Attempting to pull image [{spec.ref}]")
        docker.pull(spec.ref)
      except Exception as e:
        print(f"Pull failed ({e})")
        _build(spec, args=spec.args, pull=True)


def init_images(specs: list[ImageSpec], refs: dict[str, str]) -> None:
  """Build every declared image that has a `build`, in the given order."""

  builder = None

  for spec in specs:
    if not spec.builds:
      continue

    builder = builder or docker.context.inspect().name
    base = {"BASE_IMAGE": refs[spec.base]} if spec.base else {}

    _build(spec, args={**spec.args, **base}, pull=False, builder=builder)
