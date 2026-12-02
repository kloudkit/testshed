from kloudkit.testshed.core.state import ShedState
from kloudkit.testshed.docker.container_config import ContainerConfig
from kloudkit.testshed.docker.probes.probe import Probe

import pytest


@pytest.fixture(scope="session")
def shed_state(request: pytest.FixtureRequest) -> ShedState:
  """TestShed state configuration."""

  return request.config.shed


@pytest.fixture(scope="session")
def shed_container_defaults():
  """Container configuration defaults."""

  return {}


@pytest.fixture(scope="session")
def shed_image(shed_state: ShedState) -> str:
  """Fully-qualified Docker testing image for test runs."""

  return shed_state.image


@pytest.fixture(scope="session")
def shed_images(shed_state: ShedState) -> dict[str, str]:
  """Image references by name, `shed` included."""

  return dict(shed_state.images)


@pytest.fixture(scope="session")
def shed_default(shed_image, docker_session_sidecar, shed_container_defaults):
  """Reusable container instance with configurable defaults."""

  return docker_session_sidecar(
    **{
      "image": shed_image,
      "test_name": "shed_default",
      **shed_container_defaults,
    }
  )


@pytest.fixture
def shed_factory(shed_image, docker_sidecar, shed_container_defaults):
  """Callable factory for spinning up containers with configurable defaults."""

  def _wrapper(**kwargs):
    probe = Probe.resolve(
      shed_container_defaults.get("probe"), kwargs.pop("probe", ...)
    )

    return docker_sidecar(
      **{
        "image": shed_image,
        **shed_container_defaults,
        **kwargs,
        "probe": probe,
      }
    )

  return _wrapper


def _make_deferred_deploy(config: ContainerConfig, factory):
  """Build the deferred-deploy callable returned by `shed_deferred`."""

  def _deploy(*, envs=None, volumes=None, **kwargs):
    return factory(
      **config.merge(envs=envs, volumes=volumes, args=kwargs).to_dict()
    )

  return _deploy


@pytest.fixture
def shed_deferred(request: pytest.FixtureRequest):
  """Callable that deploys a container when invoked."""

  return _make_deferred_deploy(
    ContainerConfig.create(request),
    request.getfixturevalue("shed_factory"),
  )


@pytest.fixture
def shed(request: pytest.FixtureRequest):
  """Reuses default or creates new based on markers."""

  config = ContainerConfig.create(request)
  mutable = request.node.get_closest_marker("shed_mutable")

  if not (config.has_overrides or mutable):
    return request.getfixturevalue("shed_default")

  shed_factory = request.getfixturevalue("shed_factory")

  return shed_factory(**config.to_dict())
