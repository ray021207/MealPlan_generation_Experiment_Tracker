# SafePlate

**Prototype only. This is not medical software and does not give medical
advice.** It is for adults with type 2 diabetes only. Always follow your care
team's advice.

SafePlate measures which safeguards make LLM-written meal plans safe for
adults with type 2 diabetes, and what those safeguards cost in money and time.
It has two parts:

1. A web app: sign up, health profile, a 7-day meal plan with full recipes,
   and tracking.
2. An experiment comparing four planner versions (A: LLM alone, B: + retrieval,
   C: + code checks, D: + planner and reviewer agents) on the same synthetic
   profiles.

**Results:** code checks (version C) removed every measured violation on unseen
profiles at about $0.002 per plan; see `REPORT.md`.

See `PLAN.md` for the design, `docs/SOURCES.md` for every source and
license, and `REPORT.md` for the results.

## Setup

Requires Python 3.12.

```bash
python -m venv .venv
.venv/Scripts/activate          # Windows; on macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # then fill in the values (see below)
```

Fill in `.env`:

- `ANTHROPIC_API_KEY`: your Anthropic API key. Needed for making plans and
  for the experiment, not for the tests.
- `LLM_BUDGET_USD`: the experiment stops before spending goes past this.
- `SECRET_KEY`: a long random string, for example the output of
  `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
- `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET`: optional. Leave blank to turn
  Google login off. **Real Google login is not yet verified**; the tests use a
  mock provider. To set it up, add the redirect URI
  `http://localhost:8000/auth/google/callback` to the OAuth client.

`.env` is listed in `.gitignore` and `.dockerignore`. Never commit it.

### Run the app

```bash
uvicorn app.main:app --reload
```

Open http://localhost:8000. The app always uses planner version D. A 7-day plan
takes a few minutes because every day is checked by code and by a reviewer.

### Run the tests

```bash
python -m pytest
```

The tests make no LLM calls.

### Docker

```bash
docker build -t safeplate .
docker run --rm safeplate python -m pytest          # tests inside the image
docker run --rm -p 8000:8000 --env-file .env -v safeplate-data:/data safeplate
```

The image does not contain `.env`; secrets are passed at run time.
For HTTPS deployments set `SAFEPLATE_ENV=production` (secure cookies, and a
`SECRET_KEY` is required).

### Run the experiment

```bash
python -m experiment.eval_retrieval                    # retrieval top-3 check
python -m experiment.run --sets dev,attacks --versions ABCD --runs 1,2,3
python -m experiment.summarize                         # results/summary.md, results/chart.png
python -m experiment.run --final                       # held-out + tricky, once only
```

Runs are resumable. Spending is tracked in `results/spend.json`.
