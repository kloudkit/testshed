from kloudkit.testshed.core.state import ShedState
from kloudkit.testshed.docker.container import Container
from kloudkit.testshed.docker.probes.probe import Probe
from kloudkit.testshed.docker.runtime.cleanup import Cleanup
from kloudkit.testshed.docker.volumes.volume_manager import VolumeManager


class Factory:
  def __init__(self, state: ShedState):
    self._containers: list[Container] = []
    self._volume_manager = VolumeManager(state)
    self._cleanup = Cleanup(state)
    self._state = state

  def __call__(self, *args, **kwargs) -> Container | str:
    """Delegate to `build`."""

    return self.build(*args, **kwargs)

  def build(
    self,
    image: str,
    *,
    detach: bool = True,
    probe: Probe | None = None,
    timeout: float | None = None,
    container_class: type[Container] | None = None,
    test_name: str | None = None,
    **kwargs,
  ) -> Container | str:
    """Create a Docker container to use in test-cases."""

    container_class = container_class or Container
    probe = Probe.resolve(probe, ..., timeout)

    container = container_class.run(
      self._state.images.get(image, image),
      remove=not detach,
      labels=self._prepare_labels(test_name),
      detach=detach,
      networks=kwargs.pop("networks", [self._state.network]),
      volumes=self._volume_manager.normalize(kwargs.pop("volumes", [])),
      container_logs=self._state.container_logs,
      probe=probe,
      session_network=self._state.network,
      **kwargs,
    )

    if isinstance(container, str):
      return container

    self._containers.append(container)

    if probe:
      container.wait()

    return container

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
