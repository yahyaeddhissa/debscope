"""Application-wide settings that are saved as soon as they change."""

import logging
from dataclasses import replace
from typing import Any, ClassVar

from gi.repository import GObject

from debscope.core.settings import Settings, changed_fields, load_settings, save_settings

log = logging.getLogger(__name__)


class SettingsStore(GObject.Object):
    """Holds the current Settings; emits ``changed`` once per changed field name."""

    __gsignals__: ClassVar[dict[str, Any]] = {
        "changed": (GObject.SignalFlags.RUN_FIRST, None, (str,)),
    }

    def __init__(self) -> None:
        super().__init__()
        self._settings = load_settings()

    @property
    def current(self) -> Settings:
        """The current, immutable settings (safe to hand to worker threads)."""
        return self._settings

    def update(self, **changes: Any) -> None:
        """Apply *changes* (Settings field names), save, and notify listeners."""
        updated = replace(self._settings, **changes)
        changed = changed_fields(self._settings, updated)
        if not changed:
            return
        self._settings = updated
        try:
            save_settings(updated)
        except OSError as error:
            log.warning("Could not save settings: %s", error)
        for name in sorted(changed):
            self.emit("changed", name)
