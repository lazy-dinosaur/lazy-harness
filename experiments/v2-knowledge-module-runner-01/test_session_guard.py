"""Test-only, import-time fail-closed network boundary (never imported by production)."""
import os
import socket
import sys
import urllib.request
from urllib.parse import urlsplit

os.environ['LH_EMBED_PROVIDER'] = 'local'
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'


class ExternalNetworkBlocked(AssertionError):
    pass


def allow_host(host):
    if host not in ('127.0.0.1', '::1'):
        raise ExternalNetworkBlocked(f'test network guard refused non-loopback host: {host!r}')


_urlopen = urllib.request.urlopen
_create_connection = socket.create_connection
_connect = socket.socket.connect
_connect_ex = socket.socket.connect_ex
_getaddrinfo = socket.getaddrinfo


def guarded_urlopen(url, *args, **kwargs):
    allow_host(urlsplit(url.full_url if isinstance(url, urllib.request.Request) else url).hostname)
    return _urlopen(url, *args, **kwargs)


def guarded_create_connection(address, *args, **kwargs):
    allow_host(address[0])
    return _create_connection(address, *args, **kwargs)


def guarded_connect(sock, address):
    if sock.family in (socket.AF_INET, socket.AF_INET6):
        allow_host(address[0])
    return _connect(sock, address)


def guarded_connect_ex(sock, address):
    if sock.family in (socket.AF_INET, socket.AF_INET6):
        allow_host(address[0])
    return _connect_ex(sock, address)


def guarded_getaddrinfo(host, *args, **kwargs):
    allow_host(host)
    return _getaddrinfo(host, *args, **kwargs)


urllib.request.urlopen = guarded_urlopen
socket.create_connection = guarded_create_connection
socket.socket.connect = guarded_connect
socket.socket.connect_ex = guarded_connect_ex
socket.getaddrinfo = guarded_getaddrinfo


def assert_local_provider():
    import embed
    assert embed.PROVIDER == 'local', 'embed imported before test guard with remote provider'
    assert embed.MODEL_ID == embed.LOCAL_MODEL_ID


# Fail rather than silently repairing an already imported remote provider.
if 'embed' in sys.modules:
    assert_local_provider()
