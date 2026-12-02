from packaging.version import Version

from kloudkit.testshed.utils.version import semver

import pytest


@pytest.mark.parametrize(
  ("raw", "expected"),
  [
    ("1.2.3", "1.2.3"),
    ("v1.2.3", "1.2.3"),
    ("Python 3.11.4\n", "3.11.4"),
    ("1.2.3-rc.1", "1.2.3"),
    ("1.2.3+build.5", "1.2.3"),
    ("2.40.1~deb12u1", "2.40.1"),
  ],
)
def test_extracts_the_version(raw, expected):
  assert semver(raw) == Version(expected)


def test_missing_patch_uses_the_fallback():
  assert semver("node 22.4") == Version("22.4.0")
  assert semver("node 22.4", fallback=9) == Version("22.4.9")


def test_empty_input_fails():
  with pytest.raises(pytest.fail.Exception, match="No version provided"):
    semver("")


def test_no_version_fails():
  with pytest.raises(pytest.fail.Exception, match="No version pattern found"):
    semver("no digits here")
