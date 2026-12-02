import pytest


@pytest.fixture(scope="session")
def shed_container_defaults():
  return {"image": "overlay", "command": ["sleep", "infinity"], "detach": True}


def test_defaults_choose_the_image(shed_factory):
  assert shed_factory().execute(["cat", "/marker"]) == "from-overlay"


def test_a_call_overrides_the_default_image(shed_factory, shed_image):
  container = shed_factory(image=shed_image)

  assert not container.fs.exists("/marker")
