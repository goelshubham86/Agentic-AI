# Testing

Run:

```bash
python3 -m pip install -r controller/requirements.txt pytest
./scripts/validate.sh
```

## Latest local results

Executed on 2026-12-23:

- `terraform fmt -check -recursive`: passed
- `terraform validate`: passed
- `pytest -q tests`: 24 passed
- Workflow JSON parse: 4 files valid
- Docker build: not executed because the local Docker daemon was not running
- `terraform apply` / live GCP / live Gmail: not executed, pending explicit approval

Covered locally without touching Gmail or creating GCP resources:

- Provider selection and missing-key failure
- Classification schema validation
- Prompt-injection wrapping
- Attachment size extraction
- Cloud SQL start/stop policy mapping
- Concurrent lock rejection
- Secret hygiene and dry-run defaults
- Terraform validate, when Terraform is installed

Not executed until you approve a real deployment:

- Live Cloud SQL start/stop
- Live Gmail OAuth and unread retrieval
- Live OpenAI or Gemini calls
- Scheduler invocation

`DRY_RUN=true` remains the default. Tests must not modify or delete real Gmail messages.
