from unittest.mock import Mock

from kloudkit.testshed.plugin.markers import _MARKERS, register

import pytest


def test_register_adds_every_marker():
  config = Mock(spec=pytest.Config)

  register(config)

  assert [c.args for c in config.addinivalue_line.call_args_list] == [
    ("markers", marker) for marker in _MARKERS
  ]
  assert [marker.split("(")[0] for marker in _MARKERS] == [
    "shed_config",
    "shed_env",
    "shed_volumes",
    "shed_mutable",
  ]
