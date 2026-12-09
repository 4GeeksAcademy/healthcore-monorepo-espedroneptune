# `services` folder

This folder contains **all the backend services** (APIs and background workers) related to the company for the cross-functional AI Engineering project.

The HealthCore API is implemented as a modular monolith in [`healthcore_api/`](./healthcore_api/). Its `main.py` creates the FastAPI app, and domain endpoint modules live under `routers/` (for example, `routers/suppliers.py`). Schemas, database access, and tests are grouped into their own subfolders. The package uses an underscore in its directory name so it can be imported by Python.

Each subfolder inside `services/` should correspond to one service and include its technical and functional documentation.

- **Main purpose**: to centralize all the backend logic, APIs, and queue consumers that support the company's use cases.
- **Recommendation**: document in this file (or in sub-READMEs) the services you add, their objective, the technology used, and how to run them.

> _Spanish version: [README.es.md](./README.es.md)._
