import re
from dataclasses import dataclass

from python_on_whales import Container as NativeContainer
from python_on_whales.exceptions import DockerException, NoSuchContainer
from python_on_whales.utils import run


_OCI_PREFIX = re.compile(
  r"^OCI runtime exec failed:"
  r" exec failed: unable to start container process: "
)


@dataclass(frozen=True, slots=True)
class Result:
  exit_code: int
  stdout: str
  stderr: str

  @property
  def ok(self) -> bool:
    """Whether the command exited with `0`."""

    return self.exit_code == 0

  @property
  def output(self) -> str:
    """Stdout and stderr, joined by a newline."""

    return "\n".join(part for part in (self.stdout, self.stderr) if part)


def result_of(error: DockerException) -> Result:
  """Turn a failed Docker command into its `Result`."""

  return Result(
    error.return_code,
    (error.stdout or "").removesuffix("\n"),
    (error.stderr or "").removesuffix("\n"),
  )


def describe_failure(result: Result) -> str:
  """Describe a failed command with a clean, user-facing message."""

  return (
    result.stderr.strip()
    or _OCI_PREFIX.sub("", result.stdout.strip())
    or "Command failed"
  )


def docker_exec(
  container: NativeContainer,
  argv: list[str],
  *,
  user: str | None = None,
  envs: dict[str, str] | None = None,
  workdir: str | None = None,
  detach: bool = False,
) -> Result:
  """Run `docker exec` and keep the exit code, stdout and stderr."""

  cmd = container.docker_cmd + ["exec"]

  cmd.add_flag("--detach", detach)
  cmd.add_simple_arg("--user", user)
  cmd.add_simple_arg("--workdir", workdir)
  cmd.add_args_mapping("--env", envs or {})
  cmd += [container.id, *argv]

  try:
    return Result(0, *run(cmd, return_stderr=True))
  except NoSuchContainer:
    raise
  except DockerException as error:
    return result_of(error)
