import kloudkit.testshed as public
from kloudkit.testshed import shed_config, shed_env, shed_mutable, shed_volumes

import pytest


@pytest.mark.parametrize("name", public.__all__)
def test_package_exports_resolve(name):
  assert getattr(public, name)


@pytest.mark.parametrize(
  ("mark", "kwargs"),
  [
    (shed_config(image="x", timeout=90), {"image": "x", "timeout": 90}),
    (shed_env(A="1"), {"envs": {"A": "1"}}),
    (shed_volumes(("a", "/b")), {"volumes": (("a", "/b"),)}),
    (shed_mutable(), {"mutable": True}),
  ],
)
def test_decorators_set_the_shed_marker(mark, kwargs):
  assert mark.name == "shed"
  assert mark.kwargs == kwargs
