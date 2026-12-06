# JK Property Intelligence — Phase 1 prototype

Public data only. No AI, credentials, paid APIs or authentication. Do not expose publicly. The [live validation report](LIVE_VALIDATION.md) records tested integrations, discrepancies and coverage gaps. Verify results with the underlying sources before underwriting.

## Run locally
Python 3.12 and Node 22:
```sh
python -m venv .venv
# activate virtual environment
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1
# in a second terminal
cd frontend
npm ci
npm run dev
```
Open http://127.0.0.1:5173. Enter a street, municipality, and CT ZIP. Compare the candidate with the municipal assessor before confirming it. Tests: `python -m pytest`.
Docker: `docker build -t jk-property .` then `docker run --rm -p 127.0.0.1:8000:8000 jk-property`.

See DATA_SOURCES.md and ROADMAP.md for acceptance gaps. Do not enter confidential submissions.

## Optional local research history

History is disabled by default. To enable it, set `JK_HISTORY_DB` to a SQLite file in an existing private writable directory before starting Uvicorn. For example:

```sh
JK_HISTORY_DB="$PWD/research.sqlite3" uvicorn app.main:app --host 127.0.0.1
```

Confirm a parcel and choose **Refresh and save research** to recheck the sources and save the current public record. Open or delete saved research from **Local research history**. The database belongs to the app instance. Keep shared or published deployments separate from this local history. Do not enter confidential information.

Saved snapshots retain public parcel and assessor fields, flood evidence, source dates and statuses. They exclude submitted address text, original research links, parcel geometry, image bytes and image delivery URLs. The saved label uses the published parcel situs. Entries expire after 30 days and are purged on access and during hourly maintenance while the app runs. Deletion applies to the local SQLite record and does not remove external backups or copies. With Docker, opt in only if a private writable volume is attached for the database.

## Printable property research

From a live or reopened result, select **View printable report**, then **Print or save PDF**. An incomplete result can also be printed. Review its confirmation status, reported fields, conflicts, flood scope and source dates before sharing the report. Printable reports summarize the available evidence and leave interactive maps and aerial images in the research view.

## Underwriter demonstration

Use the [demo guide](DEMO.md) to walk through a complete public-property case, a source conflict, and an unresolved parcel. The guide also shows how to rerun the browser checks against the isolated fixture server.
