# JK underwriter demonstration

Use public commercial examples. Run the prototype on a trusted local instance. Allow about ten minutes for the three cases and feedback. The sources are live and their responses can change.

## Start the demo

With the Python environment from [README.md](README.md) active, build the frontend and start the server. Use a fresh private database path for this session.

```sh
npm --prefix frontend ci
npm --prefix frontend run build
JK_HISTORY_DB="$PWD/jk-demo.sqlite3" uvicorn app.main:app --host 127.0.0.1
```

Open `http://127.0.0.1:8000`. The app processes public evidence for review. Use the authoritative records for coverage and underwriting decisions.

## Walk through the cases

1. **A complete research pass.** Enter `850 Main Street, Bridgeport, CT 06604`. Compare the candidate's address and ID `939-1K` with the municipal card before confirming. Use the research summary to check parcel confirmation, imagery status and the scope of flood screening. Open the source details to review assessment fields and evidence dates. The prior run showed an Esri FEMA-derived AE intersection. Confirm coverage using effective FEMA mapping when available. Save, reopen from local history, and generate a printable report. [Bridgeport municipal card](https://gis.vgsi.com/bridgeportct/Parcel.aspx?Pid=6167)
2. **Conflicting building records.** Enter `835 Wolcott Street, Waterbury, CT` and confirm the candidate with local key `022205630004`. The city previously reported 1972 and statewide CAMA reported 1980. Find the disagreement in the research summary, then open the printable report and point out that both values, their sources, and the disagreement remain visible. [City parcel layer](https://services5.arcgis.com/lQ8fWUjOAVyeAdVo/arcgis/rest/services/Waterbury_Parcels/FeatureServer/0)
3. **An incomplete result.** Enter `1 Constitution Plaza, Hartford, CT 06103`. The previous live check found a Census match and no exact statewide parcel. Review the available evidence and show the pending confirmation in the printable report. The address remains unresolved pending an official parcel cross-reference.

After the session, delete demo entries through local history if they are no longer needed. The database applies 30-day expiry.

## Feedback to capture

- Which fields would you verify first before using the result?
- Can you tell what was confirmed, what a source reported and where records disagree?
- Can you continue reviewing the property when imagery, flood or assessor data is missing?
- Does the printed report make the remaining checks clear to a colleague?
- Which extra evidence would save the most time in the next review?

## Repeatable browser checks

The CI browser test uses a loopback-only fixture server with synthetic records, a temporary SQLite database and the production frontend build. This verifies the app workflow without calling external providers. [Live validation findings](LIVE_VALIDATION.md)

```sh
npm --prefix frontend ci
npm --prefix frontend run build
cd frontend
npx playwright-core install chromium
npm run test:browser
```

Set `JK_TEST_PYTHON` to the absolute path of the project's Python interpreter if it is outside your current command path. Set `JK_TEST_CHROMIUM` to a compatible installed Chromium executable to use it in place of the Playwright-managed browser. The test saves and reopens a record across a server restart, checks conflicts and missing evidence in print, generates a PDF, then deletes the test entry.
