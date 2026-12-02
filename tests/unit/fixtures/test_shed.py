from kloudkit.testshed.core.state import ShedState


def test_returns_shed_image(shed_image):
  assert shed_image == "debian:13"


def test_shed_images_include_shed(shed_images, shed_image):
  assert shed_images["shed"] == shed_image


def test_shed_images_is_a_copy(shed_images, shed_state):
  shed_images["extra"] = "x:1"

  assert "extra" not in shed_state.images


def test_returns_shed_state(shed_state):
  assert isinstance(shed_state, ShedState)
