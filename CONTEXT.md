# Mouthpiece

Mouthpiece gives an agent a voice on the computer you sit at, so it can call you in when it needs you. When it calls is between you and the agent, in your chat; the agent chooses.

## Language

**Call**:
An agent getting your attention through Mouthpiece: a Chime or a Say. Every Call carries a Why.
_Avoid_: notification, alert, ping

**Chime**:
A Call made with a short sound and no words.

**Say**:
A Call made with a sentence spoken in the Voice.
_Avoid_: speak, TTS, announcement

**Reading**:
An agent speaking a document you asked to hear, one Say per paragraph. You stop it by stopping the agent; the paragraph playing finishes.
_Avoid_: narration, playback

**Why**:
The reason the agent gives for a Call, in its own words.

**Played**:
The outcome of a Call: the sound or sentence has finished. A Call returns only once it is Played.

**Voice**:
The voice every Say is spoken in. A Setting, shared by every client, unless a client has its Own Voice.
_Avoid_: speaker, persona

**Own Voice**:
A Voice one agent speaks in instead of the shared one, so you know which agent is calling. You ask the agent for it, or set it in the client's configuration. Agents are told apart by their client's name, so two windows of the same client share one.

**Model**:
Which Kokoro model renders every Say: **full** (the default, better sound) or **small** (a shorter download). A Setting.
_Avoid_: engine, backend

**Setting**:
One of the two things you choose: the Voice and the Model. You ask an agent to change a Setting, and the agent does; nothing else is configured.

## Relationships

- A **Call** is a **Chime** or a **Say**, and carries one **Why**.
- Every **Say** is spoken in the **Voice**.
- One **Voice** and one **Model** are shared by every agent on the computer; a client with an **Own Voice** speaks in that instead.

## Flagged ambiguities

- "sayit" was the working name; it is taken by an existing service. The product is **Mouthpiece**, installed as `mouthpiece-mcp`.
- An earlier design had an Agreement kept by the server, with Hard Limits (quiet hours, a ceiling on calls per hour) and an Urgency on each Call. Dropped: when to call is settled in the chat, and the agent decides.
