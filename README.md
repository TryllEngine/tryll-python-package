# Tryll Client — Python

Python client library for the **Tryll** on-device small-language-model server. It drives
`tryll_server` over TCP: create agents from workflow graphs, stream replies, handle tool
calls, voice, memory and dialogue state — all locally, no cloud API.

The package **does not contain the server.** It names the server build of its own
version, and the `tryll-client install` command downloads that build, checks it and
installs it once per computer.

## Using an AI coding agent?

Point it at **`AGENTS.md`** (next to this README, and installed inside the package as
`tryll_client/AGENTS.md`). It is a short map of the mental model and the gotchas, with
links into the docs. The full agent-oriented docs index is
<https://docs.tryllengine.com/v0.11/llms.txt>.

## Requirements

- Python **3.11** or newer, with `pip`. The install from GitHub also needs **Git**.
- A computer the Tryll server runs on:
  - **Windows 10 or 11, x64.**
  - **macOS 14 or newer on Apple Silicon** (M1 or later), when the release has a Mac
    server. macOS support is experimental; see
    [macOS support and limits](https://docs.tryllengine.com/v0.11/getting-started/macos-support.html).
  - **Linux and Intel Macs** have no server. The client still installs there, and
    `TryllClient.connect()` to a Tryll server on another computer works.
- Disk space and VRAM/RAM for the models you use (1–8 B parameter GGUF models,
  roughly 0.3–5 GB each). On a Mac the GPU shares system memory (unified memory).

## Install

### 1. The client

```
pip install git+https://github.com/TryllEngine/tryll-python-package
```

This installs the newest release: the `tryll_client` package, the `tryll-client`
command and the one dependency, the `flatbuffers` runtime. To install a fixed version,
add its tag:

```
pip install git+https://github.com/TryllEngine/tryll-python-package@v<version>
```

Without Git, download `tryll_client-<version>-py3-none-any.whl` from the
[Releases page](https://github.com/TryllEngine/tryll-python-package/releases) and
install the file: `pip install tryll_client-<version>-py3-none-any.whl`.

Tryll is not on PyPI yet, so the package must come from this repository. Check the
installed version with `python -c "import tryll_client; print(tryll_client.__version__)"`.

### 2. The server

```
tryll-client install
```

The command shows where the Tryll licence is and asks you to accept it. Telemetry is
part of the licence. Then it downloads the server for your computer, checks its size
and SHA-256, and unpacks it into the per-user server cache. Nothing is downloaded
later: starting a server only uses what is installed.

| Command | What it does |
|---|---|
| `tryll-client install` | Installs the `lite` server (CPU + Vulkan; CPU + Metal on macOS). |
| `tryll-client install --variant full` | Windows only: the server with CUDA for NVIDIA cards. A much larger download. |
| `tryll-client install --accept-licence` | Accepts the licence without the question. A script or a CI job has no terminal to answer on, so it needs this option. Use it only after you have read the licence. |
| `tryll-client install --from-zip PATH` | Installs a server zip that is already on disk, for a computer without network access. Take the zip from the Releases page of the same version. |
| `tryll-client where` | Shows the server builds this client names, the cache folder, what is installed, and which server would be started. |
| `tryll-client remove` | Deletes the installed server of this client's version. |
| `tryll-client licence` | Shows where the licence text is and whether you accepted it. `tryll-client licence --accept` accepts it. |

`python -m tryll_client <command>` runs the same commands when `tryll-client` is not on
your `PATH`.

The server cache is `%LOCALAPPDATA%\Tryll\server\<version>\<variant>\` on Windows and
`~/Library/Application Support/Tryll/server/<version>/lite/` on macOS. The Tryll
plugins for Unity, Unreal and Godot use the same cache. If one of them already
installed the server of this version, `tryll-client where` lists it, and you only
accept the licence: `tryll-client licence --accept`.

## Quick start

The installed server runs in **Client Dev** mode, which needs a project name, a project
folder and a project id. Storage (including downloaded models) goes to
`<project_dir>/TryllStorage/`. The project id is 32 hexadecimal characters: make one
once with `python -c "import uuid; print(uuid.uuid4().hex)"`, keep it with your project
and pass the same value on every start (the server's
[telemetry](https://docs.tryllengine.com/v0.11/reference/telemetry.html) groups events by it).
Without these three arguments the server refuses to start: `run_and_connect` raises
`ServerProcessExitedError` ("server process exited with code 4").

```python
from pathlib import Path

from tryll_client import ModelStatus, TryllClient
from tryll_client.graph import GenerateParams, GraphDescription, SendAnswer

PROJECT_DIR = Path(r"C:/MyPythonGame")
PROJECT_ID = "<your 32 hexadecimal characters>"  # your own id, not one from an example
MODEL = "Llama 3.2 1B Instruct (Q4_K_M)"

# Starts the server that `tryll-client install` installed, on a free port.
with TryllClient.run_and_connect(
    mode="client-dev",
    project_name="MyPythonGame",
    project_dir=PROJECT_DIR,
    project_id=PROJECT_ID,
) as session:
    client = session.client
    client.create_session()

    # Models are never downloaded automatically.
    status = {m.name: m.status for m in client.list_models()}
    if status.get(MODEL) in (None, ModelStatus.Absent, ModelStatus.Incomplete):
        client.download_model(MODEL)

    graph = (
        GraphDescription()
        .add_generate("answer", GenerateParams(
            system_prompt="You are a helpful assistant. Answer in one sentence.",
            send=SendAnswer.Streamed,
        ))
        .set_start_node("answer")
        .set_default_model_name(MODEL)
    )
    with client.create_agent(graph) as agent:
        # Print tokens as they stream in; send_message also returns the full reply.
        agent.set_on_answer_text(lambda node, text, is_delta, is_final: print(text, end="", flush=True))
        agent.send_message("What is a local language model?")
        print()
# The connection is closed here. The server exits by itself about a minute later.
```

The `with` blocks do the clean-up, also when an error ends the script early: the inner
one destroys the agent, the outer one closes the connection. Without `with`, call
`agent.destroy()` and `session.shutdown()` yourself. The server is not killed: it exits
once it has had no session for 60 seconds (`idle_shutdown_timeout`). To stop it at
once, call `session.client.shutdown()` and then `session.server.terminate()`, as the last
two lines inside the `with` block. After the block or `session.shutdown()`,
`terminate()` does nothing: the session has already let go of the server.

When no server can be started, `run_and_connect` raises before anything runs:

- `FileNotFoundError`: no server is installed. The message says what to run.
- `LicenceNotAcceptedError`: a server is installed, but the licence is not accepted on
  this computer. Run `tryll-client licence --accept`.

To start the server yourself instead, use `ManagedServer.start(...)` with the same
`mode` / `project_name` / `project_dir` / `project_id` arguments, then
`with TryllClient.connect(server.host, server.port) as client:`.

### Use another server

`run_and_connect` and `ManagedServer.start` take the server from the first of these
that is set:

1. the `exe` argument, a path to `tryll_server.exe` (`tryll_server` on macOS);
2. the environment variable `TRYLL_SERVER_EXE`;
3. the server cache, for this client's version (`full` before `lite`).

A server you name with `exe` or `TRYLL_SERVER_EXE` must have the same version as the
client. The licence check applies to the server from the cache only.

## Environment variables

| Variable | What it does |
|---|---|
| `TRYLL_SERVER_EXE` | Path of the server executable to start. It wins over the server cache. |
| `TRYLL_SERVER_CACHE` | Another folder for the server cache. The Tryll plugins read it too. |
| `TRYLL_SERVER_BASE_URL` | Another folder URL to download the server zips from (a mirror). The zip must still match the size and SHA-256 this client names. `https` only; `http` is allowed for `127.0.0.1` and `localhost`. |
| `TRYLL_SERVER_DOWNLOAD_TOKEN` | A GitHub token, for server zips in a private repository. It is sent to `api.github.com` only. |
| `TRYLL_APP_DATA` | Moves this client's per-user folder: the default server cache and the record of the accepted licence. Meant for tests and CI. |
| `HTTPS_PROXY` | Honoured by the download. |

## Public API

Import from these places only:

- `tryll_client`: the client, agents, sessions, the server launcher, errors, and the
  result and snapshot types (`tryll_client.__all__`).
- `tryll_client.graph`: `GraphDescription`, the node-parameter classes (`GenerateParams`,
  `ToolCallParams`, …) and their enums (`SendAnswer`, `ToolCallDisposition`, …).
- The submodules the [API reference](https://docs.tryllengine.com/v0.11/reference/client-api/python/index.html)
  documents, for example `tryll_client.managed_server` and `tryll_client.server_install`
  (what the `tryll-client` command does, as functions).

Everything else is private and can change in any release: `tryll_client._generated`
(generated code), `tryll_client.codec`, `tryll_client.wire`, and every name that starts
with an underscore.

## Version matching

The client and the server must come from the **same Tryll release**. `tryll-client
install` always takes the server of the client's own version. The connection handshake
checks the protocol version and refuses a mismatched pair with a
`Protocol version mismatch` error. After you update the client, run
`tryll-client install` again.

## Documentation

- First inference in Python: <https://docs.tryllengine.com/v0.11/getting-started/first-inference-python.html>
- Auto-launch the server: <https://docs.tryllengine.com/v0.11/how-to/auto-launch-server.html>
- Python client API reference, with the `tryll-client` command: <https://docs.tryllengine.com/v0.11/reference/client-api/python/index.html>
- Concepts (graphs, nodes, slots): <https://docs.tryllengine.com/v0.11/concepts/workflows-graphs-nodes.html>
- Release notes: <https://docs.tryllengine.com/v0.11/release-notes/index.html>

## Licence

See `LICENSE.md` in this repository. The installed package holds the same text as
`tryll_client/LICENSE.md`, and `tryll-client licence` prints its path and says whether
you accepted it. Online: <https://docs.tryllengine.com/v0.11/reference/legal/licence.html>.
