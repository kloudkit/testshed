import pytest


def test_pids_matches_running_process(shed):
  pids = shed.proc.pids("sleep")

  assert pids
  assert all(isinstance(pid, int) for pid in pids)


def test_pids_empty_for_unknown_process(shed):
  assert shed.proc.pids("no-such-process") == ()


def test_running(shed):
  assert shed.proc.running("sleep")
  assert not shed.proc.running("no-such-process")


def test_cmdline(shed):
  assert shed.proc.cmdline("sleep") == "sleep infinity"


def test_cmdline_raises_for_unknown_process(shed):
  with pytest.raises(LookupError):
    shed.proc.cmdline("no-such-process")


def test_cmdline_by_pid(shed):
  assert shed.proc.cmdline(1) == "sleep infinity"


def test_environ(shed):
  assert "PATH" in shed.proc.environ()


def test_environ_by_name(shed):
  assert shed.proc.environ("sleep") == shed.proc.environ(1)


def test_pids_full_matches_the_command_line(shed):
  assert shed.proc.pids("sleep infinity", full=True) == shed.proc.pids("sleep")
  assert shed.proc.running("sleep infinity", full=True)
  assert not shed.proc.running("sleep forever", full=True)
  assert shed.proc.cmdline("infinity", full=True).startswith("sleep")
