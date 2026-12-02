import pytest


def pytest_configure(config: pytest.Config) -> None:
  """Start TestShed when `--shed` is set, importing Docker only then."""

  if not config.getoption("shed"):
    return

  from kloudkit.testshed.plugin.startup import start

  start(config)
