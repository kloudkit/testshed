# Probes

A probe holds a container back until it's ready, so the test doesn't race its startup.
If it isn't ready in time, the test fails with what the probe waited for.

## Built-In Probes

Import them from `kloudkit.testshed`.

| Probe                                       | Ready when                                         |
| ------------------------------------------- | -------------------------------------------------- |
| `HttpProbe(url, command="curl")`            | `<command> <url>` exits 0 inside the container.    |
| `LogProbe(pattern)`                         | The regex matches the container's logs.            |
| `ShellProbe(command)`                       | The command exits 0 inside the container.          |

- Every probe takes `timeout` *(keyword-only, seconds, 30 by default)* and retries every
  100 ms. An attempt that hangs runs past `timeout`; bound it in the command *(`curl -m 5`)*.
- With curl, any HTTP status counts, because curl exits 0 on a 500. Use `command="curl -f"`
  to require a success, and `command="wget -qO-"` when the image has no curl.
- `LogProbe` searches with `re.search`: escape brackets and dots you mean literally.
- `ShellProbe` takes a string or a list and runs it like `execute`.

## Where Probes Go

```python
from kloudkit.testshed import HttpProbe, ShellProbe, shed_config


@shed_config(probe=HttpProbe("localhost:8080/healthz"))
def test_app(shed):
  ...


def test_db(docker_sidecar):
  docker_sidecar(
    "postgres:16-alpine",
    envs={"POSTGRES_PASSWORD": "secret"},
    probe=ShellProbe("pg_isready -U postgres"),
  )
```

Set the probe for every `shed` container in `shed_container_defaults`.
A sidecar without a probe is handed over as soon as Docker starts it.

## Against the Default Probe

What a test passes decides what happens to the default probe:

- **A probe:** it replaces the default whole; nothing carries over, so restate the URL.
- **`probe=None`:** no probe for this container.
- **`timeout=` alone:** keeps the default probe and waits longer:

```python
@shed_config(timeout=90.0)
def test_slow_boot(shed):
  ...
```

`timeout` as a container argument wins over the probe's own `timeout`.

## Wait Mid-Test

```python
shed.wait()                                                  # the container's own probe
shed.wait(timeout=90)                                        # own probe, longer
shed.wait(ShellProbe("test -e /tmp/ready"), timeout=60)
shed.wait(LogProbe(r"reindex done"))
pid = shed.wait(lambda: shed.proc.pids("dockerd"), timeout=30)
shed.wait(lambda: shed.fs.exists("/tmp/done"), message="The job never finished")
```

It retries like a startup probe and fails early when the container exits.
A probe uses its own `timeout` unless `timeout=` is given.
A function with no arguments is retried until it returns something truthy, which `wait`
returns; an exception counts as not yet, and it waits 30 s unless `timeout=` is given.
On timeout the test fails with the last attempt in its message.
Give every function wait a `message=`: without one, the failure reads only
`Condition was not met within 30.0s`, so two waits in one test can't be told apart.
`shed_attach` containers and ones started with `probe=None` need a probe or a function passed
in.

## Custom Probes

Subclass `Probe` with a `check` that raises until the container is ready and a
`failure_message` for the timeout:

```python
from dataclasses import dataclass

from kloudkit.testshed import Probe


@dataclass(slots=True)
class FileProbe(Probe):
  path: str = "/tmp/ready"

  def check(self, container):
    if not container.execute(["test", "-e", self.path], check=False).ok:
      raise FileNotFoundError(self.path)

  @property
  def failure_message(self):
    return f"{self.path} did not appear"
```

Inside `check`, run commands with `check=False` and raise when the result isn't `ok`
*(`raise RuntimeError(result.failure)`)*: a plain `execute` fails the test on the first
failed attempt instead of retrying.
Leave the timeout out of `failure_message`: TestShed adds `within <timeout>s`.

## When a Probe Times Out

The test fails with the probe's message, such as
`URL [localhost:8080/health] was not reachable within 30.0s`, and its last attempt.
Rerun with `--shed-container-logs` to see what the container printed.
A container that exits first fails the test at once, with its exit code and the last 20 lines
of its logs.
Common causes:

- The image has no `curl` for `HttpProbe`.
- The service listens on another port, or only on another interface.
- The container exited: a crash, or an image whose command finishes.
- A dedicated container lost an env var it needs, because markers drop the default `envs`.
