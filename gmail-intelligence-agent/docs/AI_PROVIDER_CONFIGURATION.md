# AI provider configuration

Workflows call the controller:

- `POST /v1/ai/classify`
- `POST /v1/ai/summarize`
- `POST /v1/ai/subscriptions`
- `POST /v1/ai/storage`

The controller reads:

```text
AI_PROVIDER=openai
# or
AI_PROVIDER=gemini
AI_MODEL=
AI_TEMPERATURE=0.1
AI_MAX_OUTPUT_TOKENS=2048
AI_REQUEST_TIMEOUT=60
AI_RETRY_COUNT=3
AI_FALLBACK_ENABLED=false
```

## Switch providers

1. Store the destination API key in Secret Manager with `./scripts/configure_secrets.sh`.
2. Update the controller Cloud Run environment variable `AI_PROVIDER`.
3. Optionally set `AI_MODEL`.
4. Leave workflow JSON unchanged.

```bash
gcloud run services update gmail-intel-dev-controller \
  --region=us-central1 \
  --update-env-vars=AI_PROVIDER=gemini
```

## Failure behavior

- `AI_PROVIDER=openai` requires `OPENAI_API_KEY`
- `AI_PROVIDER=gemini` requires `GEMINI_API_KEY`
- Missing credentials fail the request
- The gateway does not silently switch providers
- Automatic fallback stays disabled

## Defaults

- OpenAI: `gpt-4o-mini`
- Gemini: `gemini-2.0-flash`

Both providers must return the same normalized JSON. The controller validates that JSON before returning it to n8n.
