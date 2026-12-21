# Fixtures and Options

Every fixture, marker, container argument and command-line option TestShed adds.
Fixtures exist only when `--shed` is passed; the `shed` marker is registered on every run.

## Container Fixtures

| Fixture                  | Scope    | Returns                                                                       |
| ------------------------ | -------- | ----------------------------------------------------------------------------- |
| `shed`                   | function | The shared container, or a dedicated one when the test has a TestShed marker. |
| `shed_deferred`          | function | `shed_deferred(envs=…, volumes=…, **kwargs)`: starts a container when called. |
| `shed_attach`            | function | `shed_attach(name_or_id)`: wraps a running container you manage.              |
| `shed_default`           | session  | The shared container `shed` returns without markers.                          |
| `shed_factory`           | function | `shed_factory(**kwargs)`: starts a shed container, defaults merged in.        |
| `docker_sidecar`         | function | `docker_sidecar(image, **kwargs)`: starts a container from any image or name. |
| `docker_module_sidecar`  | module   | Same as `docker_sidecar`, removed after the module.                           |
| `docker_session_sidecar` | session  | Same as `docker_sidecar`, removed after the session.                          |
| `playwright_browser`     | session  | A Playwright `Browser` connected to Chromium in a container.                  |

- **`shed_deferred`:** reads the test's markers, then merges the call: `envs` merge *(the call
  wins)*, `volumes` are appended, anything else replaces the `@shed_config` value of the same
  name. Every call starts a new container, so one test can start several.
- **`shed_factory`:** what `shed` and `shed_deferred` call underneath. It ignores markers and
  keeps the default `envs` and `volumes` unless you pass your own. Prefer `shed_deferred`
  unless you need exactly that.
- **`shed_attach`:** joins the container to the session's network for the test, so other
  containers reach it by name, and leaves it afterwards. It must already be running, is never
  stopped or removed, and needs the network, so it fails with `--shed-skip-bootstrap`.
  It always returns a plain `Container`: the defaults' `exec` and `container_class` don't
  apply.
- **`docker_sidecar`:** ignores `shed_container_defaults`. Use the module and session variants
  inside your own fixture of the same scope.
- **`playwright_browser`:** runs `mcr.microsoft.com/playwright` at the installed `playwright`
  package's version and connects to it on a published port at `127.0.0.1`, so the Docker
  daemon has to run where pytest runs, and the container has to reach the npm registry.
  One browser serves the session: open a page or context per test and close it.
  Pages and contexts it opens get `clipboard-read` and `clipboard-write` on top of any
  `permissions` you pass; `.wrapped` is the plain Playwright `Browser`.

## Settings and Paths

| Fixture                   | Scope    | Returns                                                                     |
| ------------------------- | -------- | --------------------------------------------------------------------------- |
| `shed_container_defaults` | session  | `{}`; override it to set defaults for every `shed` container.               |
| `shed_image`              | session  | The shed image, as given to `--shed-image`.                                 |
| `shed_images`             | session  | Every image by name, `shed` included, as `{name: reference}`.               |
| `shed_state`              | session  | The session's settings: image, images, network, labels and paths.           |
| `project_root`            | session  | The source directory, as an absolute path *(`--shed-src-dir`)*.             |
| `downloader`              | function | `downloader(url, output)`: downloads into `tmp_path`, returns the `Path`.   |

`downloader` also takes `method`, `allow_redirects`, `raise_for_status` and
`request_options` *(passed to `requests`)*.
It times out after 60 s; `request_options={"timeout": ...}` changes that.

## Markers

Import them from `kloudkit.testshed`.

| Marker                   | Effect                                                            |
| ------------------------ | ----------------------------------------------------------------- |
| `@shed_env(**envs)`      | Set environment variables.                                        |
| `@shed_volumes(*mounts)` | Mount `(source, dest)` tuples or volume objects, read-only.       |
| `@shed_config(**kwargs)` | Pass container arguments *(see below)*.                           |
| `@shed_mutable()`        | Give the test its own container, without other settings.          |

- They all set one pytest marker, `shed`, so `--no-shed` works with `--strict-markers`.
- Markers work on a test, a class or a module *(`pytestmark = [...]`)*, and combine: `envs`
  merge *(the nearest level wins for a key)*, `volumes` add up, and every other setting
  comes from the nearest level.
- They affect `shed` and `shed_deferred`, not sidecars.

## Container Arguments

`docker_sidecar`, `shed_deferred`, `shed_factory` and `@shed_config` take any argument of
python-on-whales' `docker.run` *(`envs`, `publish`, `command`, `entrypoint`, `user`, `workdir`,
`add_hosts`, `init`, `tmpfs`, …)*, plus:

| Argument          | Description                                                                         |
| ----------------- | ----------------------------------------------------------------------------------- |
| `probe`           | A readiness probe to wait for; `None` for none.                                     |
| `timeout`         | Seconds to wait for the probe, keeping its other fields.                            |
| `container_class` | The `Container` subclass to wrap the container in.                                  |
| `volumes`         | `(source, dest)` tuples or volume objects, mounted read-only.                       |
| `networks`        | Networks to join instead of the session's network.                                  |
| `offline`         | `True` joins only the session's internal network, which has no internet; not with `networks`. |
| `detach`          | `False` runs the container to completion and returns its stdout; a non-zero exit fails the test. |
| `check`           | With `detach=False`, `False` returns a `Result` instead of failing.                 |

Containers always start with `remove=True` and the session's labels.
`shed_container_defaults` also takes `exec`, `{"user": ..., "shell": ...}` for every
command *(see [setup](setup.md#suite-wide-defaults))*.

## Volumes

```python
from kloudkit.testshed import InlineVolume, RemoteVolume

("nginx.conf", "/etc/nginx/nginx.conf")                       # stubs-relative source
("/etc/hostname", "/test/hostname")                           # absolute source
InlineVolume("/app/config.txt", "content", mode=0o644)        # text or bytes
RemoteVolume("/app/config.json", "https://example.com/c.json")  # downloaded first
```

`RemoteVolume` also takes `mode`, `method`, `allow_redirects`, `raise_for_status` and
`request_options`; the download times out after 60 s unless `request_options` sets `timeout`.
A directory works as a source too.

## Command-Line Options

Paths are relative to the pytest config's directory.

| Option                       | Default                       | Description                                                       |
| ---------------------------- | ----------------------------- | ----------------------------------------------------------------- |
| `--shed`, `--no-shed`        | off                           | Enable TestShed; `--no-shed` turns off an `addopts` `--shed`.     |
| `--shed-image IMAGE`         | none, required                | Image with a tag or digest *(`ghcr.io/acme/app:tests`)*.          |
| `--shed-pull-policy POLICY`  | `missing`                     | `missing`, `always`, `never` or `build`.                          |
| `--shed-build-context DIR`   | the pytest config's directory | Build context for builds.                                         |
| `--shed-dockerfile FILE`     | `Dockerfile`                  | Dockerfile, relative to the build context.                        |
| `--shed-build-target STAGE`  | none                          | Dockerfile stage to build.                                        |
| `--shed-build-arg KEY[=VAL]` | none, repeatable              | Build argument; a bare `KEY` reads the environment.               |
| `--shed-src-dir DIR`         | `src`                         | Source directory, for `project_root`.                             |
| `--shed-stubs-dir DIR`       | `tests/stubs`                 | Where relative volume sources resolve.                            |
| `--shed-skip-bootstrap`      | off                           | Skip the image and network, for tests that start no containers.   |
| `--shed-container-logs`      | off                           | Print container logs when a command or probe fails a test.        |

## Labels

| Label                        | Value                                                                  |
| ---------------------------- | ---------------------------------------------------------------------- |
| `com.kloudkit.testshed`      | The session *(`testshed-<project>-<random>[-gwN]`)*, also the network name; the offline network adds `-offline`. |
| `com.kloudkit.testshed.test` | The pytest node ID of the test that started a `shed` container, or `shed_default`. |
