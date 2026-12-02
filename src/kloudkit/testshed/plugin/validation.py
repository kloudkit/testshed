import pytest


def _raise(message: str):
  raise pytest.UsageError(message)


def validate_config(config: pytest.Config) -> None:
  """Validate required pytest configuration options."""

  if config.inipath is None:
    _raise("TestShed needs a pytest config file to resolve its paths from")

  shed_image = config.getoption("shed_image")

  if not shed_image:
    _raise(
      "TestShed requires --shed-image to be specified when --shed is enabled"
    )

  _, at, digest = shed_image.partition("@")
  _, colon, tag = shed_image.rsplit("/", 1)[-1].rpartition(":")

  if not (digest if at else colon and tag):
    _raise(
      f"--shed-image [{shed_image}] needs a tag or digest"
      " (e.g. ghcr.io/acme/app:tests or ghcr.io/acme/app@sha256:…)"
    )

  for item in config.getoption("shed_build_arg") or []:
    if not item.partition("=")[0]:
      _raise(f"--shed-build-arg [{item}] needs a KEY (KEY or KEY=VALUE)")
