"""Build a SystemSnapshot on a worker thread without blocking the GTK main loop."""

import threading
from collections.abc import Callable
from typing import TypeVar

from gi.repository import GLib

from debscope.core.settings import Settings
from debscope.core.snapshot import SystemSnapshot, build_snapshot

T = TypeVar("T")


def load_snapshot_async(
    settings: Settings,
    on_progress: Callable[[str], None],
    on_loaded: Callable[[SystemSnapshot], None],
    on_failed: Callable[[str], None],
) -> None:
    """Load the snapshot in the background; callbacks run on the main loop.

    python-apt objects never leave the worker thread: the snapshot handed to
    *on_loaded* only holds plain dataclasses. Callers must not start a second
    load before the first one reports back.
    """

    def work() -> None:
        try:
            snapshot = build_snapshot(
                settings, progress=lambda message: _post(on_progress, message)
            )
        except Exception as error:  # apt lock, broken cache, dpkg-query failure, ...
            _post(on_failed, str(error))
            return
        _post(on_loaded, snapshot)

    threading.Thread(target=work, name="debscope-loader", daemon=True).start()


def _post(callback: Callable[[T], None], value: T) -> None:
    def deliver() -> bool:
        callback(value)
        return bool(GLib.SOURCE_REMOVE)

    GLib.idle_add(deliver)
