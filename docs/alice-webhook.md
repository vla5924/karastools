# Alice webhook protocol notes

Official references:

- Request format: https://yandex.ru/dev/dialogs/alice/doc/ru/request
- Response format: https://yandex.ru/dev/dialogs/alice/doc/ru/response
- Simple utterance request: https://yandex.ru/dev/dialogs/alice/doc/ru/request-simpleutterance.md
- Session state: https://yandex.ru/dev/dialogs/alice/doc/ru/session-persistence.md

## Request

Alice sends an HTTP `POST` request with a JSON body to the skill's configured backend. After the Cloudpub custom-domain mapping is configured, Karas uses `https://<your-domain>/post`.

Top-level request fields documented for the protocol:

- `meta`: locale, timezone, client and interface information.
- `request`: the user input and its NLU data. Its required `type` includes `SimpleUtterance`, `ButtonPressed`, and `Show.Pull`.
- `session`: session identifiers and application/user information. Prefer `session.application.application_id` over legacy `session.user_id`.
- `state`: persisted session, user, and application state.
- `version`: protocol version, currently `1.0`.

For ordinary speech input, `request.original_utterance` contains the original user utterance. The current dialog implementation uses it as the LLM user message and does not yet consume `request.nlu.intents`.

## Response

A minimal continuing-session response has this shape:

```json
{
  "response": {
    "text": "Response shown to the user",
    "end_session": false
  },
  "version": "1.0"
}
```

- `response` and `version` are required top-level fields.
- `response.text` is required, with a documented maximum of `1024` characters. It may be empty when `tts` is supplied.
- `response.tts` optionally supplies speech markup and has a `1024`-character limit, excluding documented speaker sound tags.
- `response.end_session` is a required Boolean. `false` keeps the session open; `true` closes it.
- Optional top-level state fields include `session_state`, `user_state_update`, and `application_state`.

Karas additionally echoes the request's top-level `session` and `version`. It returns JSON through Flask with HTTP `200`. The response's `response.text` contains the configured OpenAI-compatible assistant's answer, limited to 1024 characters. A new session with an empty utterance receives a greeting; other empty utterances receive a clarification prompt. Provider failures return a Russian apology as a valid Alice response. See `docs/llm-integration.md`.

## Security and validation boundary

The current endpoint trusts the request body and does not authenticate that it came from Yandex. This task preserves that behavior for the initial connectivity test. Before broader public use, consider request-size limits, schema validation, appropriate application-server deployment, and an authentication strategy supported by the current Alice platform.

Do not infer signature validation from HTTPS alone: HTTPS authenticates the server to the client and encrypts transport; it does not by itself prove the webhook caller is Yandex.
