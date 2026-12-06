# Roadmap

## Phase 1 verified baseline

- The production build and CI pass. Live validation covered six commercial properties across six municipalities, including five independent assessor comparisons.
- User confirmation uses stable candidate identities. Statewide lookup uses normalized municipal situs. It distinguishes exact units from building-only candidates and excludes Census points when the street, locality or explicit ZIP differs.
- CT ECO image delivery was verified through the same-origin endpoint. Provider deadlines, limited retries and truncated-image detection are covered by regressions. Flood results use parcel geometry after confirmation. Direct FEMA remains unverified and the labeled Esri snapshot is a reduced fallback.
- Optional local SQLite history stores explicitly saved confirmed public metadata for up to 30 days, with deletion and expiry controls. A live browser check verified save, reopen after restart and deletion.
- The research summary puts parcel confirmation, comparison conflicts, imagery status and scoped flood findings next to the search. The printable view carries identity, conflicts, missing information, flood scope and dated sources into a PDF.
- The Hartford pilot retrieves separate municipal and statewide evidence by confirmed parcel ID and situs. Three live cards and the browser display were verified. Waterbury adds a second municipal source, with four verified parcel joins and a live year-built discrepancy at 835 Wolcott Street. See [LIVE_VALIDATION.md](LIVE_VALIDATION.md) for limits and discrepancies.

- Locked frontend dependencies and a CI Chromium workflow cover confirmation, partial evidence, saved history, and PDF generation.

## Demonstration milestone

Demonstrate a confirmed commercial property with a source conflict, an incomplete case, and reopening a saved result. Show the print layout and ask underwriters whether the evidence and unresolved checks are clear enough for a first-pass review. Keep the demo on previously verified public examples. Use the [municipal coverage matrix](MUNICIPAL_COVERAGE.md) to prioritize supported platforms.

## Prioritized Phase 1 backlog

| Priority | Work | Acceptance evidence |
| --- | --- | --- |
| 1 | Collect underwriter feedback and refine verification priorities | Run the private demonstration, capture feedback and address high-impact friction. Use the [demo guide](DEMO.md) and CI’s Chromium workflow as the repeatable baseline. Track which fields underwriters actually need to verify. |
| 2 | Extend reusable municipal coverage | Prioritize documented assessor platforms that improve the workflow. Keep IDs and field mappings verified and source conflicts visible. |
| Blocked | Validate official FEMA mapping | Compare effective FEMA results for Bridgeport and Wethersfield when an alternative network can reach the official services. |

FEMA county downloads also returned HTTP 503. Keep the official check open and advance the underwriter workflow while the network blocker remains. For broader imagery deployment, confirm hosted service terms.

Continue adding verified address regressions as new municipalities expose situs conventions. Keep 1 Constitution Plaza unresolved until an official parcel cross-reference is available.

Phase 1 excludes runtime AI, authentication, ALIS, paid services and confidential insurance data. Keep deployment local or private.

## Later

Private authenticated deployment, submission ingestion and optional centrally managed AI last-mile assistance.
