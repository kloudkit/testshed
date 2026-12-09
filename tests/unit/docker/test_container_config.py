from unittest.mock import Mock

from kloudkit.testshed.docker.container_config import ContainerConfig

import pytest


def _config(envs=None, volumes=(), args=None, mutable=False):
  return ContainerConfig(
    envs=envs or {},
    volumes=volumes,
    args=args or {},
    mutable=mutable,
    test_name="test_fn",
  )


def _request(*kwargs):
  request = Mock()
  request.node.nodeid = "test_module::test_function"
  request.node.iter_markers.return_value = [Mock(kwargs=k) for k in kwargs]

  return request


@pytest.mark.parametrize(
  ("config", "expected"),
  [
    (_config(), False),
    (_config(envs={"KEY": "value"}), True),
    (_config(volumes=("/path/to/volume",)), True),
    (_config(args={"key": "value"}), True),
    (_config(mutable=True), True),
  ],
)
def test_has_overrides(config, expected):
  assert config.has_overrides == expected


def test_to_dict():
  config = _config(
    envs={"ENV_VAR": "value"},
    volumes=("/vol1", "/vol2"),
    args={"arg1": "val1", "arg2": "val2"},
    mutable=True,
  )

  assert config.to_dict() == {
    "envs": {"ENV_VAR": "value"},
    "volumes": ("/vol1", "/vol2"),
    "test_name": "test_fn",
    "arg1": "val1",
    "arg2": "val2",
  }


def test_create_with_no_markers():
  request = _request()

  config = ContainerConfig.create(request)

  request.node.iter_markers.assert_called_once_with("shed")
  assert config == ContainerConfig(
    envs={},
    volumes=(),
    args={},
    mutable=False,
    test_name="test_module::test_function",
  )


def test_create_merges_from_the_module_down_to_the_test():
  module = {"envs": {"A": "module", "B": "module"}, "volumes": ("/m",)}
  request = _request(
    {"envs": {"A": "test"}},
    {"volumes": ("/t",), "timeout": 5},
    {**module, "timeout": 90, "image": "x"},
  )

  config = ContainerConfig.create(request)

  assert config.envs == {"A": "test", "B": "module"}
  assert config.volumes == ("/m", "/t")
  assert config.args == {"timeout": 5, "image": "x"}
  assert module == {"envs": {"A": "module", "B": "module"}, "volumes": ("/m",)}


def test_create_reads_mutable_apart_from_the_docker_options():
  config = ContainerConfig.create(_request({"mutable": True}))

  assert config.mutable is True
  assert config.args == {}
  assert config.has_overrides


def test_merge_with_no_overrides():
  config = _config(envs={"A": "1"}, volumes=("/v1",), args={"x": "y"})

  merged = config.merge()

  assert merged.envs == {"A": "1"}
  assert merged.volumes == ("/v1",)
  assert merged.args == {"x": "y"}
  assert merged.test_name == "test_fn"


def test_merge_envs_override_and_add():
  config = _config(envs={"A": "1", "B": "2"}, volumes=(), args={})

  merged = config.merge(envs={"B": "overridden", "C": "3"})

  assert merged.envs == {"A": "1", "B": "overridden", "C": "3"}
  assert merged.test_name == "test_fn"


def test_merge_volumes_concatenate():
  config = _config(envs={}, volumes=("/v1",), args={})

  merged = config.merge(volumes=("/v2", "/v3"))

  assert merged.volumes == ("/v1", "/v2", "/v3")


def test_merge_args_override():
  config = _config(envs={}, volumes=(), args={"a": "1", "b": "2"})

  merged = config.merge(args={"b": "overridden", "c": "3"})

  assert merged.args == {"a": "1", "b": "overridden", "c": "3"}
