---
name: testshed
description: Write, fix and review pytest tests that run against real Docker containers and Playwright browsers with TestShed (the `testshed` package, imported as `kloudkit.testshed`). Use when a pytest config passes `--shed`, when tests use the `shed`, `shed_deferred`, `docker_sidecar`, `shed_attach` or `playwright_browser` fixtures or the `@shed_env`, `@shed_config`, `@shed_volumes` or `@shed_mutable` markers, or when asked to add container-based integration tests to a Python project.
license: MIT
compatibility: Needs Python 3.11+, pytest 9+, TestShed 0.2.0+ and a Docker daemon the test run can reach.
metadata:
  author: kloudkit
  homepage: https://testshed.kloudkit.com
---

# TestShed

TestShed is a pytest plugin that hands tests a running Docker container, or a Playwright
browser, as a fixture.
It gets the image, waits for the container to be ready and removes everything when the test
ends.

The full documentation is at <https://testshed.kloudkit.com>.
For anything this skill doesn't cover, fetch <https://testshed.kloudkit.com/llms.txt> (an index
of every page, each available as raw Markdown) or
<https://testshed.kloudkit.com/llms-full.txt> (every page in one file).

## Before You Write

1. Find the pytest config (`pyproject.toml` `[tool.pytest.ini_options]`, `pytest.ini`,
   `tox.ini` or `setup.cfg`) and read its `addopts`.
   TestShed does nothing without `--shed`, and needs `--shed-image`.
   If either is missing, set TestShed up first: see [setup](references/setup.md).
2. Read every `conftest.py` on the way to the test file.
   Note any `shed_container_defaults` override *(the default probe, envs, `exec` user and
   shell, and container class)* and any project fixture that wraps a TestShed one *(such as
   `app = shed`)*.
   Use the project's wrappers where they exist.
3. Find the stubs directory *(`--shed-stubs-dir`, `tests/stubs` by default)*: relative volume
   sources resolve against it.
4. Read two or three existing tests near the one you're writing and match their imports,
   naming and helpers.

## How TestShed Works

- **One shed image per session:** `--shed-image` with a tag or digest
  *(`ghcr.io/acme/app:tests`)*. TestShed pulls or builds it before the first test, as
  `--shed-pull-policy` says. More images, used as-is or built on top of it, are declared by
  name in `[tool.testshed.images]` of `pyproject.toml`.
- **One network per session:** every container TestShed starts joins it, so containers reach
  each other. Under pytest-xdist each worker gets its own.
- **Shared by default:** `shed` with no TestShed marker returns one container shared by the
  whole session *(`shed_default`)*, started with `shed_container_defaults`.
- **Dedicated on demand:** any TestShed marker on a test gives it its own container, removed
  when the test ends.
- **Ready before use:** a container with a probe isn't handed to the test until the probe
  passes.
- **Cleaned up:** everything TestShed starts is removed, even when a test fails.
  Containers brought in with `shed_attach` are never removed.

## Pick the Fixture

| The test needs to…                                      | Use                                                    |
| ------------------------------------------------------- | ------------------------------------------------------ |
| Check something without changing the container          | `shed`                                                 |
| Change the container *(write files, install, kill)*     | `shed` with `@shed_mutable()`                          |
| Start the image with other env vars, files or arguments | `shed` with `@shed_env`, `@shed_volumes`, `@shed_config` |
| Run setup first, or start several containers of the image | `shed_deferred(...)`                                 |
| Watch the container start and exit *(entrypoint, migrate, failures)* | `shed_deferred(detach=False)`             |
| Talk to a dependency *(database, cache, mail, S3)*       | `docker_sidecar(image, ...)`                           |
| Share a costly dependency across a module or session    | `docker_module_sidecar` / `docker_session_sidecar` in a fixture |
| Use a container started outside pytest                  | `shed_attach(name_or_id)`                              |
| Drive a web UI                                          | `playwright_browser`                                   |
| Get the image name for a container you start yourself   | `shed_image`, or `shed_images[name]`                   |
| Run a test-only image, or the shed image plus test files | a `[tool.testshed.images]` entry, then its name        |

Every fixture, scope and argument: [fixtures and options](references/fixtures-and-options.md).

## Configure the Container

Markers, like everything else, come from `kloudkit.testshed`:

```python
from kloudkit.testshed import HttpProbe, InlineVolume, shed_config, shed_env, shed_volumes


@shed_env(APP_ENV="testing", LOG_LEVEL="debug")
@shed_volumes(
  ("app.conf", "/etc/app/app.conf"),
  InlineVolume("/etc/app/extra.conf", "feature = on\n"),
)
@shed_config(probe=HttpProbe("localhost:8080/health"), user="app")
def test_app_reads_extra_config(shed):
  assert "feature = on" in shed.fs("/etc/app/extra.conf")
```

- **`@shed_env(**envs)`:** environment variables.
- **`@shed_volumes(*mounts)`:** `(source, dest)` tuples, `InlineVolume(path, content)` or
  `RemoteVolume(path, url)`, all mounted read-only.
- **`@shed_config(**kwargs)`:** anything python-on-whales' `docker.run` takes *(`publish`,
  `command`, `entrypoint`, `user`, `add_hosts`, …)*, plus `probe`, `timeout` and
  `container_class`.
- **`@shed_mutable()`:** a dedicated container with no other change.

`shed_deferred(...)` and `docker_sidecar(image, ...)` take the same settings as keyword
arguments *(`envs=`, `volumes=` and the rest)*.
With `shed_deferred`, call arguments merge onto the test's markers: `envs` merge with the
call winning, `volumes` are appended, anything else replaces the marker's value.

## Wait With Probes, Never `sleep`

```python
from kloudkit.testshed import HttpProbe, LogProbe, ShellProbe

HttpProbe("localhost:8080/health")                   # curl inside the container
LogProbe(r"ready to accept connections")             # regex over the container's logs
ShellProbe("pg_isready -U postgres")                 # a command that exits 0
```

Each retries every 100 ms for up to `timeout` seconds *(keyword-only, 30 by default)*.
Pass one as `probe=` wherever a container starts, or set it once in
`shed_container_defaults`; a probe you pass replaces the default whole.
`@shed_config(timeout=90)` waits longer without restating the default probe, and
`probe=None` turns it off.
`container.wait()` re-runs the container's probe mid-test; `container.wait(check)` waits for
another probe, or until a function returns something truthy.
Mid-test waits and custom probes: [probes](references/probes.md).

## Assert on the Container

```python
def test_service(shed):
  assert shed.execute("id -un") == "app"                # output, trailing newline stripped
  assert shed.fs.exists("/var/lib/app")
  assert shed.fs.mode("/etc/app/app.conf") == "644"
  assert shed.fs.json("/etc/app/manifest.json")["version"]
  assert shed.proc.running("nginx")
  assert shed.http_status("localhost:8080/health") == 200
  assert "Listening on :8080" in shed.logs()
```

`execute` runs through `sh` *(or the `exec` default shell)*; `shell="bash"` picks another,
and `user=` runs as another user.
Every container from every fixture has the same helpers: see
[container API](references/container-api.md).

## Rules

1. **Never change the shared container.** A bare `shed` is shared by every test in the
   session: writing files, installing packages or killing processes in it breaks other tests.
   Give the test a marker, `@shed_mutable()` at least.
2. **Markers combine across levels.** Markers on a module *(`pytestmark`)*, a class and the
   test all apply: `envs` merge, the nearest level winning for the same key, `volumes` add
   up, and every other setting comes from the nearest level.
3. **Dedicated containers drop the default `envs` and `volumes`.** A test with any marker, and
   every `shed_deferred` call, takes `envs` and `volumes` only from its own markers and
   arguments. Other defaults *(probe, `exec`, container class)* still apply. Restate the env
   vars the image needs to start.
4. **A failed command fails the test.** `execute` exits the test on a non-zero status, with the
   command's error output, so a bare `shed.execute("test -f /x")` is already an assertion.
   To expect a failure, or read the exit code, output or stderr of a command that may fail,
   pass `check=False` and assert on the `Result` *(`ok`, `exit_code`, `output`, `stderr`)*.
5. **A list is quoted, a string is not.** A list is quoted for you *(`shlex.join`)*, so pass
   values with spaces or shell characters as list items. A string runs as written, so
   `$VAR`, pipes and globs work in it.
6. **Wait with a probe, not `time.sleep`.** If the test asserts on something that happens
   after startup, start the container with a `LogProbe` on that line *(often with
   `shed_deferred`)* and then assert. To wait mid-test, call `container.wait(...)` with a
   probe or a function, never a hand-written loop, and give a function wait a `message=`.
7. **Probes run inside the container.** `HttpProbe` needs `curl` in the image *(or
   `command="wget -qO-"`)* and, with curl, accepts any HTTP status; `command="curl -f"`
   requires a success. A custom probe's `check` must raise:
   run commands with `check=False` and raise `result.failure` when the result isn't `ok`. In some images
   `localhost` resolves to `::1` first; for a service listening on IPv4 only, use `127.0.0.1`
   *(`HttpProbe("http://127.0.0.1:8080/health")`)*.
8. **Reach containers from containers.** Point one container at another with `other.ip()`
   *(or `other.name`)*. To check an HTTP endpoint, use `container.http_status(url)`, which
   runs curl inside the container. The test process runs outside Docker's network, so
   `requests` against `ip()` fails on Docker Desktop and with a remote `DOCKER_HOST`.
9. **Mounts are read-only.** Relative sources resolve against the stubs directory; absolute
    ones stay as they are. To change a mounted file, copy it elsewhere inside a dedicated
    container. Prefer `InlineVolume` to a new stub file for a few lines of content.
10. **A sidecar must keep running.** An image whose default command exits *(`alpine`,
    `busybox`)* needs `command=["sleep", "infinity"]`. Don't set `name=`: parallel workers
    share the Docker daemon, and names collide.
11. **`detach=False` behaves like `execute`.** It runs the container to the end and returns
    its stdout; no probe runs. A non-zero exit fails the test; to expect one, pass
    `check=False` and assert on the `Result`, whose `output` holds stdout and stderr.
12. **Session-scoped overrides stay session-scoped.** Overrides of `shed_container_defaults`
    must use `@pytest.fixture(scope="session")`.
13. **Parametrize on the shared container.** `@pytest.mark.parametrize` over a bare `shed` is
    free; with a TestShed marker each case starts a container. Put costly dependencies in a
    module-scoped fixture on `docker_module_sidecar`.
14. **Import from `kloudkit.testshed`.** Markers, `Container`, `Result`, probes and volumes
    all come from it. Don't import deeper modules, and don't add `pytest_plugins`: the
    plugin registers itself.
15. **Process names stop at 15 characters.** `proc.pids`, `proc.running`, `proc.cmdline`
    and `proc.environ` match the kernel's process name exactly, cut at 15 characters.

Worked examples of these rules: [patterns](references/patterns.md).

## Run and Verify

Run each test you write or change, and read the result.
If Docker isn't reachable from where you run, say so and don't report the tests as passing.

```sh
pytest tests/test_feature.py                               # addopts already carries --shed
pytest tests/test_feature.py -x --shed-container-logs      # print container logs on failure
pytest --shed-pull-policy=build                            # rebuild the image after changing it
pytest -n auto                                             # parallel, with pytest-xdist
```

- **A failed command or probe:** rerun with `--shed-container-logs`. A probe timeout says what
  it waited for, such as `URL [localhost:8080/health] was not reachable within 30.0s`.
- **A container to inspect:** while a session runs, `docker ps -a --filter
  label=com.kloudkit.testshed` lists its containers; `com.kloudkit.testshed.test` holds the
  test's node ID *(or `shed_default`)*.
- **Tests that start no containers:** `--shed-skip-bootstrap` skips the image and the network,
  so a unit-test subset runs without Docker. `shed_attach` doesn't work with it. For tests
  that use no TestShed fixture at all, `--no-shed` turns TestShed off over `addopts`.
- **`--shed-image` rejected:** it needs a tag or digest *(`app:tests`, `app@sha256:…`)*; an
  untagged reference would mean `latest`.

## References

- [setup](references/setup.md): install, pytest config, image policies, suite-wide defaults,
  custom container classes, derived images and CI.
- [fixtures and options](references/fixtures-and-options.md): every fixture, marker, container
  argument and command-line option.
- [container API](references/container-api.md): `execute`, `fs`, `proc` and the container
  itself.
- [probes](references/probes.md): built-in probes, mid-test waits, custom probes.
- [patterns](references/patterns.md): complete tests for common cases.
