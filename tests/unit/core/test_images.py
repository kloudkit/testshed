from pathlib import Path

from kloudkit.testshed.core.images import ImageSpec, load_images

import pytest


def _load(tmp_path: Path, toml: str) -> list[ImageSpec]:
  (tmp_path / "pyproject.toml").write_text(toml)

  return load_images(tmp_path)


def _by_name(specs: list[ImageSpec]) -> dict[str, ImageSpec]:
  return {spec.name: spec for spec in specs}


def test_no_pyproject_declares_nothing(tmp_path):
  assert load_images(tmp_path) == []


def test_pyproject_without_table_declares_nothing(tmp_path):
  assert _load(tmp_path, "[project]\nname = 'x'\n") == []


def test_alias_keeps_its_reference(tmp_path):
  (spec,) = _load(
    tmp_path, '[tool.testshed.images.cache]\nimage = "redis:7.4"\n'
  )

  assert spec == ImageSpec(name="cache", ref="redis:7.4")
  assert not spec.builds


def test_build_as_a_path_is_the_context(tmp_path):
  (spec,) = _load(
    tmp_path,
    '[tool.testshed.images.app-test]\nfrom = "shed"\nbuild = "tests"\n',
  )

  assert spec.builds
  assert spec.base == "shed"
  assert spec.context == (tmp_path / "tests").resolve()
  assert spec.dockerfile == "Dockerfile"
  assert spec.ref.startswith("testshed/app-test:")


def test_build_table(tmp_path):
  (spec,) = _load(
    tmp_path,
    """
[tool.testshed.images.db.build]
context = "tests/db"
dockerfile = "db.dockerfile"
target = "seeded"
args = { SEED_FILE = "seed.sql" }
""",
  )

  assert spec.context == (tmp_path / "tests/db").resolve()
  assert spec.dockerfile == "db.dockerfile"
  assert spec.target == "seeded"
  assert spec.args == {"SEED_FILE": "seed.sql"}


def test_build_context_defaults_to_the_config_folder(tmp_path):
  (spec,) = _load(
    tmp_path,
    '[tool.testshed.images.mock]\nbuild = { dockerfile = "mock.dockerfile" }\n',
  )

  assert spec.context == tmp_path.resolve()


def test_overlay_tags_are_stable_and_differ_per_project(tmp_path):
  toml = '[tool.testshed.images.app-test]\nbuild = "."\n'
  first = tmp_path / "one"
  second = tmp_path / "two"
  first.mkdir()
  second.mkdir()

  assert _load(first, toml)[0].ref == _load(first, toml)[0].ref
  assert _load(first, toml)[0].ref != _load(second, toml)[0].ref


def test_from_may_name_a_later_entry(tmp_path):
  specs = _load(
    tmp_path,
    """
[tool.testshed.images.mock-seeded]
from = "mock"
build = "seeded"

[tool.testshed.images.mock]
build = "mock"
""",
  )

  assert [spec.name for spec in specs] == ["mock", "mock-seeded"]


def test_from_may_name_an_alias(tmp_path):
  specs = _by_name(
    _load(
      tmp_path,
      """
[tool.testshed.images.cache]
image = "redis:7.4"

[tool.testshed.images.cache-seeded]
from = "cache"
build = "cache"
""",
    )
  )

  assert specs["cache-seeded"].base == "cache"


@pytest.mark.parametrize(
  ("toml", "message"),
  [
    (
      "[tool.testshed]\nimage = 'x:1'\n",
      r"tool.testshed: unknown key\(s\) image",
    ),
    (
      "[tool.testshed.images.db]\nimage = 'x:1'\nports = 1\n",
      r"unknown key\(s\) ports",
    ),
    (
      "[tool.testshed.images.db]\nbuild = { dockerfle = 'x' }\n",
      r"unknown key\(s\) dockerfle",
    ),
    ("[tool.testshed]\nimages = 'x'\n", "images must be a table"),
    ("[tool.testshed.images]\ndb = 'redis:7'\n", "images.db must be a table"),
    ("[tool.testshed.images.db]\nfrom = 1\nbuild = '.'\n", "db.from must be"),
    ("[tool.testshed.images.db]\nbuild = { context = 1 }\n", "context must be"),
    ("[tool.testshed.images.db]\nbuild = { target = 1 }\n", "target must be"),
    ("[tool.testshed.images.db]\nbuild = { args = 'x' }\n", "must be strings"),
    ("[tool.testshed.images.db]\nfrom = 'db'\nbuild = '.'\n", "`from` cycle"),
    ("[tool.testshed.images.db]\n", "set `image` or `build`"),
    ("[tool.testshed.images.db]\nimage = 'x:1'\nbuild = '.'\n", "not both"),
    (
      "[tool.testshed.images.db]\nimage = 'x:1'\nfrom = 'shed'\n",
      "`from` needs `build`",
    ),
    ("[tool.testshed.images.db]\nimage = ''\n", "non-empty string"),
    ("[tool.testshed.images.db]\nbuild = 1\n", "a path or a table"),
    ("[tool.testshed.images.Db]\nimage = 'x:1'\n", "lowercase"),
    ("[tool.testshed.images.shed]\nimage = 'x:1'\n", "`shed` is reserved"),
    (
      "[tool.testshed.images.db]\nbuild = { args = { DEBUG = true } }\n",
      "must be strings",
    ),
    (
      "[tool.testshed.images.db]\nbuild = { args = { BASE_IMAGE = 'x' } }\n",
      "BASE_IMAGE is set from `from`",
    ),
    (
      "[tool.testshed.images.db]\nfrom = 'nope'\nbuild = '.'\n",
      r"unknown image \[nope\]",
    ),
    (
      (
        "[tool.testshed.images.a]\nfrom = 'b'\nbuild = '.'\n"
        "[tool.testshed.images.b]\nfrom = 'a'\nbuild = '.'\n"
      ),
      "`from` cycle",
    ),
  ],
)
def test_invalid_config(tmp_path, toml, message):
  with pytest.raises(pytest.UsageError, match=message):
    _load(tmp_path, toml)
