"""The one error a tool raises: its message is what the agent repeats to you (docs/api.md, Errors)."""


class MouthpieceError(Exception):
    """A failure the agent can tell you about in plain English."""


NOT_BUILT = "Mouthpiece is not built yet: this tool answers once its slice is done."
