# support-assistant

Meera pastes a customer message and gets a cited, checked draft she can edit and send. The spec is in SPEC.md
and the plan in .genesis/PLAN.md. Built so far: the passcode and paste screens.

## Run it

Needs Python 3.13, Node 22 and pnpm.

```
python -m venv .venv
.venv/bin/pip install -r requirements-dev.txt      # Windows: .venv\Scripts\pip
cd web && pnpm install && pnpm build && cd ..
```

Put a long passcode of your own in `.env` as `APP_PASSCODE=...`; the file is never committed. Then:

```
.venv/bin/uvicorn app.main:app --env-file .env     # Windows: .venv\Scripts\uvicorn
```

Open http://localhost:8000. The first start downloads the embedding model, about 67 MB.
To run the tests, build `web` first, then `.venv/bin/python -m pytest`.

## Put it online

Railway builds the Dockerfile in this folder. Set `APP_PASSCODE` in the service's Variables, never in the code.
Then check the live site: `LIVE_URL=https://... .venv/bin/python scripts/check_live.py`
