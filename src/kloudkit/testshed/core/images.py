import hashlib
import re
import tomllib
from dataclasses import dataclass, field
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

import pytest


_NAME = re.compile(r"[a-z0-9]+(?:[._-][a-z0-9]+)*")
_ENTRY_KEYS = {"image", "from", "build"}
_BUILD_KEYS = {"context", "dockerfile", "args", "target"}


@dataclass(frozen=True, slots=True)
class ImageSpec:
  name: str
  ref: str
  base: str | None = None
  context: Path | None = None
  dockerfile: str = "Dockerfile"
  args: dict[str, str] = field(default_factory=dict)
  target: str | None = None

  @property
  def builds(self) -> bool:
    """Whether the image is built rather than used as-is."""

    return self.context is not None


def _raise(message: str):
  raise pytest.UsageError(f"[tool.testshed] {message}")


def _check_keys(where: str, table: dict, allowed: set[str]) -> None:
  if unknown := sorted(set(table) - allowed):
    _raise(
      f"{where}: unknown key(s) {', '.join(unknown)}"
      f" (allowed: {', '.join(sorted(allowed))})"
    )


def _string(where: str, value) -> str:
  if not isinstance(value, str) or not value:
    _raise(f"{where} must be a non-empty string")

  return value


def _read(root: Path) -> dict:
  path = root / "pyproject.toml"

  if not path.is_file():
    return {}

  with path.open("rb") as file:
    settings = tomllib.load(file).get("tool", {}).get("testshed", {})

  _check_keys("tool.testshed", settings, {"images"})

  images = settings.get("images", {})

  if not isinstance(images, dict):
    _raise("tool.testshed.images must be a table")

  return images


def _build_args(where: str, args) -> dict[str, str]:
  if not isinstance(args, dict) or not all(
    isinstance(value, str) for value in args.values()
  ):
    _raise(f'{where} values must be strings (e.g. DEBUG = "true")')

  if "BASE_IMAGE" in args:
    _raise(f"{where}: BASE_IMAGE is set from `from`")

  return args


def _spec(name: str, entry, root: Path, suffix: str) -> ImageSpec:
  where = f"images.{name}"

  if not isinstance(entry, dict):
    _raise(f"{where} must be a table")

  if name == "shed" or not _NAME.fullmatch(name):
    _raise(
      f"{where}: names are lowercase letters, digits and [._-],"
      " and `shed` is reserved"
    )

  _check_keys(where, entry, _ENTRY_KEYS)

  build = entry.get("build")

  if build is None:
    if "from" in entry:
      _raise(f"{where}: `from` needs `build`")

    if "image" not in entry:
      _raise(f"{where}: set `image` or `build`")

    return ImageSpec(name=name, ref=_string(f"{where}.image", entry["image"]))

  if "image" in entry:
    _raise(f"{where}: set `image` or `build`, not both")

  if isinstance(build, str):
    build = {"context": build}

  if not isinstance(build, dict):
    _raise(f"{where}.build must be a path or a table")

  _check_keys(f"{where}.build", build, _BUILD_KEYS)

  target = build.get("target")
  base = entry.get("from")

  return ImageSpec(
    name=name,
    ref=f"testshed/{name}:{suffix}",
    base=None if base is None else _string(f"{where}.from", base),
    context=(
      root / _string(f"{where}.build.context", build.get("context", "."))
    ).resolve(),
    dockerfile=_string(
      f"{where}.build.dockerfile", build.get("dockerfile", "Dockerfile")
    ),
    args=_build_args(f"{where}.build.args", build.get("args", {})),
    target=None if target is None else _string(f"{where}.build.target", target),
  )


def load_images(root: Path) -> list[ImageSpec]:
  """Read `[tool.testshed.images]`, in the order the images must be built."""

  suffix = hashlib.sha256(str(root.resolve()).encode()).hexdigest()[:12]
  specs = {
    name: _spec(name, entry, root, suffix)
    for name, entry in _read(root).items()
  }

  graph = {}

  for spec in specs.values():
    if spec.base not in (None, "shed", *specs):
      _raise(f"images.{spec.name}.from: unknown image [{spec.base}]")

    graph[spec.name] = {spec.base} - {None, "shed"}

  try:
    order = list(TopologicalSorter(graph).static_order())
  except CycleError as error:
    _raise(f"`from` cycle: {' -> '.join(error.args[1])}")

  return [specs[name] for name in order]
