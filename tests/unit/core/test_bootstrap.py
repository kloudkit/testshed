from pathlib import Path
from unittest.mock import patch

from kloudkit.testshed.core import bootstrap
from kloudkit.testshed.core.images import ImageSpec

import pytest


@pytest.mark.parametrize(
  ("dockerfile", "expected"),
  [
    ({}, "/ctx/Dockerfile"),
    ({"dockerfile": "test.dockerfile"}, "/ctx/test.dockerfile"),
  ],
)
@patch("kloudkit.testshed.core.bootstrap.docker")
def test_build_resolves_the_dockerfile_in_the_context(
  docker, dockerfile, expected
):
  bootstrap.init_shed_image(
    "img:tag", policy="build", context_path=Path("/ctx"), **dockerfile
  )

  assert docker.build.call_args.kwargs["file"] == Path(expected)


@patch("kloudkit.testshed.core.bootstrap.docker")
def test_build_always_builds_and_loads_without_provenance(docker):
  docker.image.exists.return_value = True

  bootstrap.init_shed_image(
    "img:tag",
    policy="build",
    context_path=Path("/ctx"),
    build_args={"VERSION": "1"},
    target="runtime",
  )

  kwargs = docker.build.call_args.kwargs

  assert kwargs["build_args"] == {"VERSION": "1"}
  assert kwargs["target"] == "runtime"
  assert kwargs["load"] is True
  assert kwargs["provenance"] is False
  assert kwargs["pull"] is True


@patch("kloudkit.testshed.core.bootstrap.docker")
def test_missing_uses_a_local_image(docker):
  docker.image.exists.return_value = True

  bootstrap.init_shed_image("img:tag", policy="missing", context_path=Path("/"))

  docker.pull.assert_not_called()
  docker.build.assert_not_called()


@patch("kloudkit.testshed.core.bootstrap.docker")
def test_missing_pulls_an_absent_image(docker):
  docker.image.exists.return_value = False

  bootstrap.init_shed_image("img:tag", policy="missing", context_path=Path("/"))

  docker.pull.assert_called_once_with("img:tag")
  docker.build.assert_not_called()


@patch("kloudkit.testshed.core.bootstrap.docker")
def test_missing_builds_when_the_pull_fails(docker):
  docker.image.exists.return_value = False
  docker.pull.side_effect = RuntimeError("denied")

  bootstrap.init_shed_image(
    "img:tag",
    policy="missing",
    context_path=Path("/"),
    build_args={"VERSION": "1"},
    target="runtime",
  )

  kwargs = docker.build.call_args.kwargs

  assert kwargs["build_args"] == {"VERSION": "1"}
  assert kwargs["target"] == "runtime"


@patch("kloudkit.testshed.core.bootstrap.docker")
def test_always_pulls_and_never_builds(docker):
  docker.image.exists.return_value = True

  bootstrap.init_shed_image("img:tag", policy="always", context_path=Path("/"))

  docker.pull.assert_called_once_with("img:tag")
  docker.build.assert_not_called()


@patch("kloudkit.testshed.core.bootstrap.docker")
def test_always_reports_a_failed_pull(docker):
  docker.pull.side_effect = RuntimeError("denied")

  with pytest.raises(pytest.UsageError, match=r"Pull of \[img:tag\] failed"):
    bootstrap.init_shed_image(
      "img:tag", policy="always", context_path=Path("/")
    )


@patch("kloudkit.testshed.core.bootstrap.docker")
def test_never_requires_a_local_image(docker):
  docker.image.exists.return_value = False

  with pytest.raises(pytest.UsageError, match=r"Required image \[img:tag\]"):
    bootstrap.init_shed_image("img:tag", policy="never", context_path=Path("/"))

  docker.pull.assert_not_called()


@patch("kloudkit.testshed.core.bootstrap.docker")
def test_never_accepts_a_local_image(docker):
  docker.image.exists.return_value = True

  bootstrap.init_shed_image("img:tag", policy="never", context_path=Path("/"))

  docker.pull.assert_not_called()
  docker.build.assert_not_called()


@patch("kloudkit.testshed.core.bootstrap.docker")
def test_init_images_builds_overlays_on_their_base(docker):
  docker.context.inspect.return_value.name = "default"

  specs = [
    ImageSpec(name="cache", ref="redis:7.4"),
    ImageSpec(
      name="app-test",
      ref="testshed/app-test:abc",
      base="shed",
      context=Path("/ctx"),
      dockerfile="app-test.dockerfile",
      args={"TEST_CA": "ca.crt"},
      target="test",
    ),
  ]

  bootstrap.init_images(specs, {"shed": "app:tests", "cache": "redis:7.4"})

  docker.build.assert_called_once()

  kwargs = docker.build.call_args.kwargs

  assert kwargs["tags"] == "testshed/app-test:abc"
  assert kwargs["file"] == Path("/ctx/app-test.dockerfile")
  assert kwargs["build_args"] == {
    "TEST_CA": "ca.crt",
    "BASE_IMAGE": "app:tests",
  }
  assert kwargs["target"] == "test"
  assert kwargs["builder"] == "default"
  assert kwargs["pull"] is False
  assert kwargs["load"] is True


@patch("kloudkit.testshed.core.bootstrap.docker")
def test_init_images_without_base_sets_no_base_image(docker):
  bootstrap.init_images(
    [ImageSpec(name="mock", ref="testshed/mock:abc", context=Path("/ctx"))],
    {"shed": "app:tests"},
  )

  assert "BASE_IMAGE" not in docker.build.call_args.kwargs["build_args"]


@patch("kloudkit.testshed.core.bootstrap.docker")
def test_init_images_with_aliases_only_touches_nothing(docker):
  bootstrap.init_images([ImageSpec(name="cache", ref="redis:7.4")], {})

  docker.build.assert_not_called()
  docker.context.inspect.assert_not_called()


@patch("kloudkit.testshed.core.bootstrap.docker")
def test_init_images_chains_bases_and_inspects_the_builder_once(docker):
  specs = [
    ImageSpec(name="mock", ref="testshed/mock:abc", context=Path("/m")),
    ImageSpec(
      name="mock-seeded",
      ref="testshed/mock-seeded:abc",
      base="mock",
      context=Path("/s"),
    ),
    ImageSpec(
      name="cache-seeded",
      ref="testshed/cache-seeded:abc",
      base="cache",
      context=Path("/c"),
    ),
  ]
  refs = {
    "shed": "app:tests",
    "cache": "redis:7.4",
    **{spec.name: spec.ref for spec in specs},
  }

  bootstrap.init_images(specs, refs)

  bases = [
    call.kwargs["build_args"].get("BASE_IMAGE")
    for call in docker.build.call_args_list
  ]

  assert bases == [None, "testshed/mock:abc", "redis:7.4"]
  docker.context.inspect.assert_called_once()
