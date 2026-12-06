# Architecture

React, TypeScript and Leaflet call a same-origin FastAPI service. Independent async provider functions use HTTPX. Census and the statewide parcel service run concurrently for structured addresses. Flood, imagery and eligible municipal lookups have their own request budgets. The user confirms parcel candidates using stable selection keys.

Pydantic evidence carries source, retrieval time, status and warnings. Reported values retain their provider attribution. Each statewide assessor attribute carries its own evidence. Municipal records preserve their source-specific fields and any observed discrepancies.

Optional local SQLite history is enabled with `JK_HISTORY_DB`. An explicit save refreshes the confirmed parcel and writes a server-generated metadata snapshot. Synchronous SQLite work runs off the async research event loop. Saved records expire after 30 days and can be deleted from the local instance. Imagery, image delivery URLs, submitted address text and parcel geometry are excluded. See [README.md](README.md#optional-local-research-history) for setup.

Phase 1 uses public sources and keeps the app local or private.
