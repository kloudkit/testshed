# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.2.3] - 2026-12-22

### Added

- ✨ Write to a command's stdin with `container.execute(..., stdin=...)`, text or bytes, so a
  test can drive a stdio server without a shell coprocess

## [0.2.2] - 2026-12-21

### Added

- ✨ Start a container without internet access with `offline=True`, on `docker_sidecar`,
  `shed_factory`, `shed_deferred` and `@shed_config`: it joins the session's internal network
  *(`<session>-offline`)*, created on first use and removed with the session network
- ✨ Import `available_port` from `kloudkit.testshed`

## [0.2.1] - 2026-12-09

### Added

- ✨ Say what a wait was for with `container.wait(..., message=...)`, which replaces the
  default failure message *(`Condition was not met`, or the probe's own)*

## [0.2.0] - 2026-12-09

### Added

- ✨ Import everything from `kloudkit.testshed`: the markers, `Container`, `Result`, the probes,
  the volumes, `Wrapper` and `semver`
- ✨ Wait on a function with `container.wait(fn)`, which retries it until it returns something
  truthy and returns that
- ✨ Read an HTTP status from inside a container with `container.http_status(url, *curl_args)`
- ✨ Set the user and shell every command runs with in `shed_container_defaults["exec"]`, flags
  included *(`{"user": "app", "shell": "zsh -li"}`)*, and pick a shell per call with
  `execute(..., shell="bash")`
- ✨ Combine markers on a module, a class and a test: `envs` merge, `volumes` add up and every
  other setting comes from the nearest level
- ✨ Join stdout and stderr with `Result.output`
- ✨ Read the error a failed command reports with `Result.failure`
- ✨ Look up `proc.cmdline` and `proc.environ` by PID or by process name

### Changed

- 💥 Stop exporting from `kloudkit.testshed.docker`, `kloudkit.testshed.core` and
  `kloudkit.testshed.playwright`; import from `kloudkit.testshed`, which no longer exports
  `DockerException`
- 💥 Replace `execute.bash()`, `.sh()`, `.zsh()` and `login_shell=` with
  `execute(..., shell=...)`, and the `Container` attributes `DEFAULT_USER`, `DEFAULT_SHELL`,
  `LOGIN_SHELL`, `BASH_PATH`, `SH_PATH` and `ZSH_PATH` with the `exec` defaults
- 💥 Remove `raises=`: pass `check=False` and assert on the `Result`
- 💥 Run a container to completion *(`detach=False`)* like `execute`: a non-zero exit fails the
  test, and `check=False` returns a `Result` instead of raising `DockerException`
- 💥 Take a probe's main setting by position and `timeout` by keyword only
  *(`ShellProbe("pg_isready")`, `LogProbe("ready")`)*; `HttpProbe`'s `host`, `port` and
  `endpoint` become one `url` *(`HttpProbe("localhost:8080/health")`)*
- 💥 Replace the default probe whole with the one a test passes, instead of merging the fields
  of a probe of the same type
- 💥 Pass the probe to `container.wait()` by position *(`wait(ShellProbe(...))`, was
  `wait(probe=...)`)*
- 💥 Set one `shed` marker from the four decorators; `@pytest.mark.shed(mutable=True)` replaces
  `@pytest.mark.shed_mutable`
- 💥 Return a plain `Container` from `shed_attach`, without the defaults' `container_class`
- 💥 Remove `Container.run` and `Container.attach`
- ⏪ Import Docker and Playwright with the package again, so its names keep their types; pytest
  runs without `--shed` pay ~0.5s
- ♻️ Run both modes of `execute` through one `docker exec` path, and wait for probes and
  functions with one loop in `Container.wait`

### Fixed

- 🐛 Register the `shed` marker without `--shed` too, so `--no-shed` collects marked tests under
  `--strict-markers`
- 🐛 Quote list commands *(`shlex.join`)* instead of joining them unquoted, so an item with a
  space, `;` or `$` stays one literal argument
- 🐛 Pass every option to `execute(..., check=False)`; options other than `user`, `workdir` and
  `envs` raised `TypeError`
- 🐛 Time out `RemoteVolume` and `downloader` downloads after 60s instead of hanging

## [0.1.2] - 2026-12-02

### Fixed

- 🐛 Expand globs (`*`, `?`, `[…]`) in the paths `fs` helpers take again; 0.1.0's quoting
  passed them to the command literally, while spaces, `$` and `'` stay quoted.

## [0.1.1] - 2026-12-02

### Changed

- 🔧 Build images without provenance attestations, so a built image pushes as a single
  manifest.

## [0.1.0] - 2026-12-02

### Added

- ✨ Declare more images in `[tool.testshed.images.<name>]` of `pyproject.toml`: an `image`
  used as-is, or a `build` (`context`, `dockerfile`, `args`, `target`) rebuilt every session,
  optionally `from` another image passed as `BASE_IMAGE`
- ✨ Run declared images by name in `docker_sidecar("db")`, `@shed_config(image="…")` and
  `shed_container_defaults`, and list them in the `shed_images` fixture
- ✨ Turn off a `--shed` set in `addopts` with `--no-shed`
- ✨ Pass build arguments and a target stage to the shed image with `--shed-build-arg` and
  `--shed-build-target`
- ✨ Accept a registry with a port in `--shed-image` *(`localhost:5000/app`)*
- ✨ Take `timeout` on `docker_sidecar` and its module and session variants

### Changed

- 💥 Take the tag or digest in `--shed-image` *(`ghcr.io/acme/app:tests`)*; `--shed-tag` is gone
- 💥 Replace `--shed-image-policy` with `--shed-pull-policy`, using Compose's words: `missing`
  *(was `pull`)*, `never` *(was `require`)*, `build` *(was `rebuild`)* and the new `always`;
  build-only-if-missing is gone
- 💥 Rename the `shed_tag` fixture to `shed_image`, and drop `ShedState.tag` and `image_and_tag`
- 💥 Resolve `--shed-build-context` from the pytest config file's folder, like the other paths
- 💥 Remove `--shed-tests-dir`, the `test_root` fixture and `ShedState.tests_path`
- ⚡️ Acquire images once in the xdist controller instead of in every worker
- ⚡️ Import Docker only when `--shed` is set, so pytest runs without it don't pay ~0.5s
- 🐛 Load built images into the engine and build overlays with the engine's own builder, so a
  `docker-container` buildx builder doesn't lose them
- ⬆️ Bump `playwright` to 1.65.2, the newest release with a server image, and the dev tools
- 🚨 Enable Ruff's pyupgrade rules and modernize the imports they flag
- ✅ Cover `Cleanup`, `VolumeManager`, the error handler, `semver`, `print_container_logs`,
  `downloader`, `shed_deferred` and `docker_module_sidecar`, and drop duplicated tests
- ⚡️ Skip bootstrap under `--collect-only`, `--help`, `--fixtures` and `--markers`
- 🥅 Name the last attempt's error when a probe times out
- 🔇 Print the Ctrl+C cleanup notice only when the session has Docker resources to remove
- ♻️ Stop setting `_SHED_MUTABLE=true` in containers started with `@shed_mutable()`
- 🔧 Configure the hooks in `prek.toml`, with Ruff run from the lockfile
- 💚 Test on Python 3.11 and 3.15 in CI, and fail on a stale lockfile
- 🏷️ List Python 3.14 and 3.15 as supported

### Fixed

- 🐛 Apply a `timeout` in `shed_container_defaults`, which crashed the shared container and
  was ignored by `shed_factory`
- 🐛 Merge `envs` and `volumes` given to `@shed_config` with `@shed_env` and `@shed_volumes`
  instead of failing
- 🐛 Keep `@shed_env` values next to `@shed_mutable()`, and give a dedicated container to a
  plain `@pytest.mark.shed_mutable`
- 🐛 Remove the session network when acquiring the image fails, and call no Docker at the
  end of a `--shed-skip-bootstrap` run
- 🐛 Stop with a usage error instead of an internal error when there is no pytest config file
- 🐛 Quote the paths `fs` passes to commands and the URL in `HttpProbe`, so spaces, `$`, `'`
  and `&` work
- 🐛 Run a `ShellProbe` string command as written, keeping the spaces inside its quotes
- 🐛 Return only the session network's address from `ip()` on a container with several
  networks
- 🐛 Print the container's logs when `fs.bytes`, `text`, `json`, `yaml` or `toml` fail
- 🐛 Drop the trailing space from `proc.cmdline`
- 🐛 Name each session's network and label with 8 random hex characters, so sessions on one
  daemon don't share them

## [0.0.27] - 2026-11-18

### Changed

- 📌 Pin `playwright` to 1.65.1, the newest release with a
  `mcr.microsoft.com/playwright` image, and check in CI that the pinned version has one

## [0.0.26] - 2026-11-18

### Added

- ✨ Wait on the container's probe mid-test with `container.wait()`, overridden with `probe=`
  and `timeout=` as in `@shed_config`
- ✨ Match processes by their full command line with `proc.pids(..., full=True)`, also on
  `running` and `cmdline`

### Fixed

- 🐛 Return `proc.pids` lowest first instead of in `/proc` glob order

## [0.0.25] - 2026-11-17

### Added

- ✨ Return a `Result` with the exit code, stdout and stderr from `execute(..., check=False)`
  instead of failing the test
- ✨ Read the environment commands see with `env()` and `env(name)`
- ✨ Parse TOML files with `fs.toml(path)`
- ✨ Check whether a user can write to a path with `fs.writable(path)`

### Changed

- ⬆️ Update the dependencies and raise their minimum versions to the locked ones
- 🔧 Run the hooks with prek instead of pre-commit

### Fixed

- 🐛 Keep multi-line values whole in `proc.environ()`

## [0.0.24] - 2026-10-29

### Fixed

- 🐛 Fail with the exit code and the last lines of the logs when a container exits before
  its probe passes, instead of `No such container`, by keeping detached containers until
  cleanup

## [0.0.23] - 2026-10-29

### Added

- ✨ Ship a TestShed Agent Skill, installable with `npx skills add kloudkit/testshed` or as a
  Claude Code plugin

### Changed

- ⬆️ Update the dependencies and raise their minimum versions to the locked ones
- 🔧 Run the hooks with prek instead of pre-commit

### Fixed

- 🐛 Grant clipboard permissions to the pages and contexts `playwright_browser` creates,
  instead of to an unused context

## [0.0.22] - 2026-10-14

### Changed

- ⬆️ Update the locked dependencies, clearing the urllib3 and virtualenv advisories

## [0.0.21] - 2026-10-14

### Changed

- 🏷️ Use the GitHub tagline as the PyPI summary, and the repo topics as keywords
- 📝 Document `--shed-dockerfile` in the command-line options table

### Fixed

- 📜 Print an attached container's logs on failure with `--shed-container-logs`,
  as other shed containers do

## [0.0.20] - 2026-07-07

### Added

- 🐳 Build the shed image from a Dockerfile other than `Dockerfile` with
  `--shed-dockerfile`, under the `build` and `rebuild` policies and the `pull`
  fallback

## [0.0.19] - 2026-06-09

### Added

- 🔗 Pull an already-running, externally-managed container into a test with
  `shed_attach`; it joins the shed network for the test and is never removed

## [0.0.18] - 2026-06-04

### Added

- 📝 Document the container helpers, probes and fixtures in the README

### Fixed

- 🐛 Fail cleanly with `pytest.fail` when a filesystem or process helper hits a
  Docker error, instead of raising a confusing `AttributeError`

## [0.0.17] - 2026-06-03

### Added

- ⚙️ Inspect container processes with the `proc` helper

## [0.0.16] - 2026-06-01

### Fixed

- 🐛 Overlay probe settings onto any probe type, not just `HttpProbe`

## [0.0.15] - 2026-05-25

### Changed

- 🔼 Republish without code changes

## [0.0.14] - 2026-05-25

### Changed

- 🧼 Clean up and refactor the plugin internals

## [0.0.13] - 2026-03-09

### Added

- 🔎 Wait for readiness with `ShellProbe` and `LogProbe`, next to `HttpProbe`

## [0.0.12] - 2026-03-08

### Fixed

- 🐛 Let `probe=None` turn the default probe off, instead of being ignored

## [0.0.11] - 2026-03-08

### Changed

- 🧪 Extend the test suite

## [0.0.10] - 2026-03-08

### Added

- ⌚ Control when the container starts with the `shed_deferred` fixture

## [0.0.9] - 2026-02-24

### Added

- 🖨️ Print container logs when a test fails

## [0.0.8] - 2026-02-02

### Changed

- 🕶️ Manage the project with `uv`

## [0.0.7] - 2026-01-28

### Fixed

- ⭕ Reject a `--shed-image` that includes a tag or digest, and point to
  `--shed-tag` instead

## [0.0.6] - 2026-01-12

### Added

- 🗃️ Read a file's mode with the `fs.mode` helper

## [0.0.5] - 2025-12-01

### Changed

- 🔼 Republish without code changes

## [0.0.4] - 2025-10-27

### Fixed

- 🔧 Skip the session cleanup when TestShed is not enabled

## [0.0.3] - 2025-09-21

### Changed

- 🔧 Restructure the plugin architecture, without a global state object
- 🧼 Remove container labels after the test run

## [0.0.2] - 2025-09-17

### Added

- 🌐 Download remote files into a container with `RemoteVolume`

### Changed

- 🏳️ Select the image policy by name instead of with boolean flags
- 🚚 Move the packages to the `kloudkit.testshed` namespace, so editable
  installs work

### Fixed

- 🧼 Remove the Docker network after the test run
- 🧼 Print clean Docker error messages instead of the raw exception

## [0.0.1] - 2025-09-16

### Added

- 🐋 Provision Docker containers as pytest fixtures, with readiness probes and a
  container factory
- 💻 Pick a free host port for published ports

[Unreleased]: https://github.com/kloudkit/testshed/compare/v0.2.3...HEAD
[0.2.3]: https://github.com/kloudkit/testshed/releases/tag/v0.2.3
[0.2.2]: https://github.com/kloudkit/testshed/releases/tag/v0.2.2
[0.2.1]: https://github.com/kloudkit/testshed/releases/tag/v0.2.1
[0.2.0]: https://github.com/kloudkit/testshed/releases/tag/v0.2.0
[0.1.2]: https://github.com/kloudkit/testshed/releases/tag/v0.1.2
[0.1.1]: https://github.com/kloudkit/testshed/releases/tag/v0.1.1
[0.1.0]: https://github.com/kloudkit/testshed/releases/tag/v0.1.0
[0.0.27]: https://github.com/kloudkit/testshed/releases/tag/v0.0.27
[0.0.26]: https://github.com/kloudkit/testshed/releases/tag/v0.0.26
[0.0.25]: https://github.com/kloudkit/testshed/releases/tag/v0.0.25
[0.0.24]: https://github.com/kloudkit/testshed/releases/tag/v0.0.24
[0.0.23]: https://github.com/kloudkit/testshed/releases/tag/v0.0.23
[0.0.22]: https://github.com/kloudkit/testshed/releases/tag/v0.0.22
[0.0.21]: https://github.com/kloudkit/testshed/releases/tag/v0.0.21
[0.0.20]: https://github.com/kloudkit/testshed/releases/tag/v0.0.20
[0.0.19]: https://github.com/kloudkit/testshed/releases/tag/v0.0.19
[0.0.18]: https://github.com/kloudkit/testshed/releases/tag/v0.0.18
[0.0.17]: https://github.com/kloudkit/testshed/releases/tag/v0.0.17
[0.0.16]: https://github.com/kloudkit/testshed/releases/tag/v0.0.16
[0.0.15]: https://github.com/kloudkit/testshed/releases/tag/v0.0.15
[0.0.14]: https://github.com/kloudkit/testshed/releases/tag/v0.0.14
[0.0.13]: https://github.com/kloudkit/testshed/releases/tag/v0.0.13
[0.0.12]: https://github.com/kloudkit/testshed/releases/tag/v0.0.12
[0.0.11]: https://github.com/kloudkit/testshed/releases/tag/v0.0.11
[0.0.10]: https://github.com/kloudkit/testshed/releases/tag/v0.0.10
[0.0.9]: https://github.com/kloudkit/testshed/releases/tag/v0.0.9
[0.0.8]: https://github.com/kloudkit/testshed/releases/tag/v0.0.8
[0.0.7]: https://github.com/kloudkit/testshed/releases/tag/v0.0.7
[0.0.6]: https://github.com/kloudkit/testshed/releases/tag/v0.0.6
[0.0.5]: https://github.com/kloudkit/testshed/releases/tag/v0.0.5
[0.0.4]: https://github.com/kloudkit/testshed/releases/tag/v0.0.4
[0.0.3]: https://github.com/kloudkit/testshed/releases/tag/v0.0.3
[0.0.2]: https://github.com/kloudkit/testshed/releases/tag/v0.0.2
[0.0.1]: https://github.com/kloudkit/testshed/releases/tag/v0.0.1
