# Tryll Engine (Python) — context for AI coding agents

**Tryll plugin version:** 0.11.0

You are looking at the Tryll Python client (`tryll_client`, pip name `tryll-client`). This
file is a **map, not a manual** — it gives you the mental model and the gotchas, then
points at the full docs. Fetch a linked page whenever you need detail; do not guess an API
from its name.

- Full docs index for agents: **<https://docs.tryllengine.com/v0.11/llms.txt>**
- Every page below is also available as clean Markdown by swapping `.html` → `.md`.
- **If this file and the docs disagree, the docs win.** This file ships frozen inside the
  release; the site tracks the current release.

---

## What Tryll is

Tryll runs **small language models on the player's own machine**. A C++ TCP server
(`tryll_server.exe` on Windows, `tryll_server` on macOS) hosts the models; your Python
code drives it over a binary FlatBuffers protocol. No cloud API, no API keys, no
per-token cost, works offline.

**The Python package does not contain the server.** It names the server build of its
own version, and the `tryll-client` command (also `python -m tryll_client`) installs it
once per computer:

- **Get the client** from its GitHub repository:
  `pip install git+https://github.com/TryllEngine/tryll-python-package` (add `@v<version>`
  for a fixed version), or `pip install` the wheel from that repository's Releases page.
  The package is not on PyPI: a `pip install` by package name alone does not find it.
- **Get the server:** `tryll-client install`. It asks the person to accept the Tryll
  licence (telemetry is part of it), downloads the server zip, checks its size and
  SHA-256 and unpacks it into the per-user cache
  (`%LOCALAPPDATA%\Tryll\server\<version>\<variant>\`, on macOS
  `~/Library/Application Support/Tryll/server/<version>/lite/`). `--variant full` is the
  CUDA build (Windows only), `--from-zip PATH` installs a zip that is already on disk.
- **The licence is the person's decision.** Without a terminal `install` needs
  `--accept-licence`. Pass it, or run `tryll-client licence --accept`, only when the
  person has told you they accept the licence. `tryll-client licence` shows where the
  text is.
- **Check:** `tryll-client where` prints which server would be started and exits `0`
  when there is one, `1` when not. `tryll-client remove` deletes the installed server.
- **The cache is shared** with the Tryll plugins for Unity, Unreal and Godot. A server
  of the same version that one of them installed is used as it is; it only needs
  `tryll-client licence --accept`.
- **Platforms:** Windows x64, and macOS 14+ on Apple Silicon when the release has a Mac
  server (experimental; <https://docs.tryllengine.com/v0.11/getting-started/macos-support.md>).
  Linux and Intel Macs have no server: `install` exits `3`, and
  `TryllClient.connect(host, port)` to a server on another computer still works.

The practical consequences: models are **files that must exist on disk** before use, VRAM
and RAM are **your budget to manage**, and the models are **small** (1–8 B) — they need
tighter prompting and guardrails than a frontier cloud model.

## The mental model

A Tryll **agent is not a prompt.** It is a **workflow graph** of typed nodes, authored
once and re-walked on every user turn.

- A **graph** = a set of named **nodes** + a **start node**.
- Each node has **typed params** carrying both its config *and* its exit wiring. Exits are
  plain string fields on the params: `default_exit`, `then_exit`, `triggered_exit`, …
  An empty string means **END**. There is no separate routes/edges array.
- Nodes pass values through **slots** — a per-turn blackboard. A producing node writes a
  slot; `input` selects which slot a downstream node reads. `user_message` is the reserved
  implicit input slot. Mustache templates address slots as `{{slot.<name>}}`.
- `send` decides whether a slot's text goes to the client (`None` / `Whole` / `Streamed`);
  `history_role` decides whether it replays as dialogue history on later turns.

Read these two pages before writing any graph:

- <https://docs.tryllengine.com/v0.11/concepts/workflows-graphs-nodes.md>
- <https://docs.tryllengine.com/v0.11/concepts/slots-and-inter-node-value-passing.md>

## Things that differ from cloud LLM SDKs

These are the mistakes an agent makes by pattern-matching on OpenAI/Anthropic SDKs.

1. **The installed server only runs in Client Dev mode.** The server that
   `tryll-client install` puts in the cache is a ClientDev build: it accepts only
   `--mode client-dev`, and that mode requires `--project-name`, `--project-dir` and
   `--project-id`. A bare `ManagedServer.start()` fails at startup
   (`ServerProcessExitedError`: "server process exited with code 4", invalid arguments),
   and so does one that leaves out any of the three. Always pass
   `mode="client-dev", project_name=..., project_dir=..., project_id=...` to
   `TryllClient.run_and_connect` or `ManagedServer.start`. `project_id` is 32 hexadecimal
   characters: make it once (`uuid.uuid4().hex`), store it with the project and reuse it;
   do not make a new one per run and do not copy one from an example. Storage then
   defaults to `<project_dir>/TryllStorage` and
   downloaded models land in `<project_dir>/TryllStorage/models`.
2. **Models are never auto-downloaded.** Check `client.list_models()` and call
   `client.download_model(name)` first. Creating an agent whose graph references an absent
   model fails fast with `GraphCompilationFailed`. This applies to the voice profile's TTS
   model too.
3. **A session is mandatory and one-shot.** `TryllClient.connect()` only establishes the
   connection; `client.create_session()` must run before anything else, or requests are
   rejected with `SessionNotReady`. A second call fails with `SessionAlreadyExists`.
   `run_and_connect` starts the server and connects; it does **not** create the session.
4. **There is no `stream: bool`.** Use `send=SendAnswer.Streamed` and `history_role` on the
   node params. `agent.send_message(text)` blocks and returns the full reply; register
   `agent.set_on_answer_text(cb)` — `cb(node_name, text, is_delta, is_final)` — to receive
   tokens as they arrive, or use `agent.send_message_nowait(text)`. That returns a
   `concurrent.futures.Future` (a thread future, not an asyncio awaitable) that resolves
   to a `TurnResult`. `send_message` returns the text for a cancelled turn and for a pause
   that timed out too: read `agent.last_turn_status` (`TurnStatus.Success`, `Cancelled`,
   `PauseTimedOut`) to tell a full answer from a cut one. A failed turn raises.
5. **Callbacks run on the client's reader thread.** They must return quickly. A call
   that waits for the server (`send_message`, `resume`, `change_params`, `create_agent`,
   `list_models`, …) raises `TryllError` at once when made in a callback, and sends
   nothing: only that thread could read its reply. From a callback, use
   `send_message_nowait` and `resume_nowait` (variables staged in the callback are sent
   ahead of them), and do not call `.result()` on the Future they return; for anything
   else, hand the work to another thread. An exception a
   callback raises does not end the turn: it is logged on the `tryll_client` logger (the
   traceback the first time, one line per repeat) and passed to `agent.set_on_error(cb)`
   if one is set.
6. **Some params are structural** — fixed for the agent's lifetime. Changing one with
   `agent.change_param(...)` raises `TryllError` `ParamNotMutable`. Rebuild the agent instead.
7. **Storage is usually a relative file path**, not a wire call. Node params like
   `string_storage` / `embedded_string_storage` accept a path resolved against the server's
   storage root. Prefer this over creating storages over the wire.
8. **Turns are cancellable and pausable, not fire-and-forget.** A turn can pause between
   nodes (tool calls, `Pause` node) and **something must resume it**. A pause holds the
   turn open: the agent stays busy and every later `send_message` raises `AgentBusy`
   (3004) until `resume`, `cancel`, or the pause's timeout ends it.
   So if a workflow contains a `Pause` node or a pausing `ToolCall` disposition, register
   `agent.set_on_tool_call_with_id(cb)` (or `set_on_paused`) and resume with
   `agent.resume_nowait(tool_results=[ToolResult(call_id, result_json)])`.
   `Pause.pause_timeout_ms` `0` (the default) waits forever. With a timeout, `timeout_exit`
   continues the graph; an empty `timeout_exit` ends the turn with `PauseTimedOut`.
   `ToolCall.pause_timeout_ms` `0` inherits the server's
   `workflow.tool_call_pause_timeout_ms`, which is **0 (no deadline)** by default and in the
   released server. A source checkout's `data/server-config.json` sets `2000` so
   contributors notice a missing `resume`.
9. **Errors are `TryllError`.** Failed requests raise `tryll_client.TryllError`; the
   message carries the numeric code (`[3003]`, `[3004]`, …) and `err.code` is an
   `ErrorCode` (an `IntEnum`: `err.code == ErrorCode.AgentBusy` and `err.code == 3004`
   both work). Look codes up in the error reference rather than guessing. Two subclasses:
   `TryllTimeoutError` (1003, also a `TimeoutError`) when a call waits longer than its
   `timeout`, and `TryllConnectionError` (also a `ConnectionError`) when the connection
   cannot be opened (1001) or is lost (1002). Both are `OSError` too, so put
   `except TryllError` before `except OSError`. After 1002 the client is dead: connect
   again and re-create agents.
   A `send_message` that times out **cancels the turn** (`CancelMode.StopAndKeep`), so the
   agent is free again; a paused turn is left open and the error says so. A
   `future.result(timeout)` that times out raises the built-in `TimeoutError` and cancels
   nothing: call `agent.cancel()`.
   `agent.set_on_error(cb)` gets what no call receives: a callback of the agent that
   raised, an error response nobody waits for, and a lost connection. It is not called
   for an error that a call raises or a future holds.
   Starting the server process raises built-in exceptions, not `TryllError`:
   `FileNotFoundError`, `OSError`, a plain `TimeoutError` when the server runs but its
   port does not open in time, and `ServerProcessExitedError` (a `RuntimeError` with
   `exit_code`) as soon as the server exits before its port opened.
   **Nothing is downloaded when a server is started.** `exe` is optional in
   `run_and_connect` and `ManagedServer.start`: without it the server is the one the
   environment variable `TRYLL_SERVER_EXE` names, else the one in the cache. With no
   server installed the call raises `FileNotFoundError`, and the message says to run
   `tryll-client install`. With a server in the cache and the licence not accepted it
   raises `LicenceNotAcceptedError` (a `RuntimeError`); a server named by `exe` or
   `TRYLL_SERVER_EXE` is not checked. Do not answer either error by downloading a
   server yourself: tell the person which command to run.
10. **Import from `tryll_client` and `tryll_client.graph` only.** Those two, and the
    submodules the API reference documents, are the public API. `tryll_client._generated`,
    `codec` and `wire` are private and change without notice.

## Python API map

| You want to… | Use |
|---|---|
| Install, find or remove the server | Command line: `tryll-client install`, `where`, `remove`, `licence`. From Python: `tryll_client.server_install` (`install_server`, `find_installed_server`, `resolve_server_exe`, `remove_server`, `is_licence_accepted`); errors `ServerInstallError` (`.code`) and `LicenceNotAcceptedError` |
| Start the server and connect in one call | `TryllClient.run_and_connect(mode="client-dev", project_name=..., project_dir=..., project_id=...)` → `ConnectedSession` (context manager; `.client`, `.server`). It starts the installed server on a free port (`session.server.port`); `exe=...` starts another one |
| Own the server process yourself | `ManagedServer.start(...)` (same launch args), then `TryllClient.connect(server.host, server.port)` |
| Connect to a server that is already running | `with TryllClient.connect(host, port, timeout=30.0) as client:` (the block closes the connection) |
| Create the session (once) | `client.create_session()` |
| List / download / load models | `client.list_models()` → `ModelInfo(name, status, model_type, engine, context_size, default_sampling, local_path, …)`; `client.download_model(name, on_progress)`; `client.load_model(...)` |
| Build a graph | `GraphDescription()` + typed `add_<node>` methods (`add_generate`, …), `set_start_node`, `set_default_model_name` |
| Node params and their enums | `tryll_client.graph` (`GenerateParams`, `SamplingOverrides`, `SendAnswer`, `ToolCallDisposition`, …) |
| Create / destroy an agent | `with client.create_agent(graph, variables=..., voice=...) as agent:` (an `AgentProxy`; the block destroys it), or `agent.destroy()` |
| Drive a turn | `agent.send_message(text)` (blocking) / `agent.send_message_nowait(text)` (`Future`) |
| Stream text | `agent.set_on_answer_text(cb)` |
| Handle tool calls | `agent.set_on_tool_call_with_id(cb)` + `agent.resume_nowait(tool_results=[ToolResult(...)])` |
| Per-agent variables | `create_agent(variables={...})`; `agent.variables` |
| Change node params at runtime | `agent.change_param(...)` / `agent.change_params(...)` |
| Give an agent a voice | `VoiceProfile` on `create_agent(voice=...)`; `agent.set_voice(...)`; audio via `set_on_tts_audio` (`WavWriter` saves it) |
| Save / restore dialogue | `agent.save_dialog(...)` / `agent.load_dialog(...)`, `export_dialog` / `import_dialog` |
| Live RAM / VRAM | `client.get_memory_consumption()` → `MemorySnapshot` |
| Shut down | leave the `with` block of the `ConnectedSession` or the `TryllClient`, or call `client.shutdown()` (alias `close()`; safe to call twice). The server is not killed: it exits by itself after 60 s without a session (`idle_shutdown_timeout`). To stop it at once, call `session.client.shutdown()` then `session.server.terminate()` inside the `with` block; after the block or `session.shutdown()`, `terminate()` finds no process and does nothing |

Shape of a minimal integration:

1. Make sure the server is installed: `tryll-client where` exits `0`. If not, the person
   runs `tryll-client install` once (it asks for the licence).
2. `with TryllClient.run_and_connect(mode="client-dev", project_name="MyGame",
   project_dir=..., project_id=...) as session:` and take `client = session.client`.
3. `client.create_session()`.
4. If `list_models()` reports the model `Absent`, `download_model(name)`.
5. Build a `GraphDescription` with one `add_generate` node, then
   `with client.create_agent(graph) as agent:`.
6. `agent.send_message("…")` to drive a turn.

Full walkthrough: <https://docs.tryllengine.com/v0.11/getting-started/first-inference-python.md>

## Where to look for what

| Question | Page |
|---|---|
| What does this term mean? | [glossary](https://docs.tryllengine.com/v0.11/reference/glossary.md) |
| Which node do I need? | [nodes index](https://docs.tryllengine.com/v0.11/reference/nodes/index.md) |
| What params does node X take? | `reference/nodes/<node>.md` |
| Every field on agent creation | [agent-parameters](https://docs.tryllengine.com/v0.11/reference/agent-parameters.md) |
| What does this error code mean? | [error-codes](https://docs.tryllengine.com/v0.11/reference/error-codes.md) |
| Start the server from Python | [auto-launch the server](https://docs.tryllengine.com/v0.11/how-to/auto-launch-server.md) |
| Simplest working graph | [build a chat agent](https://docs.tryllengine.com/v0.11/how-to/build-chat-agent-with-graph.md) |
| Stream tokens to a UI | [stream answers to a UI](https://docs.tryllengine.com/v0.11/how-to/stream-answers-to-ui.md) |
| Answer from my own data (RAG) | [create a RAG assistant](https://docs.tryllengine.com/v0.11/how-to/create-simple-rag-assistant.md) |
| Give an NPC a voice | [add voice output](https://docs.tryllengine.com/v0.11/how-to/add-voice-to-an-agent.md) |
| Let the model call game code | [tool calls](https://docs.tryllengine.com/v0.11/how-to/define-and-handle-tool-calls.md) |
| Which model for tool calls | [compare tool-call models](https://docs.tryllengine.com/v0.11/how-to/compare-tool-call-models.md) |
| Shape a tool schema / prompt | [design a tool-call prompt](https://docs.tryllengine.com/v0.11/how-to/design-a-tool-call-prompt.md) |
| Feed game state into prompts | [drive prompts from game state](https://docs.tryllengine.com/v0.11/how-to/drive-prompts-and-retrieval-from-game-state.md) |
| Live server RAM / VRAM | [inspect server memory](https://docs.tryllengine.com/v0.11/how-to/inspect-server-memory.md) |
| Force JSON / structured output | [constrain with a grammar](https://docs.tryllengine.com/v0.11/how-to/constrain-output-with-a-grammar.md) |
| RAM / VRAM cost | [estimate memory footprint](https://docs.tryllengine.com/v0.11/how-to/estimate-memory-footprint.md) |
| Python API details, the `tryll-client` command, its exit codes | [Python client API](https://docs.tryllengine.com/v0.11/reference/client-api/python/index.md) |

## Do not

- **Do not edit anything under `tryll_client/_generated/`, and do not import from it.** It
  is generated from the wire schema and will be overwritten. Node params and builder
  methods are defined there; import them from `tryll_client.graph`.
- **Do not edit the installed server folder** (the per-user cache, or a plugin's own
  server folder), and never copy files into it. Change it only with
  `tryll-client install` and `tryll-client remove`.
- **Do not accept the Tryll licence for the person.** No `--accept-licence`, no
  `tryll-client licence --accept` and no `accept_licence()` unless they said so.
- Do not download a server at run time. Starting a server never downloads one, by
  design.
- Do not mix a client and a server from different Tryll versions. The connection
  handshake rejects a protocol mismatch.
- Do not invent node types, param names, or exit names. Check the node reference page.
- Do not assume a model name is valid. List the catalog with `client.list_models()`.
