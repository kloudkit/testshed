import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock, patch

from kloudkit.testshed.plugin import configure, startup

import pytest


def _config(tmp_path: Path, **options) -> Mock:
  (tmp_path / "pytest.ini").write_text("[pytest]\n")

  values = {
    "shed": True,
    "shed_image": "app:tests",
    "shed_pull_policy": "missing",
    "shed_build_context": None,
    "shed_dockerfile": "Dockerfile",
    "shed_build_target": None,
    "shed_build_arg": [],
    "shed_src_dir": "src",
    "shed_stubs_dir": "tests/stubs",
    "shed_container_logs": False,
    "shed_skip_bootstrap": False,
    "collectonly": False,
    "help": False,
    "showfixtures": False,
    "markers": False,
    **options,
  }

  config = Mock()
  config.getoption.side_effect = values.__getitem__
  config.inipath = tmp_path / "pytest.ini"

  return config


@pytest.fixture
def bootstrap(monkeypatch):
  monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
  calls = Mock()

  with (
    patch.object(startup, "init_shed_network", calls.network),
    patch.object(startup, "init_shed_image", calls.image),
    patch.object(startup, "init_images", calls.images),
  ):
    yield calls


def test_xdist_worker_skips_acquisition(tmp_path, bootstrap, monkeypatch):
  monkeypatch.setenv("PYTEST_XDIST_WORKER", "gw0")

  configure.pytest_configure(_config(tmp_path))

  bootstrap.network.assert_called_once()
  bootstrap.image.assert_not_called()
  bootstrap.images.assert_not_called()


def test_main_process_acquires_with_build_options(
  tmp_path, bootstrap, monkeypatch
):
  monkeypatch.setenv("TOKEN", "from-env")
  monkeypatch.delenv("UNSET_TOKEN", raising=False)

  configure.pytest_configure(
    _config(
      tmp_path,
      shed_build_context="docker",
      shed_build_target="runtime",
      shed_build_arg=["VERSION=1", "EMPTY=", "URL=a=b", "TOKEN", "UNSET_TOKEN"],
    )
  )

  bootstrap.image.assert_called_once_with(
    "app:tests",
    policy="missing",
    context_path=(tmp_path / "docker").resolve(),
    dockerfile="Dockerfile",
    build_args={
      "VERSION": "1",
      "EMPTY": "",
      "URL": "a=b",
      "TOKEN": "from-env",
    },
    target="runtime",
  )


def test_shed_image_is_acquired_before_named_images(tmp_path, bootstrap):
  (tmp_path / "pyproject.toml").write_text(
    '[tool.testshed.images.app-test]\nfrom = "shed"\nbuild = "."\n'
  )

  configure.pytest_configure(_config(tmp_path, shed_pull_policy="never"))

  assert [call[0] for call in bootstrap.mock_calls] == [
    "network",
    "image",
    "images",
  ]
  assert bootstrap.image.call_args.kwargs["context_path"] == tmp_path.resolve()

  specs, refs = bootstrap.images.call_args.args

  assert [spec.name for spec in specs] == ["app-test"]
  assert refs["shed"] == "app:tests"
  assert refs["app-test"] == specs[0].ref


def test_disabled_shed_configures_nothing(tmp_path, bootstrap):
  config = _config(tmp_path, shed=False)
  del config.shed

  configure.pytest_configure(config)

  assert not hasattr(config, "shed")
  bootstrap.network.assert_not_called()


@pytest.mark.parametrize(
  "option",
  ["shed_skip_bootstrap", "collectonly", "help", "showfixtures", "markers"],
)
def test_options_that_run_no_tests_skip_docker(tmp_path, bootstrap, option):
  configure.pytest_configure(_config(tmp_path, **{option: True}))

  bootstrap.network.assert_not_called()
  bootstrap.image.assert_not_called()
  bootstrap.images.assert_not_called()


def test_container_logs_option_sets_the_printer(tmp_path, bootstrap):
  config = _config(tmp_path, shed_container_logs=True)

  configure.pytest_configure(config)

  assert config.shed.container_logs is not None


def test_skipped_bootstrap_still_resolves_names(tmp_path, bootstrap):
  (tmp_path / "pyproject.toml").write_text(
    '[tool.testshed.images.cache]\nimage = "redis:7.4"\n'
  )
  config = _config(tmp_path, shed_skip_bootstrap=True)

  configure.pytest_configure(config)

  assert config.shed.images == {"shed": "app:tests", "cache": "redis:7.4"}
  bootstrap.network.assert_not_called()


def test_disabled_shed_does_not_import_docker():
  code = (
    "import sys, kloudkit.testshed.plugin;"
    " print(any(m.startswith('python_on_whales') for m in sys.modules))"
  )

  result = subprocess.run(
    [sys.executable, "-c", code], capture_output=True, text=True, check=True
  )

  assert result.stdout.strip() == "False"
