# HTTP API

## Structure

- **API-1** FastAPI and uvicorn MUST be imported on first use. A command that
  starts no server does not pay for them.
- **API-2** Each capability MUST offer one `router` with no prefix, in
  `api/`. The host mounts it at `/api/v1/<capability>`.
- **API-3** A host MUST build its application with one factory
  (`stdkit.api.create_app`). The factory mounts the routers of the installed
  capabilities. A new resource is a schema, a function of the core or the
  session, and a route.
- **API-4** Request and response bodies MUST be pydantic models in
  `api/schemas.py`.
- **API-5** An endpoint MUST call the function of the core or the session
  that the other front ends call. It holds no logic of its own.
- **API-6** A feature MUST land with its endpoint when the capability has an
  API.
- **API-7** The path MUST carry the version (`/api/v1`). A change that breaks
  a client is `/api/v2`.
- **API-8** The interactive documentation (`/docs`, `/redoc`) MUST be off. It
  loads scripts from another server, and the tools work with no route out.
  The OpenAPI document is served at `/api/openapi.json`.
- **API-9** An error response MUST be JSON with a `detail` that follows the
  wording rules of `interface.md`. A `ToolError` becomes a 4xx response; it
  is not a 500.

## Streams

- **API-20** Events that the server originates (progress of a job, a change
  of the session) MUST be server-sent events (`text/event-stream`).
- **API-21** The reply to one request that arrives in parts MUST be
  newline-delimited JSON (`application/x-ndjson`).
- **API-22** A WebSocket SHOULD be used only where both sides send all the
  time.
- **API-23** Every event MUST have a type. A failure is an event of the type
  `error` with its cause, not a connection that ends.
- **API-24** The generator of a stream MUST check
  `request.is_disconnected()`. When the client is gone, the work behind the
  stream stops.
- **API-25** A stream MUST read the session. It holds no state of its own.

## Exposure

- **API-30** A server MUST listen on `127.0.0.1` by default.
- **API-31** A server MUST listen on another address only after a manual
  action of the user that names the exposure: an option on the command line,
  or a confirmation in two steps in the interface. A setting alone is enough
  only when it is user-only (`CFG-21`).
- **API-32** A server that listens beyond loopback MUST say so at startup on
  stderr, with the address, and MUST show it in each interactive front end
  for as long as it lasts.
- **API-33** A request that changes state and comes from another origin MUST
  be refused (`stdkit.api` installs this check). A web page in the browser of
  the user can reach `127.0.0.1` as well as the tool can.
- **API-34** A route MUST NOT take a path of the file system from the client. A
  file is addressed by an identifier, or by a path that is resolved inside
  one root and checked.
- **API-35** A file of the user that is served MUST carry headers that stop
  scripts: `Content-Security-Policy` with `sandbox`, and
  `X-Content-Type-Options: nosniff`.
- **API-36** Whether a server that listens beyond loopback asks for a
  password is the decision of the project. When it does:
  the role of a request MUST come from the peer address of the connection and
  never from a header; wrong attempts MUST be limited per address; and a
  change of the password MUST end the sessions that were opened with the old
  one.
