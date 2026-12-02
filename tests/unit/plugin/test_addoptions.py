import argparse
from unittest.mock import Mock

from kloudkit.testshed.plugin.addoptions import pytest_addoption

import pytest


def _options() -> dict[str, dict]:
  parser = Mock(spec=pytest.Parser)

  pytest_addoption(parser)

  return {c.args[0]: c.kwargs for c in parser.addoption.call_args_list}


def test_all_options_registered():
  assert list(_options()) == [
    "--shed",
    "--shed-image",
    "--shed-pull-policy",
    "--shed-build-context",
    "--shed-dockerfile",
    "--shed-build-target",
    "--shed-build-arg",
    "--shed-src-dir",
    "--shed-stubs-dir",
    "--shed-skip-bootstrap",
    "--shed-container-logs",
  ]


def test_shed_option_defaults():
  calls = _options()

  assert calls["--shed"]["default"] is False
  assert calls["--shed"]["action"] is argparse.BooleanOptionalAction


def test_shed_pull_policy_choices():
  calls = _options()

  assert calls["--shed-pull-policy"]["choices"] == [
    "missing",
    "always",
    "never",
    "build",
  ]
  assert calls["--shed-pull-policy"]["default"] == "missing"


def test_shed_build_options():
  calls = _options()

  assert calls["--shed-build-arg"]["action"] == "append"
  assert calls["--shed-build-arg"]["default"] == []
  assert calls["--shed-build-target"]["default"] is None
  assert calls["--shed-build-context"]["default"] is None


def test_shed_path_defaults():
  calls = _options()

  assert calls["--shed-src-dir"]["default"] == "src"
  assert calls["--shed-stubs-dir"]["default"] == "tests/stubs"
  assert calls["--shed-dockerfile"]["default"] == "Dockerfile"


def test_boolean_options_are_store_true():
  calls = _options()

  assert calls["--shed-skip-bootstrap"]["action"] == "store_true"
  assert calls["--shed-container-logs"]["action"] == "store_true"
