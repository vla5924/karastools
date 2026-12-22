# OpenAI-compatible LLM integration

## Configuration

Set these values in the gitignored `docker/.env`:

```dotenv
OPENAI_ENDPOINT=https://your-provider.example/v1/chat/completions
OPENAI_API_KEY=replace-with-your-provider-key
OPENAI_MODEL=replace-with-your-model
OPENAI_HISTORY_LENGTH=10
```

- `OPENAI_ENDPOINT` is the complete chat-completions URL, including `/v1/chat/completions` or the provider's equivalent path.
- `OPENAI_API_KEY` is sent as an HTTP bearer token. Do not commit it or include it in logs.
- `OPENAI_MODEL` is the provider's model identifier.
- `OPENAI_HISTORY_LENGTH` is optional and defaults to `10` completed user/assistant exchanges per user. It must be an integer greater than zero.

The bot validates required settings at startup. Missing/empty `OPENAI_ENDPOINT`, `OPENAI_API_KEY`, or `OPENAI_MODEL`, and an invalid history limit, stop startup with a diagnostic naming the configuration variable but never its value.

The bot uses `requests` to POST `model`, `messages`, and `reasoning_effort: "none"` to the configured endpoint. Reasoning is explicitly disabled, but OpenAI-compatible providers vary: the provider must accept `reasoning_effort: "none"`. If it rejects that field, the bot returns its apology response and logs the HTTP failure without exposing the key.

## Voice-oriented system prompt

The system prompt tells the model to:

- Answer in the user's language.
- Use plain text without Markdown, emoji, tables, links, or other formatting.
- Give concise, natural answers suitable for listening.
- Avoid describing invisible actions or adding stage directions.
- Politely ask for clarification when the user's speech is unclear.

The implementation does not strip model formatting after generation. The prompt expresses the desired behavior; exact compliance depends on the selected model.

## Conversation context

Histories are keyed by Alice's `session.application.application_id`, with legacy `session.user.user_id` and `session.session_id` fallbacks. Different users do not share context. Requests without a usable identifier receive a clarification prompt and are not added to history.

Each provider request contains the system prompt, up to ten previous successful exchanges, and the new user utterance. Failed exchanges are not saved. Per-user locks prevent concurrent requests from interleaving their history.

History is in memory only. Restarting or replacing the bot container clears it; there is no database or cross-process shared history in this version. At most 100 most recently used users retain state; the oldest user's history and lock are evicted when another user is added. A new Alice session with an empty utterance receives a greeting without an LLM call. Other empty utterances receive a clarification prompt.

## Response and failures

The assistant's text is returned as Alice's `response.text`, limited to 1024 characters, with `end_session: false`. The full answer is retained in later LLM context even when Alice receives a truncated version. Provider timeout, HTTP errors, malformed JSON, missing/non-string/empty assistant content return a valid HTTP 200 Alice apology response and omit the failed turn from history. A provider request may wait up to 30 seconds, and another request from the same user queues behind it.
