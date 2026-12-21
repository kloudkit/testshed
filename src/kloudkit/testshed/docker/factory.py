from dataclasses import replace

from python_on_whales import docker
from python_on_whales.exceptions import DockerException

from kloudkit.testshed.core.bootstrap import init_offline_network
from kloudkit.testshed.core.state import ShedState
from kloudkit.testshed.docker.container import Container
from kloudkit.testshed.docker.probes.probe import Probe
from kloudkit.testshed.docker.runtime.cleanup import Cleanup
from kloudkit.testshed.docker.runtime.shell import Result
from kloudkit.testshed.docker.volumes.volume_manager import VolumeManager

import pytest


class Factory:
  def __init__(self, state: ShedState):
    self._containers: list[Container] = []
    self._volume_manager = VolumeManager(state)
    self._cleanup = Cleanup(state)
    self._state = state

  def __call__(self, *args, **kwargs) -> Container | str | Result:
    """Delegate to `build`."""

    return self.build(*args, **kwargs)

  def build(
    self,
    image: str,
    *,
    detach: bool = True,
    check: bool = True,
    probe: Probe | None = None,
    timeout: float | None = None,
    container_class: type[Container] | None = None,
    test_name: str | None = None,
    offline: bool = False,
    **kwargs,
  ) -> Container | str | Result:
    """Start a container, or run one to completion with `detach=False`."""

    exec_defaults = kwargs.pop("exec", None)
    image = self._state.images.get(image, image)
    options = {
      "labels": self._prepare_labels(test_name),
      "networks": self._resolve_networks(offline, kwargs.pop("networks", None)),
      "volumes": self._volume_manager.normalize(kwargs.pop("volumes", [])),
      **kwargs,
    }

    if not detach:
      return self._run_to_completion(image, check=check, **options)

    if probe and timeout is not None:
      probe = replace(probe, timeout=timeout)

    container = (container_class or Container)(
      docker.run(image, detach=True, **options),
      shed=self._state,
      probe=probe,
      exec=exec_defaults,
    )

    self._containers.append(container)

    if probe:
      container.wait()

    return container

  def _resolve_networks(
    self, offline: bool, networks: list[str] | None
  ) -> list[str]:
    """Pick the networks to join: the given ones, offline or the session's."""

    if not offline:
      return [self._state.network] if networks is None else networks

    if networks is not None:
      raise pytest.UsageError("Pass either `offline=True` or `networks`.")

    init_offline_network(self._state.offline_network, self._state.labels)

    return [self._state.offline_network]

  def _run_to_completion(
    self, image: str, *, check: bool, **options
  ) -> str | Result:
    """Run a container until it exits and keep what it printed."""

    try:
      result = Result(0, docker.run(image, remove=True, **options), "")
    except DockerException as error:
      result = Result.from_error(error)

    if not check:
      return result

    if not result.ok:
      pytest.fail(result.failure, pytrace=False)

    return result.stdout

  def _prepare_labels(self, test_name: str | None) -> dict:
    """Prepare labels to track Docker container instance."""

    labels = self._state.labels

    if test_name:
      labels["com.kloudkit.testshed.test"] = test_name

    return labels

  def cleanup(self) -> None:
    """Force-remove all containers started during test-cases."""

    self._cleanup.run(self._containers)

    self._volume_manager.cleanup()
