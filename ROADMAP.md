# Roadmap

## Phase 1 verified baseline

- The production build and CI pass. Live validation covered six commercial properties across six municipalities, including five independent assessor comparisons.
- User confirmation uses stable candidate identities. Statewide lookup uses normalized municipal situs. It distinguishes exact units from building-only candidates and excludes Census points when the street, locality or explicit ZIP differs.
- CT ECO image delivery was verified through the same-origin endpoint. Provider deadlines, limited retries and truncated-image detection are covered by regressions. Flood results use parcel geometry after confirmation. Direct FEMA remains unverified and the labeled Esri snapshot is a reduced fallback.
- Optional local SQLite history stores explicitly saved confirmed public metadata for up to 30 days, with deletion and expiry controls. A live browser check verified save, reopen after restart and deletion.
- The Hartford pilot retrieves separate municipal and statewide evidence by confirmed parcel ID and situs. Three live cards and the browser display were verified. Waterbury adds a second municipal source, with four verified parcel joins and a live year-built discrepancy at 835 Wolcott Street. See [LIVE_VALIDATION.md](LIVE_VALIDATION.md) for limits and discrepancies.

## Prioritized Phase 1 backlog

| Priority | Work | Acceptance evidence |
| --- | --- | --- |
| 1 | Validate official FEMA mapping | Compare effective FEMA results for the Bridgeport and Wethersfield parcels when direct access is available. Preserve fallback provenance and coverage limits. |
| 2 | Extend municipal building coverage | Add further sources when identity, field semantics and access are verified. Check Stamford’s ID crosswalk, Greenwich’s building-level figures and Norwalk’s field card when accessible. |
| 3 | Add a professional printable research report | Include source dates, scoped evidence, unresolved conflicts and incomplete results. Verify browser print output. |
| 4 | Review the underwriter workflow and quality gates | Verify typical and failure workflows in the browser. Add reproducible browser checks, dependency locks, and provider progress and timeout behavior as needed. |

FEMA county downloads also returned HTTP 503. Keep the official check open and advance printable research reporting while the network blocker remains. For broader imagery deployment, confirm hosted service terms.

Continue adding verified address regressions as new municipalities expose situs conventions. Keep 1 Constitution Plaza unresolved until an official parcel cross-reference is available.

Phase 1 excludes runtime AI, authentication, ALIS, paid services and confidential insurance data. Keep deployment local or private.

## Later

Private authenticated deployment, submission ingestion and optional centrally managed AI last-mile assistance.
