# B4-PY-01: PyFlow Orchestrator

Standalone archive extracted from the original Nexvia combined capstone. Contains the project source, common database/security helpers, React source and built assets, individual tests, project documentation, screenshots, demo clip and presentation script.

## Windows setup (VS Code PowerShell)
Open this extracted folder in VS Code (the folder containing launch.py).

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python launch.py pyflow
```

Open http://localhost:8001. Development API key: local-demo-key (local only).
Swagger: http://localhost:8001/docs.

## Test
```powershell
python -m pytest -q
```

## Docker
Copy .env.example to .env and set a strong random API key and URL-safe DB password. Run docker compose up --build. Docker/PostgreSQL/Redis delivery was configured but not verified in the original environment.

## Rebuild frontend
```powershell
cd ui
npm ci
$env:VITE_PROJECT="pyflow"
npx vite build --outDir ../B4-PY-01/frontend --emptyOutDir
```

The production frontend build is already included; Node is not needed to start the backend.

## Details
See B4-PY-01/README.md and B4-PY-01/docs/API.md. The original combined test evidence is retained in docs/ (it includes both projects); tests were not rerun when packaging these two archives. Read docs/SUBMISSION-CHECKLIST.md. Nexvia requires a single final public repository URL containing both projects; these standalone archives are for separate development.
