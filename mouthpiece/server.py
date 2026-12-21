"""The MCP server over stdio: five tools with their final schemas (docs/api.md)."""
from __future__ import annotations

import sys
import threading

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from . import check, tools
from .errors import MouthpieceError
from .system import prefetch, real_system

CHIME = ("Play a short sound to call the user to the computer. Use it when the user asked to be "
         "told, and a sound is enough. `why` is your reason, in a few words.")
SAY = ("Speak a sentence aloud on the user's computer, in their chosen voice. Use it when the user "
       "asked to be told, or asked you to read something to them. To read a long text, call this "
       "once per paragraph. Returns once the text has been spoken. `why` is your reason, in a few "
       "words.")
VOICES = "List the voices, with the voice and the model in use now."
SET_VOICE = ("Change the voice every agent on this computer speaks in. Only when the user asks. "
             "`name` is one of the names `voices` lists. A client whose MCP config sets "
             "MOUTHPIECE_VOICE keeps that voice; `voices` says so.")
SET_MODEL = ("Change the speech model: `full` (better sound) or `small` (a shorter download). "
             "Only when the user asks.")

app = MCPServer("Mouthpiece")
_system = None


def answered(call):
    """The tool's answer, or its MouthpieceError as a ToolError, which the SDK passes on word for word."""
    try:
        return call()
    except MouthpieceError as exc:
        raise ToolError(str(exc)) from None


def system():
    """The real System, built on the first Call."""
    global _system
    if _system is None:
        _system = real_system()
    return _system


@app.tool(description=CHIME)
def chime(why: str) -> dict:
    return answered(lambda: tools.chime(why, system()))


@app.tool(description=SAY)
def say(text: str, why: str) -> dict:
    return answered(lambda: tools.say(text, why, system()))


@app.tool(description=VOICES)
def voices() -> dict:
    return answered(lambda: tools.voices(system()))


@app.tool(description=SET_VOICE)
def set_voice(name: str) -> dict:
    return answered(lambda: tools.set_voice(name, system()))


@app.tool(description=SET_MODEL)
def set_model(name: str) -> dict:
    return answered(lambda: tools.set_model(name, system()))


def main(argv=None) -> int:
    """`mouthpiece-mcp` runs the server; `mouthpiece-mcp --check` plays, says and reports."""
    argv = sys.argv[1:] if argv is None else argv
    if "--check" in argv:
        code, _lines = check.report(system(), out=lambda line: print(line, flush=True))
        return code
    # The Kokoro files download while the agent starts, so its first Say rarely waits for them.
    here = system()
    threading.Thread(target=prefetch, args=(here.config_dir, here.cache_dir), daemon=True).start()
    app.run()
    return 0
