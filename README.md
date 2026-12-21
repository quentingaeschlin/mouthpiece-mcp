# Mouthpiece

**A voice for your agents, on the computer you sit at.**

Mouthpiece is an MCP server that lets an agent working without you call you in: a chime, or a sentence in a natural voice. Tell the agent in your chat when you want to hear from it; it decides when to call.

- **Local.** Kokoro speech on your own CPU: no account, no key, nothing leaves the machine.
- **Any agent.** Plain MCP over stdio: Claude Desktop, Claude Code, Cursor, VS Code and other MCP clients, on macOS, Windows and Linux.
- **One command.** `uvx mouthpiece-mcp`. The only settings are the voice and the model, and your agent changes them when you ask.

## Install

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). Mouthpiece fetches its Python and its
Kokoro files on first use (about 350 MB, once). Check it first, on the computer that should speak:

```sh
uvx mouthpiece-mcp --check
```

You should hear a chime, then "Mouthpiece is working."

### Claude Code

```sh
claude mcp add mouthpiece -- uvx mouthpiece-mcp
```

### Claude Desktop, Cursor, VS Code and other clients

Add this server to the client's MCP configuration:

```json
{
  "mcpServers": {
    "mouthpiece": { "command": "uvx", "args": ["mouthpiece-mcp"] }
  }
}
```

The first start fetches Kokoro's files in the background; until they are in, a first Say waits for them.
To run Mouthpiece from a downloaded wheel instead (`uvx --from <path-to-wheel> mouthpiece-mcp`), keep the
wheel in a folder whose path has no spaces: some clients split the path at a space and cannot start it.

Then tell your agent when you want to hear from it: "chime when you are done, and say what you need if you
are stuck." To change the voice, ask it: "use a British voice."

Running several agents? Give each client its own voice, so you know who is calling, with `env` in its
configuration: `"mouthpiece": { "command": "uvx", "args": ["mouthpiece-mcp"], "env": { "MOUTHPIECE_VOICE": "am_michael" } }`.

Tested on Windows and Linux by hand, and on macOS, Windows and Linux in CI.
See [docs/api.md](docs/api.md) for the tools and [docs/positioning.md](docs/positioning.md) for why it exists.

## Something does not work

Open an issue with the output of `uvx mouthpiece-mcp --check`.

## Licence

MIT. See [CREDITS.md](CREDITS.md) for the work Mouthpiece builds on.
