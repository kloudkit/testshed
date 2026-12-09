from kloudkit.testshed.core.wrapper import Wrapper


class Process(Wrapper["Container"]):
  def _read(self, field: str) -> dict[int, str]:
    """Read `/proc/<pid>/<field>` for every process, by PID."""

    output = self._wrapped.execute(
      f"tail -n +1 /proc/[0-9]*/{field}", check=False
    ).stdout
    entries = (
      entry.partition(f"/{field} <==")
      for entry in output.split("==> /proc/")[1:]
    )

    return {
      int(pid): value.replace("\0", " ").strip() for pid, _, value in entries
    }

  def _pid(self, target: int | str, full: bool) -> int:
    """Resolve a PID, or the first PID matching a process name."""

    if isinstance(target, int):
      return target

    pids = self.pids(target, full=full)

    if not pids:
      raise LookupError(f"no running process named {target!r}")

    return pids[0]

  def _environ(self, pid: int | str, **kwargs) -> dict[str, str]:
    """Read `/proc/<pid>/environ` as a dict."""

    raw = self._wrapped.execute(f"cat /proc/{pid}/environ", **kwargs)

    return dict(entry.partition("=")[::2] for entry in raw.split("\0") if entry)

  def pids(self, name: str, *, full: bool = False) -> tuple[int, ...]:
    """Retrieve PIDs by process name, or by command line with `full=True`."""

    if full:
      matches = (p for p, cmd in self._read("cmdline").items() if name in cmd)
    else:
      matches = (p for p, comm in self._read("comm").items() if comm == name)

    return tuple(sorted(matches))

  def running(self, name: str, *, full: bool = False) -> bool:
    """Check whether a process named `name` is running."""

    return bool(self.pids(name, full=full))

  def cmdline(self, target: int | str, *, full: bool = False) -> str:
    """Retrieve the space-joined command line of a PID or process name."""

    pid = self._pid(target, full)

    return self._wrapped.execute(
      f"tr '\\0' ' ' < /proc/{pid}/cmdline"
    ).removesuffix(" ")

  def environ(
    self, target: int | str = 1, *, full: bool = False, **kwargs
  ) -> dict[str, str]:
    """Retrieve the environment of a PID or process name as a dict."""

    return self._environ(self._pid(target, full), **kwargs)
