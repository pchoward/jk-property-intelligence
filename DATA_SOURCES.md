# Data sources
Metadata reviewed 2026-12-06, not live end-to-end validation.

- Census: https://geocoding.geo.census.gov/geocoder/Geocoding_Services_API.html — Public_AR_Current, address range estimates, not rooftop geocodes.
- CT statewide parcel layer 0: https://services3.arcgis.com/3FL1kr7L4LvwA2Kb/ArcGIS/rest/services/Connecticut_CAMA_and_Parcel_Layer/FeatureServer/0 — metadata confirms Location_1, Parcel_ID, Town_Name, CAMA_Link, Assessed_Total, Assessed_Land, Assessed_Building, Appraised_Land, Appraised_Building, Valuation_Year, Land_Acres, Zone, State_Use_Description. 2025 collection description, actual record dates may vary. No owner or mailing fields requested. Spatial point query can miss or misidentify parcel; confirm against municipal assessor.
- CT ECO: https://maps.cteco.uconn.edu/map-services/ — Spring 2023 imagery service at https://cteco.uconn.edu/ctraster/rest/services/images/Ortho_2023/ImageServer. Export request not yet verified. Display on demand only; confirm licensing for business use before deployment.
- FEMA: https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28 — candidate endpoint not reachable during metadata check. Treat as experimental. Point-based results are not parcel-wide determinations; empty result does not establish no hazard.
- OpenStreetMap standard tiles: interactive map, attribution displayed; review tile usage policy before production.
- Google Maps/Earth and LoopNet: navigation only. LoopNet is a site-restricted search, not direct listing verification. No scraping. Municipal link from CAMA or search fallback.
