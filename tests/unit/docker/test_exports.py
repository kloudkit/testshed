import kloudkit.testshed.docker as public
from kloudkit.testshed.docker import decorators

import pytest


@pytest.mark.parametrize("name", public.__all__)
def test_package_exports_resolve(name):
  assert getattr(public, name)


@pytest.mark.parametrize(
  "name", ["shed_config", "shed_env", "shed_volumes", "shed_mutable"]
)
def test_decorators_build_their_marker(name):
  assert getattr(decorators, name)().name == name
