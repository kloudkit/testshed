from unittest.mock import Mock, patch

from kloudkit.testshed.plugin.configure import pytest_configure
from kloudkit.testshed.plugin.markers import _MARKER, register

import pytest


def test_register_adds_the_shed_marker():
  config = Mock(spec=pytest.Config)

  register(config)

  config.addinivalue_line.assert_called_once_with("markers", _MARKER)
  assert _MARKER.startswith("shed(")


@pytest.mark.parametrize("shed", [True, False])
def test_configure_registers_the_marker_with_or_without_shed(shed):
  config = Mock(spec=pytest.Config)
  config.getoption.return_value = shed

  with patch("kloudkit.testshed.plugin.configure.start") as start:
    pytest_configure(config)

  config.addinivalue_line.assert_called_once_with("markers", _MARKER)
  assert start.called is shed
