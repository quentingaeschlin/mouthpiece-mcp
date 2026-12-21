# Positioning

## What Mouthpiece is

Mouthpiece gives an agent a voice on the computer you sit at. It is an MCP server with five tools: `chime`, a short sound; `say`, a sentence in a natural voice; `voices`, `set_voice` and `set_model`, to see and change the two settings. See [api.md](api.md). You tell the agent in your chat when to call you ("tell me when you are done and I need to step in"); the agent decides when to use them. It speaks with Kokoro, locally, with no account and no cloud.

It began as the call-in channel of the Socle estate, where agents run unattended for hours and speak on the Owner's laptop when work is done or needs a decision.

## The field, December 2026

| Kind | Examples | What it leaves open |
| --- | --- | --- |
| Cloud speech APIs | ElevenLabs' official server, OpenAI TTS, edge-tts | An account and a key; the text leaves the machine; some calls cost money. |
| Read every reply aloud | Claude Code hooks (Stop, Notification), cc-vox, claude-voice, AgentVibes | Fixed rules in a config file; the agent does not choose; one client only. |
| Talk with the agent | VoiceMode (Whisper and Kokoro, local or OpenAI-compatible) | Built for a conversation at your desk, not for being called in. |
| A local speech tool for the agent | At least eight Kokoro servers: kokoro-tts-mcp, mcp-kokoro-tts, kokoro-mcp, local-tts-mcp and others | Setup varies: config files, Docker, model downloads by hand, a GPU or one platform. |

A local Kokoro voice for agents is not new. Mouthpiece aims to be the simplest one to install and use.

## Design principles

1. **The agent chooses.** Mouthpiece has no rules of its own about when to call. You settle that with the agent in your chat.
2. **Attention before speech.** `chime` for "come and look", `say` for a sentence. Every call says why.
3. **Two settings.** The voice you want to hear and the Kokoro model (full by default, or small for a shorter download): ask any agent to change them, and every agent on your computer uses them. Nothing else to configure.
4. **Any agent, any platform.** Plain MCP over stdio, on macOS, Windows and Linux; no client-specific features.
5. **One command.** `uvx mouthpiece-mcp`; Kokoro downloads on first use.

## Later, not in the first release

- A `.mcpb` bundle for one-click install in Claude Desktop.
- Rendering on another machine (a GPU, or an agent far from you) and playing where you are.
- More than one voice, and other languages.

## What Mouthpiece is not

- Not a screen reader, and not a reader of every reply. It does read a document aloud when you ask the agent to, one paragraph at a time.
- Not a voice conversation: it does not listen.
- Not a cloud service: nothing it is asked to say leaves the machine.

## Licence

MIT. Kokoro's weights (Apache 2.0) download on first use and are never in this repository or its releases. espeak-ng (GPL), which the pronunciation step uses, reaches the user from PyPI as a dependency of kokoro-onnx and is never shipped in this repository or its releases.
