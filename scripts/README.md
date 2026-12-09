# `scripts` folder

This folder contains **helper scripts** for the monorepo: development automation, maintenance utilities, repetitive tasks (setup, lint, migrations, data generation, etc.), and internal tooling.

- **Main purpose**: group support tools that do not belong to a specific app, agent, or pipeline but make the team’s work easier.
- **Recommendation**: document each script (what it does, parameters, requirements, usage examples) and keep them reproducible (and safe) across environments.

## Incident CSV analyzer

`analyze.py` reads a UTF-8 incident CSV, reports aggregate validation and satisfaction metrics without printing row values, and optionally writes aggregate metrics to `results.csv`.

```sh
python scripts/analyze.py /path/to/incidents.csv
```

The analyzer is also shared with the FastAPI endpoint in `services/api/incident_analysis.py`. Do not send real incident data to external services or add raw records to fixtures/logs. Use synthetic fixtures for development and tests.

> _Spanish version: [README.es.md](./README.es.md)._
