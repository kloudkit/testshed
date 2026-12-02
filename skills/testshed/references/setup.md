# Setup

How to add TestShed to a project, configure the image it tests, and set suite-wide defaults.

## Install

```sh
pip install testshed            # or: uv add testshed --group dev
```

TestShed needs Python 3.11+, pytest 9+ and a Docker daemon, local or reachable through
`DOCKER_HOST`.
It installs `playwright` and `python-on-whales` with it.
Add `pytest-xdist` for parallel runs.

## Enable It

TestShed needs a pytest config file: it resolves its paths from that file's directory and names
the session after it.
Turn it on in `addopts`:

```toml
# pyproject.toml
[tool.pytest.ini_options]
addopts = "--shed --shed-image=ghcr.io/acme/app:tests"
```

The plugin registers itself through its pytest entry point.
Don't add `pytest_plugins = ["kloudkit.testshed.fixtures"]` to `conftest.py`.

### A Separate Test Project

When the tests live beside a Dockerfile in another directory, give them their own config and
point the build context at the image:

```toml
# tests/pyproject.toml
[project]
name = "app-tests"
version = "0.0.0"
requires-python = ">=3.11"
dependencies = ["testshed"]

[tool.pytest.ini_options]
addopts = "--shed --shed-image=app:tests --shed-pull-policy=build --shed-build-context=.. --shed-stubs-dir=stubs --shed-container-logs"
```

## Images

`--shed-image` is the full reference, with a tag or digest
*(`ghcr.io/acme/app:tests`, `localhost:5000/app@sha256:…`)*.
An untagged reference is an error, since Docker would read it as `latest`.

`--shed-pull-policy` decides how the image is acquired before the first test, in Compose's
words:

| Policy    | Behaviour                                                       | Use it                      |
| --------- | --------------------------------------------------------------- | --------------------------- |
| `missing` | Local image if present, else pull, else build *(default)*.      | Day to day.                 |
| `build`   | Always build; the build cache keeps an unchanged image fast.     | Images that are never pushed. |
| `never`   | Local image only; stop the session if it's missing.              | CI, after a separate build. |
| `always`  | Pull every run.                                                 | A tag that moves.           |

Builds run `docker build --pull` with `Dockerfile` in the pytest config's directory.
`--shed-build-context` *(relative to the pytest config's directory)* and `--shed-dockerfile`
*(relative to the build context)* change that.
`--shed-build-target STAGE` picks a stage, and `--shed-build-arg KEY=VALUE` *(repeatable)*
passes a build argument; a bare `--shed-build-arg KEY` takes its value from the environment,
which keeps tokens out of `addopts`.

## Suite-Wide Defaults

Override `shed_container_defaults` in `conftest.py` to set what every `shed` container starts
with.
It must be session-scoped:

```python
import pytest

from kloudkit.testshed.docker import Container, HttpProbe


class AppContainer(Container):
  DEFAULT_USER = "app"
  DEFAULT_SHELL = "/bin/bash"


@pytest.fixture(scope="session")
def shed_container_defaults():
  return {
    "container_class": AppContainer,
    "probe": HttpProbe(port=8080, endpoint="/health"),
    "envs": {"APP_PORT": "8080"},
  }
```

Any `docker.run` argument works as a key, plus `probe`, `timeout` and `container_class`.
Markers apply on top of the defaults, key by key, with one exception: a dedicated container
takes `envs` and `volumes` from its markers alone, so default `envs` and `volumes` reach only
the shared container.

`container_class` also wraps containers from `shed_attach`.
`docker_sidecar` ignores the defaults.

## Custom Container Classes

| Attribute       | Default         | Effect                                            |
| --------------- | --------------- | ------------------------------------------------- |
| `DEFAULT_USER`  | `None`          | `user=` for every command.                        |
| `DEFAULT_SHELL` | `None` *(sh)*   | Shell for `execute(...)`.                         |
| `LOGIN_SHELL`   | `False`         | Run every command in a login shell *(`-cli`)*.    |
| `BASH_PATH`     | `/bin/bash`     | Shell for `execute.bash`.                         |
| `SH_PATH`       | `/bin/sh`       | Shell for `execute.sh`, and the default shell.    |
| `ZSH_PATH`      | `/usr/bin/zsh`  | Shell for `execute.zsh`.                          |

Add project helpers as methods on the subclass when several tests need them.

## Project Wrapper Fixtures

Name the fixtures after the thing under test when that reads better:

```python
import pytest


@pytest.fixture
def app(shed):
  return shed


@pytest.fixture
def app_factory(shed_deferred):
  return shed_deferred
```

Markers still apply: `app` is shared until the test carries a marker.

## More Images

Declare other images in `[tool.testshed.images.<name>]` of the `pyproject.toml` beside the
pytest config file *(a project configured in `pytest.ini` adds one holding only this table)*.
An entry is one of two kinds:

- **`image`:** used as-is; `docker run` pulls it if it's missing.
- **`build`:** built before the first test of every session *(the build cache keeps that
  fast)*, so it's never stale. `from` names another image *(`shed` or a declared name)*,
  passed to the build as the `BASE_IMAGE` argument.

```toml
[tool.testshed.images.app-test]              # the shed image plus test-only files
from = "shed"
build = { context = "tests", dockerfile = "docker/app-test.dockerfile" }

[tool.testshed.images.db]                    # an upstream image with a seed
build = { context = "tests/docker/db", dockerfile = "db.dockerfile", args = { SEED_FILE = "seed.sql" } }

[tool.testshed.images.mock.build]            # a whole stub service
context = "tests/mock"
dockerfile = "docker/mock.dockerfile"
target = "server"
args = { WIREMOCK_VERSION = "3.9.1" }

[tool.testshed.images.cache]
image = "redis:7.4"
```

```dockerfile
# tests/docker/app-test.dockerfile
ARG BASE_IMAGE
FROM ${BASE_IMAGE}
COPY stubs/certs/test-ca.crt /usr/local/share/ca-certificates/test-ca.crt
COPY stubs/VERSION /app/VERSION
```

`build` takes a path *(the context)* or a table with `context` *(relative to `pyproject.toml`,
default its folder)*, `dockerfile` *(relative to the context, default `Dockerfile`)*, `target`
and `args` *(strings only; quote `"true"`)*.
`BASE_IMAGE` can't be set in `args`.
`from` may name an entry declared anywhere in the table, and a cycle is an error, as is an
unknown key.
Names are lowercase; `shed` is reserved.

Use the names wherever an image goes:

```python
@pytest.fixture(scope="session")
def shed_container_defaults():
  return {"image": "app-test"}            # every shed container runs the overlay


@shed_config(image="db")                  # one test's dedicated container
def test_migrations(shed): ...


def test_cache(docker_sidecar):
  docker_sidecar("cache", probe=LogProbe(pattern="Ready to accept connections"))
```

`shed_images` maps every name, `shed` included, to its reference.
`shed_state` holds the session's settings: `image`, `images`, `network`, `labels`,
`src_path` and `stubs_path`.

## CI

Build and push the image in one job, then test it with `never` so the tests never rebuild
it:

```yaml
- run: docker pull ghcr.io/acme/app:pr-${{ github.event.pull_request.number }}

- run: pytest tests
  env:
    PYTEST_ADDOPTS: >-
      --shed-pull-policy never
      --shed-image ghcr.io/acme/app:pr-${{ github.event.pull_request.number }}
      --numprocesses 3
```

Run a unit-test subset that starts no containers with `--shed-skip-bootstrap`, so it needs no
image.
`--collect-only`, `--help`, `--fixtures` and `--markers` skip the image and the network on
their own, since they run no tests.
