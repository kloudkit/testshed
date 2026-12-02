from pathlib import Path
from typing import Literal

from python_on_whales import docker

from kloudkit.testshed.core.images import ImageSpec

import pytest


def _build(
  image: str,
  context_path: Path,
  dockerfile: str,
  *,
  build_args: dict[str, str] | None = None,
  target: str | None = None,
  pull: bool = True,
  builder: str | None = None,
) -> None:
  print(f"Building image [{image}]")
  docker.build(
    context_path=context_path,
    file=Path(context_path) / dockerfile,
    build_args=build_args or {},
    target=target,
    builder=builder,
    load=True,
    provenance=False,
    pull=pull,
    progress="plain",
    tags=image,
  )


def init_shed_network(network: str) -> None:
  """Ensure the required Docker network exists."""

  if not docker.network.exists(network):
    docker.network.create(network)


def init_shed_image(
  image: str,
  *,
  policy: Literal["missing", "always", "never", "build"],
  context_path: Path,
  dockerfile: str = "Dockerfile",
  build_args: dict[str, str] | None = None,
  target: str | None = None,
) -> None:
  """Acquire the Docker image based on the specified pull policy."""

  def build() -> None:
    _build(
      image, context_path, dockerfile, build_args=build_args, target=target
    )

  match policy:
    case "never":
      if not docker.image.exists(image):
        raise pytest.UsageError(f"Required image [{image}] not found.")

    case "build":
      build()

    case "always":
      try:
        docker.pull(image)
      except Exception as e:
        raise pytest.UsageError(f"Pull of [{image}] failed ({e})") from e

    case "missing":
      if docker.image.exists(image):
        return

      try:
        print(f"Testing image [{image}] not found")
        print(f"Attempting to pull image [{image}]")
        docker.pull(image)
      except Exception as e:
        print(f"Pull failed ({e})")
        build()


def init_images(specs: list[ImageSpec], refs: dict[str, str]) -> None:
  """Build every declared image that has a `build`, in the given order."""

  builder = None

  for spec in specs:
    if not spec.builds:
      continue

    builder = builder or docker.context.inspect().name
    build_args = dict(spec.args)

    if spec.base:
      build_args["BASE_IMAGE"] = refs[spec.base]

    _build(
      spec.ref,
      spec.context,
      spec.dockerfile,
      build_args=build_args,
      target=spec.target,
      pull=False,
      builder=builder,
    )
