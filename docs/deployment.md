# Karas deployment

## Components

- `karas`: the existing Flask webhook, listening on container port `5924`.
- `cloudpub`: the outbound tunnel that makes the bot reachable through Cloudpub's HTTPS endpoint.
- `cloudpub_config`: a persistent volume mounted at `/home/cloudpub` for the agent configuration and cache.

The bot is published on `127.0.0.1:5924` for local diagnostics. It has no public host port. Cloudpub reaches it through the private Compose network at `karas:5924`.

Cloudpub terminates public HTTPS, so this deployment needs no inbound router forwarding, host ports `80`/`443`, local reverse proxy, or local certificate management. Cloudpub is a third-party external service; its availability and the configured domain mapping are part of the public path.

The initial service uses Flask's built-in development server. It is suitable for the first low-traffic connectivity check, not a hardened production deployment.

Official references:

- Docker setup: https://cloudpub.ru/docs/docker
- Custom domains: https://cloudpub.ru/docs/domains

## Configure the token

Prerequisites: Docker Engine with the Compose plugin on an ARM64 Linux host. The Cloudpub image is pinned to its documented `latest-arm64` tag.

1. Obtain a token from the Cloudpub dashboard.
2. Create the gitignored environment file from the example:

```sh
cp docker/.env.example docker/.env
chmod 600 docker/.env
```

3. Replace the placeholder in `docker/.env` with the real token:

```dotenv
CLOUDPUB_TOKEN=your-real-token
```

Do not commit `docker/.env`, paste the token into tracked files, or include it in shared logs. Compose loads `CLOUDPUB_TOKEN` from the Compose project directory's `docker/.env` during variable interpolation, then passes its value to the agent as the documented `TOKEN` environment variable. The `env_file` entry also loads that file into the container's environment.

## Start and inspect

Run commands from the repository root:

```sh
docker compose -f docker/compose.yml build karas
docker compose -f docker/compose.yml up -d
docker compose -f docker/compose.yml ps
docker compose -f docker/compose.yml logs --tail=100 cloudpub
docker compose -f docker/compose.yml logs --tail=100 karas
```

The Cloudpub dashboard and agent logs provide the tunnel/publication address. Keep `cloudpub_config` when recreating containers; deleting it can create a new agent and change the generated tunnel URL.

## Use a custom domain

The Docker command publishes `karas:5924`; it does not select the public hostname. Configure the custom domain separately:

1. In the Cloudpub dashboard, open **Домены** and add your custom domain.
2. Associate it with the Karas HTTP publication.
3. Open Cloudpub's **Инструкция по настройке DNS** tab and create its exact records at your DNS provider. For a third-level hostname, Cloudpub documents a `CNAME` record; it also supplies a domain-verification `TXT` record.
4. Do not use the earlier direct-to-home-server `A` record for this deployment. Cloudpub must receive public traffic for the custom hostname.
5. Wait for Cloudpub to verify the domain and automatically issue its certificate. Cloudpub describes DNS propagation as commonly 15–30 minutes, potentially up to 24 hours, and certificate issuance as up to 15 minutes after verification.

Set the Alice skill's backend URL to:

```text
https://<your-domain>/post
```

If the custom domain is not configured yet, use the generated Cloudpub HTTPS publication URL with `/post` appended for initial testing.

## Local webhook test

This new-session request exercises the bot without Cloudpub or an LLM request:

```sh
curl --fail-with-body --silent --show-error \
  -H 'Content-Type: application/json' \
  --data '{
    "meta": {"locale": "ru-RU", "timezone": "Europe/Moscow", "client_id": "local-test", "interfaces": {}},
    "request": {
      "type": "SimpleUtterance",
      "command": "привет",
      "original_utterance": "привет",
      "nlu": {"tokens": ["привет"], "entities": [], "intents": {}}
    },
    "session": {
      "message_id": 1,
      "session_id": "local-session",
      "skill_id": "local-skill",
      "application": {"application_id": "local-user"},
      "new": true
    },
    "state": {},
    "version": "1.0"
  }' \
  http://127.0.0.1:5924/post
```

Expected response properties:

- HTTP status `200`.
- `response.text` is the Karas greeting.
- `response.end_session` is `false`.
- Top-level `version` is `1.0`.
- Top-level `session` matches the submitted session.

After Cloudpub is configured, send the same POST request to the public HTTPS URL with `/post` appended. A public GET request returns `405 Method Not Allowed` because the application accepts only POST; this can still confirm tunnel connectivity.

To exercise an actual assistant response, set `request.original_utterance` and `request.command` to a non-empty question and set `session.new` to `false`. This sends the message and recent context to your configured provider. See `docs/llm-integration.md` for `OPENAI_*` settings, history behavior, and error handling.

The application currently writes timestamped request JSON files below Flask's instance directory. These files live inside the container and are removed when that container is replaced; they are not retained in a volume.

## Updates and stopping

After application changes:

```sh
docker compose -f docker/compose.yml up -d --build karas
```

To stop both services while retaining the Cloudpub agent configuration:

```sh
docker compose -f docker/compose.yml stop
```

Do not use `docker compose down -v` for routine maintenance: it deletes the Cloudpub configuration volume.

## Troubleshooting

- `docker compose ps`: confirm both containers are running and only the bot has a loopback host port.
- Missing-token configuration error: create `docker/.env` with `CLOUDPUB_TOKEN` and restart Compose.
- Authentication errors in Cloudpub logs: verify the token in the dashboard and rotate any exposed token.
- `502 Bad Gateway`: inspect the Karas logs and confirm it listens on port `5924`.
- `404` from Alice testing: confirm the backend includes `/post` and that the domain maps to the correct Cloudpub publication.
- Public hostname does not reach the tunnel: compare the provider's `CNAME` and `TXT` records with the current values in Cloudpub's DNS instructions; do not substitute the host's static IP.
