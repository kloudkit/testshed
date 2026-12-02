import socket

from kloudkit.testshed.utils.network import available_port


def test_gets_a_bindable_port():
  port = available_port()

  assert isinstance(port, int)
  assert 0 < port <= 65535

  with socket.socket() as sock:
    sock.bind(("", port))
