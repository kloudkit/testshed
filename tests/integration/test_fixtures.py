from kloudkit.testshed.docker.decorators import shed_env

import pytest


@shed_env(FROM_MARKER="marker")
def test_shed_deferred_merges_markers_and_call_envs(shed_deferred):
  container = shed_deferred(envs={"FROM_CALL": "call"})

  assert container.execute(["printenv", "FROM_MARKER"]) == "marker"
  assert container.execute(["printenv", "FROM_CALL"]) == "call"


@pytest.fixture(scope="module")
def module_container(docker_module_sidecar):
  return docker_module_sidecar(
    "alpine:3.22", command=["sleep", "infinity"], detach=True
  )


_seen = []


def test_module_sidecar_starts_once(module_container):
  _seen.append(module_container.id)


def test_module_sidecar_is_shared(module_container):
  assert _seen == [module_container.id]
