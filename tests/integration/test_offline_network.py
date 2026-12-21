from python_on_whales import docker

from kloudkit.testshed import HttpProbe, shed_config


def _offline(docker_sidecar, **kwargs):
  return docker_sidecar(
    image="alpine:latest", command=["sleep", "infinity"], offline=True, **kwargs
  )


def test_offline_network_is_internal_and_labeled(docker_sidecar, shed_state):
  _offline(docker_sidecar)

  network = docker.network.inspect(shed_state.offline_network)

  assert network.internal is True
  assert network.labels == shed_state.labels


def test_offline_container_joins_only_the_offline_network(
  docker_sidecar, shed_state
):
  container = _offline(docker_sidecar)
  networks = container.wrapped.network_settings.networks

  assert list(networks) == [shed_state.offline_network]
  assert container.ip() == networks[shed_state.offline_network].ip_address


def test_offline_container_cannot_reach_the_internet(docker_sidecar):
  container = _offline(docker_sidecar)

  result = container.execute(
    ["wget", "-q", "-T", "3", "-O", "/dev/null", "http://1.1.1.1"], check=False
  )

  assert not result.ok
  assert "Network unreachable" in result.failure


def test_offline_containers_reach_each_other_by_alias(docker_sidecar):
  docker_sidecar(
    image="nginx:1.27-alpine",
    offline=True,
    network_aliases=["store.internal"],
    probe=HttpProbe("localhost:80", timeout=5.0),
  )
  client = _offline(docker_sidecar)

  assert "nginx" in client.execute(
    ["wget", "-q", "-T", "3", "-O", "-", "http://store.internal"]
  )


@shed_config(offline=True)
def test_shed_config_starts_the_shed_offline(shed, shed_state):
  networks = shed.wrapped.network_settings.networks

  assert list(networks) == [shed_state.offline_network]
