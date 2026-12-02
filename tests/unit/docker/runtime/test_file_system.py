from kloudkit.testshed.docker.runtime.file_system import _quote

import pytest


@pytest.mark.parametrize(
  ("arg", "expected"),
  [
    ("/etc/hostname", "/etc/hostname"),
    ("/tmp/a b", "'/tmp/a b'"),
    ("/tmp/x$y", "'/tmp/x$y'"),
    ("", "''"),
    ("/ext/xml-*/server", "/ext/xml-*/server"),
    ("/tmp/a b-*/x$y", "'/tmp/a b-'*'/x$y'"),
    ("/tmp/file?.txt", "/tmp/file?.txt"),
    ("/tmp/v[0-9].log", "/tmp/v[0-9].log"),
    ("/tmp/[$(id)]", "'/tmp/[$(id)]'"),
  ],
)
def test_quote_keeps_globs_and_quotes_the_rest(arg, expected):
  assert _quote(arg) == expected
