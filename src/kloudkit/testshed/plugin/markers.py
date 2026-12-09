import pytest


_MARKER = (
  "shed(**settings): give the test its own `shed` container, set through"
  " shed_config, shed_env, shed_volumes and shed_mutable"
)


def register(config: pytest.Config) -> None:
  """Register the `shed` marker the decorators set."""

  config.addinivalue_line("markers", _MARKER)
