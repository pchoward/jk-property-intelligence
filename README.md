# JK Property Intelligence — Phase 1 prototype

Public data only. No AI, credentials, paid APIs or authentication. Do not expose publicly. This is an unvalidated implementation, not an underwriting decision system.

## Run locally
Python 3.12 and Node 22:
```sh
python -m venv .venv
# activate virtual environment
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1
# in a second terminal
cd frontend
npm install
npm run dev
```
Open http://127.0.0.1:5173. Tests: `python -m pytest`.
Docker: `docker build -t jk-property .` then `docker run --rm -p 127.0.0.1:8000:8000 jk-property`.

See DATA_SOURCES.md and ROADMAP.md for acceptance gaps. Do not enter confidential submissions.
