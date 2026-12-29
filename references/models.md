# Clients of a language model server

A capability that uses a language model talks to a server: a local one, or one
with a common API. The connection is behind one interface, so that the server
can be changed and the capability can be tested without one.

## The interface

- **LLM-1** A capability MUST reach a model through the `ModelServer`
  protocol of `stdkit.models`. It does not build requests to a server itself.
- **LLM-2** Each kind of server MUST be one implementation of the protocol.
  The rest of the capability does not know which server answers.
- **LLM-3** The core MUST take the `ModelServer` as an argument. The front
  end builds it from the settings.
- **LLM-4** Tests MUST use `stdkit.testing.FakeModelServer`. No test needs a
  running server.

## Settings

- **LLM-10** The connection MUST be read from the shared table
  `[model_server]` (`stdkit.models.ModelServerSettings`): the provider, the
  address, the key, the default model and the time limit.
  A capability that uses the table registers it, so that `config show` lists
  it: `model_server = "stdkit.models:ModelServerSettings"` in the group
  `stdkit.settings`.
- **LLM-11** A capability that needs a different model or server for one job
  SHOULD take only what differs from its own table, and the rest from
  `[model_server]`.
- **LLM-12** The address and the key MUST be user-only (`CFG-21`). The server
  receives the text and decides what an assistant does.
- **LLM-13** Where a setting can send text to another machine, its
  description MUST say so. A front end that shows the setting shows that
  sentence.
- **LLM-14** With no server configured, the feature MUST be not available
  (`UI-3`). It is not an error at startup.

## Behaviour

- **LLM-20** The failure policy MUST be stated per feature, in the docstring
  of its module. There are two:
  - A **background aid** (a suggestion that nobody asked for) turns every
    failure into "no result" and never interrupts the user.
  - An **answer that the user waits for** reports every failure with its
    cause.
- **LLM-21** A request MUST be cancellable. To cancel is to close the
  connection, which also stops the generation on the server.
- **LLM-22** A reply SHOULD be read as a stream, and the connection closed as
  soon as the reply is enough.
- **LLM-23** A request MUST have a time limit and a limit on the size of the
  reply.
- **LLM-24** What a model returns is input from outside. It MUST be validated
  like any other input before it is used, and an action that it asks for goes
  through the same checks and confirmations as an action of the user
  (`UI-2`).

## Prompts

- **LLM-30** The text of a prompt is behaviour. It MUST be in one place per
  feature, as a constant or a file, not built up across functions.
- **LLM-31** A change of a prompt SHOULD be measured against a benchmark with
  recorded results, in `benchmarks/`, not judged by impression. The record
  names the model that was used.
- **LLM-32** A prompt MUST NOT hold a secret or data of a real person.
