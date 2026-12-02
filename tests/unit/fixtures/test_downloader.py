from pathlib import Path
from unittest.mock import patch


def test_writes_the_download_under_tmp_path(downloader, tmp_path):
  with patch(
    "kloudkit.testshed.fixtures.generic.download", return_value=b"payload"
  ):
    output = downloader("https://example.com/file", "file.bin")

  assert output == tmp_path / "file.bin"
  assert isinstance(output, Path)
  assert output.read_bytes() == b"payload"


def test_forwards_request_options(downloader):
  with patch(
    "kloudkit.testshed.fixtures.generic.download", return_value=b""
  ) as download:
    downloader(
      "https://example.com/file",
      "file.bin",
      method="post",
      allow_redirects=False,
      raise_for_status=False,
      request_options={"timeout": 5},
    )

  download.assert_called_once_with(
    "https://example.com/file",
    method="post",
    allow_redirects=False,
    raise_for_status=False,
    request_options={"timeout": 5},
  )


def test_defaults(downloader):
  with patch(
    "kloudkit.testshed.fixtures.generic.download", return_value=b""
  ) as download:
    downloader("https://example.com/file", "file.bin")

  download.assert_called_once_with(
    "https://example.com/file",
    method="get",
    allow_redirects=True,
    raise_for_status=True,
    request_options=None,
  )
