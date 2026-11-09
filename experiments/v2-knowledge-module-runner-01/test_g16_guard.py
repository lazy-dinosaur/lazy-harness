"""No service fixture is needed to prove the guard, including adversarial import order."""
import os
import subprocess
import sys
from pathlib import Path
import socket
import urllib.request
import pytest
import test_session_guard as guard


@pytest.fixture(scope='session', autouse=True)
def embed_service():
    guard.assert_local_provider()


@pytest.mark.parametrize('url', ['https://openrouter.ai/api/v1/embeddings', 'http://example.com',
                                 'http://127.0.0.1.example.com', 'http://localhost', 'http://192.168.1.1'])
def test_remote_url_is_blocked(url):
    with pytest.raises(guard.ExternalNetworkBlocked, match='non-loopback'):
        urllib.request.urlopen(url, timeout=.1)


@pytest.mark.parametrize('host', ['example.com', '8.8.8.8', 'localhost'])
def test_socket_is_blocked(host):
    with pytest.raises(guard.ExternalNetworkBlocked):
        socket.create_connection((host, 443), timeout=.1)
    with socket.socket() as sock, pytest.raises(guard.ExternalNetworkBlocked):
        sock.connect((host, 443))


def test_literal_loopback_allowed():
    for host in ('127.0.0.1', '::1'):
        guard.allow_host(host)


@pytest.mark.parametrize('first', ['test_store_pg', 'config', 'embed', 'subject_dict'])
def test_import_order(first):
    code = f'import test_session_guard; import {first}; import embed; test_session_guard.assert_local_provider()'
    result = subprocess.run([sys.executable, '-c', code], cwd=Path(__file__).parent,
                            env={**os.environ, 'LH_EMBED_PROVIDER': 'openrouter'},
                            capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stderr
