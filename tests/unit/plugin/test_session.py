from unittest.mock import Mock

from kloudkit.testshed.plugin.session import pytest_keyboard_interrupt


def test_keyboard_interrupt_prints_the_cleanup_notice(capsys):
  pytest_keyboard_interrupt(Mock())

  assert capsys.readouterr().out == (
    "\n🛑 Test session interrupted."
    " Cleanup has started and might take a moment...\n"
  )
