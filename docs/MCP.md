# Read-only MCP server

CareerGraph AI includes a small, read-only [Model Context Protocol](https://modelcontextprotocol.io/)
server over stdio. It lets a local MCP client inspect the curated occupation, learning-resource and
skill-dependency data without giving the client access to user accounts, resumes, mentorship records
or write operations.

## Status

- **Implemented and tested locally** with a subprocess JSON-RPC test suite.
- **No official MCP SDK is installed.** The server implements only the stable subset needed for
  tool discovery and calls, using the Python standard library.
- **Not exposed over the network.** The transport is stdin/stdout, intended for a local client
  process. There is no HTTP listener, authentication layer or multi-user authorization.
- **No database access.** Tools read the checked-in curated datasets and the in-memory skill graph.

This is not a claim of full MCP conformance or a production multi-tenant integration.

## Run

From `backend/`:

```bash
python -m app.mcp_server
```

Example client command configuration:

```json
{
  "command": "python",
  "args": ["-m", "app.mcp_server"],
  "cwd": "/absolute/path/to/careergraph-ai/backend"
}
```

The process speaks newline-delimited JSON-RPC 2.0 on stdin/stdout. Logs and errors are not written
to stdout; a malformed line receives a JSON-RPC parse error so the stream stays usable.

## Supported protocol subset

| Method | Behaviour |
| --- | --- |
| `initialize` | Returns the tested `2024-11-05` protocol version (unsupported requests fall back to it), `tools` capability and server info |
| `notifications/initialized` | Accepted; no response |
| `ping` | Returns an empty result |
| `tools/list` | Lists the six read-only tools with JSON Schemas |
| `tools/call` | Calls one tool and returns MCP text content |

Unknown methods return JSON-RPC `-32601`; invalid tool arguments return `-32602`; tool-level
failures return a normal result with `isError: true` and a safe message.

## Tools

| Tool | Input | Returns |
| --- | --- | --- |
| `list_occupations` | none | Curated occupation catalog with required-skill counts |
| `get_occupation` | `key` | Occupation with required/optional skills and weights |
| `dataset_metadata` | none | ESCO and O*NET version, licence and attribution metadata |
| `get_learning_resources` | optional `skill` (name or slug) | Catalog, or resources, practice projects and prerequisites for one skill |
| `skill_dependencies` | `skill` | Curated prerequisites and dependents from the in-memory graph |
| `recommend_occupations` | `skills[]`, optional `limit` | TF-IDF lexical ranking over O*NET text, with evidence and methodology |

`recommend_occupations` is explicitly a lexical baseline. It is not a trained model, a hiring
probability or a qualification judgement, and the tool returns that limitation with its results.

## Security boundaries

- No access to `User`, `StudentProfile`, `Resume`, mentorship, assessment-attempt or verification
  tables.
- No fixture or environment loading is required; the server does not read `.env` secrets.
- No filesystem writes, network requests or graph mutations.
- The in-memory graph is forced even if `GRAPH_BACKEND=neo4j`, so the server has no database
  credentials and no external dependency.
- A local MCP client inherits the permissions of the user running the process. Do not expose this
  stdio process through a network bridge without adding authentication, per-tool authorization and
  request limits.

## Test

From `backend/`:

```bash
python -m pytest tests/test_mcp_server.py -q
```

The tests start `python -m app.mcp_server`, send real JSON-RPC messages and assert responses,
curated data and error handling.

## Related documentation

- [API](API.md)
- [Security](SECURITY.md)
- [Architecture](ARCHITECTURE.md)
