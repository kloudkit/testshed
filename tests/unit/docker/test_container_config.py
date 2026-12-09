from unittest.mock import Mock

from kloudkit.testshed.docker.container_config import ContainerConfig

import pytest


@pytest.mark.parametrize(
  ("envs", "volumes", "args", "expected"),
  [
    ({}, (), {}, False),
    ({"KEY": "value"}, (), {}, True),
    ({}, ("/path/to/volume",), {}, True),
    ({}, (), {"key": "value"}, True),
  ],
)
def test_has_overrides(envs, volumes, args, expected):
  config = ContainerConfig(
    envs=envs, volumes=volumes, args=args, test_name="test_example"
  )

  assert config.has_overrides == expected


def test_to_dict():
  config = ContainerConfig(
    envs={"ENV_VAR": "value"},
    volumes=("/vol1", "/vol2"),
    args={"arg1": "val1", "arg2": "val2"},
    test_name="test_example",
  )

  result = config.to_dict()

  assert result == {
    "envs": {"ENV_VAR": "value"},
    "volumes": ("/vol1", "/vol2"),
    "test_name": "test_example",
    "arg1": "val1",
    "arg2": "val2",
  }


def test_mutable_is_an_override():
  config = ContainerConfig(
    envs={}, volumes=(), args={}, test_name="test_example", mutable=True
  )

  assert config.has_overrides


def _request(*kwargs):
  request = Mock()
  request.node.nodeid = "test_module::test_function"
  request.node.iter_markers.return_value = [Mock(kwargs=k) for k in kwargs]

  return request


def test_create_with_no_markers():
  config = ContainerConfig.create(_request())

  assert config.envs == {}
  assert config.volumes == ()
  assert config.args == {}
  assert config.mutable is False
  assert config.test_name == "test_module::test_function"


def test_create_merges_from_the_module_down_to_the_test():
  module = {"envs": {"A": "module", "B": "module"}, "volumes": ("/m",)}
  request = _request(
    {"envs": {"A": "test"}},
    {"volumes": ("/t",), "timeout": 5},
    {**module, "timeout": 90, "image": "x"},
  )

  config = ContainerConfig.create(request)

  request.node.iter_markers.assert_called_once_with("shed")
  assert config.envs == {"A": "test", "B": "module"}
  assert config.volumes == ("/m", "/t")
  assert config.args == {"timeout": 5, "image": "x"}
  assert module == {"envs": {"A": "module", "B": "module"}, "volumes": ("/m",)}


def test_create_reads_mutable_apart_from_the_docker_options():
  config = ContainerConfig.create(_request({"mutable": True}))

  assert config.mutable is True
  assert config.args == {}


def test_merge_with_no_overrides():
  config = ContainerConfig(
    envs={"A": "1"}, volumes=("/v1",), args={"x": "y"}, test_name="test_fn"
  )

  merged = config.merge()

  assert merged.envs == {"A": "1"}
  assert merged.volumes == ("/v1",)
  assert merged.args == {"x": "y"}
  assert merged.test_name == "test_fn"


def test_merge_envs_override_and_add():
  config = ContainerConfig(
    envs={"A": "1", "B": "2"}, volumes=(), args={}, test_name="test_fn"
  )

  merged = config.merge(envs={"B": "overridden", "C": "3"})

  assert merged.envs == {"A": "1", "B": "overridden", "C": "3"}
  assert merged.test_name == "test_fn"


def test_merge_volumes_concatenate():
  config = ContainerConfig(
    envs={}, volumes=("/v1",), args={}, test_name="test_fn"
  )

  merged = config.merge(volumes=("/v2", "/v3"))

  assert merged.volumes == ("/v1", "/v2", "/v3")


def test_merge_args_override():
  config = ContainerConfig(
    envs={}, volumes=(), args={"a": "1", "b": "2"}, test_name="test_fn"
  )

  merged = config.merge(args={"b": "overridden", "c": "3"})

  assert merged.args == {"a": "1", "b": "overridden", "c": "3"}


def test_merge_keeps_mutable():
  config = ContainerConfig(
    envs={}, volumes=(), args={}, test_name="test_fn", mutable=True
  )

  assert config.merge(envs={"A": "1"}).mutable is True
