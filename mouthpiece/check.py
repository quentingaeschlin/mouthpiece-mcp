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
    in_use = settings.read(system.config_dir)
    lines = ["Mouthpiece check",
             f"System: {platform.system()} {platform.release()}, Python {platform.python_version()}",
             f"Voice: {in_use['voice']}",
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
