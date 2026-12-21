# API

Mouthpiece is an MCP server over stdio. It has five tools, and one command for people: `--check`. Terms are defined in [CONTEXT.md](../CONTEXT.md).

## Tools

### `chime(why)`

Plays a short sound.

- `why` (string, required): the reason for the Call.
- Returns once the sound has finished: `{"played": "chime"}`.

### `say(text, why)`

Speaks `text` in the Voice.

- `text` (string, required): the sentence to speak.
- `why` (string, required): the reason for the Call.
- Returns once the text has finished: `{"played": "say", "voice": "<name>"}`.
- The text is rendered sentence by sentence and each sentence plays while the next renders, so speech starts within a second or two, whatever the length.
- The tool's description tells the agent to read a long text one paragraph per Say, so each Call stays well under any client's timeout.

### `voices()`

- Returns `{"voices": ["af_heart", ...], "voice": "<name>", "model": "full" | "small", "shared_voice": "<name>"}`: `voice` is the one this agent speaks in. When that is not the shared Voice, `"voice_set_by"` says why: `"set_voice for this agent"` or `"MOUTHPIECE_VOICE"`.

### `set_voice(name, just_this_agent)`

Changes the Voice, from the next Say on.

- `name` (string, required): one of the names `voices()` returns.
- `just_this_agent` (boolean, optional, default `false`): `false` changes the shared Voice, for every agent and client on this computer. `true` gives only the calling agent an Own Voice, so you know it by its voice; the name `shared` gives it the shared Voice again.
- Returns `{"voice": "<name>"}`, or `{"voice": "<name>", "for": "<client>"}` for an Own Voice.
- An Own Voice is kept under the client's name from the MCP handshake (`claude-code`, `cursor`…); two windows of the same client share it. A client that gives no name cannot have one this way, and is told to use `MOUTHPIECE_VOICE`.
- An unknown name changes nothing and is an error that lists the valid names.
- A client whose configuration sets `MOUTHPIECE_VOICE` keeps that voice.

### `set_model(name)`

Changes the Model, for every agent and client on this computer, from the next Say on.

- `name`: `full` or `small`.
- Returns `{"model": "<name>"}`.
- Any other name changes nothing and is an error that lists the valid names.

## Behaviour

- One Call plays at a time on the computer, across every client: a Call made while another plays waits for it, so two Calls never talk over each other. A Call that has waited 60 s without its turn returns an error saying another Call is still playing.
- There is no queue between sessions and no limit on Calls: when to call is settled between you and the agent.
- The Voice and the Model are kept in one file in the user's config folder and are shared by every client. Until they are set, they are `af_heart` and `full`.
- A Model's files download into the user's cache folder the first time a Say needs them, from kokoro-onnx's `model-files-v1.1` release: `full` is 325 MB, `small` 114 MB, and the voices 28 MB, each checked against its SHA-256. A download is written beside its file and moved into place only once checked. That Say returns once the download has finished and the sentence has played. A failed download is an error that says why; the next Say tries again.
- An agent can have an Own Voice, so that with several agents at work each is known by its voice. Ask it ("use a voice of your own"), and it calls `set_voice(name, just_this_agent=true)`. Or set `MOUTHPIECE_VOICE` in the `env` of the client's MCP configuration, which wins over both; an unknown name there is an error on every Say until it is fixed.
- Nothing else is configured.

## Errors

Every failure is an MCP tool error with a plain-English message an agent can repeat to you word for word. Nothing fails silently.

| Case | Error |
| --- | --- |
| No audio output device | Says so, and names the backends miniaudio found |
| A Model's download fails | Gives the cause and the download address, so the files can be fetched by hand; the next Say tries again |
| `text` is empty | Says so; a long `text` is spoken as given, with no cap |
| The Model renders no sound | Says so; for `small`, asks to switch to `full` |
| Another Call is still playing after 60 s | Says so |
| An unknown Voice or Model name | Lists the valid names |
| `MOUTHPIECE_VOICE` is not a voice | Says so, and lists the valid names |

## `--check`

`uvx mouthpiece-mcp --check` plays the Chime and says one sentence in the Voice, without an agent, and prints what it found: system, Python, audio backends, Voice, Model and where its files are. A bug report starts with its output.

## Platforms

- macOS, Windows and Linux, on Python 3.11 to 3.13 (`uvx` fetches a matching Python).
- The folders: on Linux `$XDG_CONFIG_HOME/mouthpiece` and `$XDG_CACHE_HOME/mouthpiece` (or `~/.config`, `~/.cache`); on macOS `~/Library/Application Support/mouthpiece` and `~/Library/Caches/mouthpiece`; on Windows `%USERPROFILE%\.mouthpiece\config` and `%USERPROFILE%\.mouthpiece\cache`, outside AppData, which Windows gives each packaged app (Claude Desktop among them) its own copy of.
- British voices (`b…`) speak British English, the others American English.
- On Apple Silicon Macs the `small` model renders no sound; `full`, the default, works. A Say in `small` there says so and asks to switch.
- Sound is played through miniaudio, whose wheels need no system library; the chime is a tone Mouthpiece generates.
- Playback sits behind one seam, so tests check what would play without making a sound.
- Calls take turns through a lock file in Mouthpiece's cache folder (the `filelock` package); the system frees it if a process dies.
