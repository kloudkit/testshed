import contextlib
from unittest.mock import Mock

from kloudkit.testshed.utils.terminal import print_container_logs


def _config(capman=None):
  config = Mock()
  config.pluginmanager.getplugin.return_value = capman

  return config


def test_empty_logs_print_nothing():
  config = _config(capman=Mock())

  print_container_logs(config, "")

  config.get_terminal_writer.assert_not_called()
  config.pluginmanager.getplugin.assert_not_called()


def test_suspends_and_resumes_capture_around_the_logs():
  capman = Mock()
  config = _config(capman=capman)

  print_container_logs(config, "line\n")

  capman.suspend_global_capture.assert_called_once_with(in_=False)
  capman.resume_global_capture.assert_called_once()
  config.get_terminal_writer.return_value.write.assert_called_once_with(
    "line\n"
  )


def test_adds_a_newline_only_when_missing():
  ended = _config()
  unended = _config()

  print_container_logs(ended, "line\n")
  print_container_logs(unended, "line")

  assert ended.get_terminal_writer.return_value.line.call_count == 1
  assert unended.get_terminal_writer.return_value.line.call_count == 2


def test_resumes_capture_when_writing_fails():
  capman = Mock()
  config = _config(capman=capman)
  config.get_terminal_writer.return_value.write.side_effect = OSError

  with contextlib.suppress(OSError):
    print_container_logs(config, "line")

  capman.resume_global_capture.assert_called_once()
