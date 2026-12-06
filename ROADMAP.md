# Roadmap

## Phase 1 verified baseline

- The production build and CI pass. Live validation covered six commercial properties across six municipalities, including five independent assessor comparisons.
- User confirmation uses stable candidate identities. Statewide parcel lookup uses normalized municipal situs and rejects unrelated Census streets.
- CT ECO image delivery was verified through the same-origin endpoint. Flood results use parcel geometry after confirmation. Direct FEMA remains unverified and the labeled Esri snapshot is a reduced fallback.
- The Hartford pilot retrieves separate municipal and statewide evidence by confirmed parcel ID and situs. Three live cards and the browser display were verified. See [LIVE_VALIDATION.md](LIVE_VALIDATION.md) for limits and discrepancies.

## Prioritized Phase 1 backlog

| Priority | Work | Acceptance evidence |
| --- | --- | --- |
| 1 | Improve address and parcel matching | Cover punctuation, directionals, unit and situs conventions with live cases and regressions. Preserve uncertainty for wrong-city, stale and ambiguous candidates. |
| 2 | Expand municipal building coverage | Verify a second public municipality through a documented provider. Keep field definitions, missing values and source conflicts visible. Check Stamford’s ID crosswalk, Greenwich’s building-level figures and Norwalk’s field card when accessible. |
| 3 | Validate official FEMA mapping | Compare effective FEMA results for the Bridgeport and Wethersfield parcels when direct access is available. Preserve fallback provenance and coverage limits. |
| 4 | Harden imagery and provider reliability | Verify CT ECO usage terms before wider deployment. Cover timeout, unavailable imagery and partial-source behavior with automated and browser tests. |
| 5 | Add local SQLite research persistence | Store only permitted research metadata with explicit retention and deletion controls. Keep imagery and confidential information outside storage. |
| 6 | Add a professional printable research report | Include source dates, scoped evidence, unresolved conflicts and incomplete results. Verify browser print output. |
| 7 | Review the underwriter workflow and quality gates | Verify typical and failure workflows in the browser. Add reproducible browser checks, dependency locks, and provider progress and timeout behavior as needed. |

Phase 1 excludes runtime AI, authentication, ALIS, paid services and confidential insurance data. Keep deployment local or private.

## Later

Private authenticated deployment, submission ingestion and optional centrally managed AI last-mile assistance.
