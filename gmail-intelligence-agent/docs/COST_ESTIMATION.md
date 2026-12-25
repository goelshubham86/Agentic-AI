# Cost estimation

The canonical cost comparison lives in [../COST_ESTIMATION.md](../COST_ESTIMATION.md).

Summary:

- Always-on Cloud SQL is simpler and usually misses the $10–$15 target.
- On-demand start/stop is the intended design.
- Compute Engine plus Docker Compose is a valid alternative, but it keeps a VM running and adds patching work.
- AI API usage is billed separately and can exceed idle GCP cost.
