"""Gettext setup shared by the CLI and the UI.

Translations are looked up in the system locale directory
(``/usr/share/locale``); missing catalogs fall back to the English source strings.
"""

import gettext

DOMAIN = "debscope"

_translation = gettext.translation(DOMAIN, fallback=True)
_ = _translation.gettext
ngettext = _translation.ngettext
