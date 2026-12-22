# karastools

Karas is an experimental Yandex Alice Dialogs bot.

## Run with Docker Compose

Copy `docker/.env.example` to the gitignored `docker/.env` and set your Cloudpub token and `OPENAI_*` provider configuration. Then run:

```sh
docker compose -f docker/compose.yml up -d --build
```

The local webhook is `http://127.0.0.1:5924/post`. Cloudpub provides the public HTTPS tunnel; after configuring its custom-domain mapping, the Alice backend is `https://<your-domain>/post`.

See:

- `docs/deployment.md` for token setup, Cloudpub domain configuration, testing, and troubleshooting.
- `docs/llm-integration.md` for provider configuration, voice instructions, and per-user context.
- `docs/alice-webhook.md` for Alice request/response notes and official references.
