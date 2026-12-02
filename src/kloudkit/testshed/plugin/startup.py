import os
from functools import partial
from pathlib import Path

from kloudkit.testshed.core.bootstrap import (
  init_images,
  init_shed_image,
  init_shed_network,
)
from kloudkit.testshed.core.images import load_images
from kloudkit.testshed.core.state import ShedState
from kloudkit.testshed.docker.runtime.cleanup import Cleanup
from kloudkit.testshed.plugin import session
from kloudkit.testshed.plugin.fixtures import register as register_fixtures
from kloudkit.testshed.plugin.markers import register as register_markers
from kloudkit.testshed.plugin.validation import validate_config
from kloudkit.testshed.utils.terminal import print_container_logs

import pytest


_SKIP_BOOTSTRAP = (
  "shed_skip_bootstrap",
  "collectonly",
  "help",
  "showfixtures",
  "markers",
)


def _resolve_path(option: str, config: pytest.Config) -> Path:
  directory = config.getoption(f"shed_{option}") or "."

  return (config.inipath.parent / directory).resolve()


def _build_args(config: pytest.Config) -> dict[str, str]:
  build_args = {}

  for item in config.getoption("shed_build_arg") or []:
    key, separator, value = item.partition("=")

    if separator:
      build_args[key] = value
    elif key in os.environ:
      build_args[key] = os.environ[key]

  return build_args


def start(config: pytest.Config) -> None:
  """Bootstrap Docker image and network used in tests."""

  validate_config(config)
  register_markers(config)
  register_fixtures(config)

  container_logs = (
    partial(print_container_logs, config)
    if config.getoption("shed_container_logs")
    else None
  )

  specs = load_images(config.inipath.parent)

  state = ShedState.create(
    project_name=config.inipath.parent.name,
    image=config.getoption("shed_image"),
    src_path=_resolve_path("src_dir", config),
    stubs_path=_resolve_path("stubs_dir", config),
    container_logs=container_logs,
    images={spec.name: spec.ref for spec in specs},
  )

  config.shed = state

  if any(config.getoption(name) for name in _SKIP_BOOTSTRAP):
    return

  init_shed_network(state.network)
  config.add_cleanup(partial(Cleanup(state).run, network=True))
  config.pluginmanager.register(session)

  if os.getenv("PYTEST_XDIST_WORKER"):
    return

  init_shed_image(
    state.image,
    policy=config.getoption("shed_pull_policy"),
    context_path=_resolve_path("build_context", config),
    dockerfile=config.getoption("shed_dockerfile"),
    build_args=_build_args(config),
    target=config.getoption("shed_build_target"),
  )

  init_images(specs, state.images)
