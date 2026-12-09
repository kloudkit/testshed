from kloudkit.testshed.plugin.markers import register as register_markers
from kloudkit.testshed.plugin.startup import start

import pytest


def pytest_configure(config: pytest.Config) -> None:
  """Register the `shed` marker, and start TestShed when `--shed` is set."""

  register_markers(config)

  if config.getoption("shed"):
    start(config)
