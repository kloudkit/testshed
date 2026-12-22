import re
import shlex
from dataclasses import dataclass

from python_on_whales import Container as NativeContainer
from python_on_whales.exceptions import DockerException, NoSuchContainer
from python_on_whales.utils import run

from kloudkit.testshed.core.wrapper import Wrapper


_OCI_PREFIX = re.compile(
  r"^OCI runtime exec failed:"
  r" exec failed: unable to start container process: "
)


@dataclass(frozen=True, slots=True)
class Result:
  exit_code: int
  stdout: str
  stderr: str

  @classmethod
  def from_error(cls, error: DockerException) -> "Result":
    """Build the result of a failed Docker command."""

    return cls(
      error.return_code,
      (error.stdout or "").removesuffix("\n"),
      (error.stderr or "").removesuffix("\n"),
    )

  @property
  def ok(self) -> bool:
    """Whether the command exited with `0`."""

    return self.exit_code == 0

  @property
  def output(self) -> str:
    """Stdout and stderr, joined by a newline."""

    return "\n".join(part for part in (self.stdout, self.stderr) if part)

  @property
  def failure(self) -> str:
    """The error a failed command reports, fit to show a user."""

    return (
      self.stderr.strip()
      or _OCI_PREFIX.sub("", self.stdout.strip())
      or "Command failed"
    )


class Shell(Wrapper[NativeContainer]):
  def execute(
    self,
    command: str | list[str],
    *,
    shell: str | None = None,
    user: str | None = None,
    envs: dict[str, str] | None = None,
    workdir: str | None = None,
    detach: bool = False,
    stdin: str | bytes | None = None,
  ) -> Result:
    """Run a command through a shell with `docker exec`."""

    if stdin is not None and detach:
      raise ValueError("A detached command has no stdin to write to")

    if not isinstance(command, str):
      command = shlex.join(command)

    if isinstance(stdin, str):
      stdin = stdin.encode()

    cmd = self._wrapped.docker_cmd + ["exec"]

    cmd.add_flag("--detach", detach)
    cmd.add_flag("--interactive", stdin is not None)
    cmd.add_simple_arg("--user", user)
    cmd.add_simple_arg("--workdir", workdir)
    cmd.add_args_mapping("--env", envs or {})
    cmd += [self._wrapped.id, *shlex.split(shell or "sh"), "-c", command]

    try:
      return Result(0, *run(cmd, return_stderr=True, input=stdin))
    except NoSuchContainer:
      raise
    except DockerException as error:
      return Result.from_error(error)
