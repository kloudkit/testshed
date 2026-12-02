from unittest.mock import MagicMock

from kloudkit.testshed.docker.probes.log_probe import LogProbe

import pytest


def test_pattern_is_required():
  with pytest.raises(TypeError, match="pattern"):
    LogProbe()


@pytest.mark.parametrize(
  ("pattern", "logs"),
  [
    (
      "ready to accept connections",
      "Server ready to accept connections on port 5432",
    ),
    (r"Listening on port \d+", "Listening on port 5432"),
  ],
)
def test_check_passes_when_pattern_found(pattern, logs):
  container = MagicMock()
  container.logs.return_value = logs

  LogProbe(pattern=pattern).check(container)


@pytest.mark.parametrize(
  ("pattern", "logs"),
  [
    ("ready to accept connections", "Server starting up..."),
    (r"Listening on port \d+", "Starting server"),
  ],
)
def test_check_raises_when_pattern_not_found(pattern, logs):
  container = MagicMock()
  container.logs.return_value = logs

  with pytest.raises(ValueError, match="not found in logs"):
    LogProbe(pattern=pattern).check(container)


def test_failure_message():
  probe = LogProbe(pattern="ready", timeout=20.0)

  assert probe.failure_message == (
    "Pattern 'ready' not found in container logs within 20.0s"
  )
