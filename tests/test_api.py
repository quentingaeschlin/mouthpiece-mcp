"""The server offers the five tools of docs/api.md, with their parameters, and nothing else."""
import asyncio

from mouthpiece import server

API = {"chime": ["why"], "say": ["text", "why"], "voices": [],
       "set_voice": ["name", "just_this_agent"], "set_model": ["name"]}
OPTIONAL = {"just_this_agent"}
EXPECTED = {name: sorted(params) for name, params in API.items()}
REQUIRED = {name: sorted(p for p in params if p not in OPTIONAL) for name, params in API.items()}


def schemas(key):
    found = asyncio.run(server.app.list_tools())
    return {t.name: sorted(t.input_schema.get(key, {})) for t in found}


def test_five_tools_with_their_parameters():
    assert schemas("properties") == EXPECTED


def test_every_parameter_is_required_but_just_this_agent():
    assert schemas("required") == REQUIRED


def test_say_tells_the_agent_to_read_by_paragraph():
    assert server.SAY.count("once per paragraph") == 1


def refused_over_mcp(tool, args):
    from mcp.server.mcpserver.exceptions import ToolError
    try:
        asyncio.run(server.app.call_tool(tool, args))
    except ToolError as exc:
        return str(exc).split(": ", 1)[1]
    return None


def test_an_error_reaches_the_agent_in_plain_english():
    # mcp 2.x hides any error but its own ToolError behind "Error executing tool …".
    assert refused_over_mcp("set_model", {"name": "medium"}) == "Unknown model 'medium'. Valid models: full, small."
