"""Shared local primitives for offline reports and host-specific tools."""
import os
from pathlib import Path
import re
import socket
import sqlite3
import sys


def lock_exclusive(stream):
    """Non-blocking lock held until close, always on the same byte on Windows."""
    stream.seek(0)
    if os.name == 'nt':
        import msvcrt
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)


def readonly_samples(folder, name):
    """Opening a missing or renamed sample cannot manufacture a blank database."""
    file = Path(folder) / name
    if file.is_symlink() or not file.is_file():
        raise FileNotFoundError('Missing sample database: ' + name)
    db = sqlite3.connect(file.resolve().as_uri() + '?mode=ro', uri=True, timeout=10)
    db.row_factory = sqlite3.Row
    return db


def verge_root():
    product = 'io.github.clash-verge-rev.clash-verge-rev'
    if sys.platform == 'darwin':
        return Path.home() / 'Library' / 'Application Support' / product
    return Path(os.environ.get('APPDATA', Path.home() / 'AppData' / 'Roaming')) / product


def darwin_uplink(route):
    """Accept a single default physical device. Never select a VPN tunnel."""
    names = re.findall(r'^\s*interface:\s*(\S+)\s*$', route, flags=re.M)
    if len(names) != 1 or not re.fullmatch(r'en[0-9]+', names[0]):
        raise OSError('physical uplink ambiguous or unavailable')
    return names[0]


def darwin_signature(digest, addresses, stats):
    """Only an aggregate and a type label leave this function."""
    identities = []
    for device, rows in addresses.items():
        if not re.fullmatch(r'en[0-9]+', device) or not getattr(stats.get(device), 'isup', False):
            continue
        ips = sorted(row.address for row in rows if row.family in (socket.AF_INET, socket.AF_INET6))
        if ips:
            identities.append([device, ips])
    return {'signature': digest(sorted(identities)),
            'types': ['Ethernet/Wi-Fi'] if identities else []}


def require_windows(message):
    if os.name != 'nt':
        raise OSError(message + ' requires the Windows client. Use offline reports here.')
