import argparse

import pytest


def pytest_addoption(parser: pytest.Parser) -> None:
  """Define CLI options for TestShed."""

  parser.addoption(
    "--shed",
    action=argparse.BooleanOptionalAction,
    default=False,
    help="Enable TestShed; --no-shed turns it off over addopts.",
  )

  parser.addoption(
    "--shed-image",
    action="store",
    default=None,
    metavar="IMAGE",
    help="Docker image with a tag or digest (e.g. ghcr.io/acme/app:tests).",
  )

  parser.addoption(
    "--shed-pull-policy",
    action="store",
    choices=["missing", "always", "never", "build"],
    default="missing",
    metavar="POLICY",
    help="How the image is acquired: missing, always, never or build.",
  )

  parser.addoption(
    "--shed-build-context",
    action="store",
    default=None,
    metavar="DIR",
    help="Docker build context, relative to the pytest config file.",
  )

  parser.addoption(
    "--shed-dockerfile",
    action="store",
    default="Dockerfile",
    metavar="FILE",
    help="Dockerfile path relative to the build context.",
  )

  parser.addoption(
    "--shed-build-target",
    action="store",
    default=None,
    metavar="STAGE",
    help="Dockerfile stage to build.",
  )

  parser.addoption(
    "--shed-build-arg",
    action="append",
    default=[],
    metavar="KEY[=VALUE]",
    help="Build argument; a bare KEY takes its value from the environment.",
  )

  parser.addoption(
    "--shed-src-dir",
    action="store",
    default="src",
    metavar="DIR",
    help="Source directory (relative to pytest.ini).",
  )

  parser.addoption(
    "--shed-stubs-dir",
    action="store",
    default="tests/stubs",
    metavar="DIR",
    help="Directory for test stubs (relative to pytest.ini).",
  )

  parser.addoption(
    "--shed-skip-bootstrap",
    action="store_true",
    default=False,
    help="Skip Docker bootstrapping (useful for unit tests).",
  )

  parser.addoption(
    "--shed-container-logs",
    action="store_true",
    default=False,
    help="Print container logs on failure.",
  )
