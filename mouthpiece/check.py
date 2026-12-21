"""`mouthpiece-mcp --check`: play the Chime, say one sentence in the Voice, and report what was found."""
from __future__ import annotations

import platform

from . import settings
from . import tools
from .errors import MouthpieceError
from .system import System

SENTENCE = "Mouthpiece is working."


def report(system: System, out=None) -> tuple:
    """What `--check` found and played: a code, 0 when both Calls played, and the lines to print;
    `out`, when given, has each line as soon as it is known."""
    head = ["Mouthpiece check",
            f"System: {platform.system()} {platform.release()}, Python {platform.python_version()}"]
    try:
        in_use = settings.read(system.config_dir)
        own = settings.own_voice()
    except MouthpieceError as error:
        lines = head + [f"Settings: failed: {error}"]
        for line in lines if out else ():
            out(line)
        return 1, lines
    lines = head + [f"Voice: {in_use['voice']}" + (f", from {settings.OWN_VOICE}" if own else ""),
             f"Model: {in_use['model']}",
             f"Settings: {system.config_dir / settings.FILE}",
             f"Model files: {system.cache_dir}"]
    if out:
        for line in lines:
            out(line)
    code = 0
    for label, call in (("Chime", lambda: tools.chime("check", system)),
                        ("Say", lambda: tools.say(SENTENCE, "check", system))):
        try:
            call()
        except MouthpieceError as error:
            lines.append(f"{label}: failed: {error}")
            code = 1
        else:
            lines.append(f"{label}: played")
        if out:
            out(lines[-1])
    return code, lines
