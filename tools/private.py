"""Where performance data lives: analytics/ in the PRIVATE art store, never in this public repository (owner, 2026-12-25).

WR_ART_STORE points at the store. Every tool that reads or writes a performance number asks here, and stops when the store is missing
or the path would land in the public repository.
"""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def inside(path, root): return os.path.commonpath([os.path.realpath(path), os.path.realpath(root)]) == os.path.realpath(root)


def home(*parts, store=None):
    s = store or os.environ.get('WR_ART_STORE')
    if not s or not os.path.isdir(s): raise SystemExit('performance data is private: set WR_ART_STORE to the art store clone. Nothing was read or written.')
    if inside(s, ROOT): raise SystemExit('the art store must not sit inside the public repository')
    return os.path.join(s, 'analytics', *parts)


def out(path):
    """A path a report may be written to: anywhere except the public repository."""
    if inside(os.path.dirname(os.path.abspath(path)), ROOT): raise SystemExit(f'{path}: performance reports are private. Write to {home("reports")}.')
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True); return path
