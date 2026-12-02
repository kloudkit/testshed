import contextlib
import functools
import re
from collections.abc import Callable
from typing import ParamSpec, TypeVar

from python_on_whales.exceptions import DockerException, NoSuchContainer

import pytest


P = ParamSpec("P")
T = TypeVar("T")


def error_message(error: DockerException) -> str:
  """Extract a clean, user-facing error message from DockerException."""

  pattern = (
    r"^OCI runtime exec failed:"
    r" exec failed: unable to start container process: "
  )

  return (
    (error.stderr or "").strip()
    or re.sub(pattern, "", (error.stdout or "").strip())
    or "Command failed"
  )


def error_handler(fn: Callable[P, T]) -> Callable[P, T]:
  """Handle Docker related error output."""

  @functools.wraps(fn)
  def _wrapped(self, *args, **kwargs):
    raises = kwargs.pop("raises", False)

    try:
      return fn(self, *args, **kwargs)
    except NoSuchContainer as error:
      failure = str(error)
    except DockerException as error:
      if raises:
        raise

      failure = error_message(error)

    printer = self._get("container_logs")

    if printer:
      with contextlib.suppress(Exception):
        printer(self._wrapped.logs())

    pytest.fail(failure, pytrace=False)

  return _wrapped
