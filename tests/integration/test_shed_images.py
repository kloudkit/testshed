from kloudkit.testshed.docker.decorators import shed_config


def test_overlay_builds_on_the_shed_image(docker_sidecar):
  output = docker_sidecar(
    "overlay",
    command=["cat", "/marker", "/etc/debian_version"],
    detach=False,
  )

  marker, debian_version = output.splitlines()

  assert marker == "from-overlay"
  assert debian_version.startswith("13")


def test_shed_images_lists_the_overlay(shed_images):
  assert shed_images["overlay"].startswith("testshed/overlay:")


@shed_config(image="overlay")
def test_shed_runs_a_named_image(shed):
  assert shed.execute(["cat", "/marker"]) == "from-overlay"
