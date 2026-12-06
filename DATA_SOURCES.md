# Data sources

Live checks on December 6, 2026 are recorded in [LIVE_VALIDATION.md](LIVE_VALIDATION.md).

## Census geocoder

The Locations one-line address API uses `Public_AR_Current`. A reported match is an address-range estimate. The app restricts results to Connecticut, checks normalized street and municipality when supplied separately, and uses a stable selection key built from the matched address, coordinates and TIGER line. A different Census street can still leave the entered address eligible for a statewide parcel lookup. [Census API documentation](https://geocoding.geo.census.gov/geocoder/Geocoding_Services_API.html)

## Connecticut parcel and CAMA layer

CT OPM layer 0 contains parcel geometry and joined CAMA attributes. The live layer carried 2026 collection years for the sampled properties, with different valuation years by municipality. The app uses `Town_Name` and `Property_City`, and searches both `Location` (parcel situs) and `Location_1` (CAMA situs). It checks the complete normalized street against a bounded shortlist and accepts conventions such as Greenwich’s number-last, zero-padded situs. This avoids reliance on whether a Census point lands inside the parcel. Enter `Street, Municipality, CT ZIP` for a lookup independent of Census. Street ranges, aliases and unit formatting can require the municipality’s recorded situs. [CT OPM layer metadata](https://services3.arcgis.com/3FL1kr7L4LvwA2Kb/ArcGIS/rest/services/Connecticut_CAMA_and_Parcel_Layer/FeatureServer/0?f=pjson) · [State catalog](https://catalog.data.gov/dataset/connecticut-cama-and-parcel-layer)

- **Identity.** `Parcel_ID` may be null. `CAMA_Link` is a statewide join key in the sampled records, and `Link` carries the submitted local key. Neither is used as a URL. Confirmation uses a stable key based on municipal identity, the published parcel/CAMA identifiers and normalized situs. A stale or shared key cannot select a different row by position. Missing IDs and duplicate keys require municipal review.
- **Valuation.** Appraised and assessed fields are separate. `Assessed_Building` was null in all six samples, including records whose municipal cards showed assessed improvements. No assessed-improvement amount is calculated from other statewide fields. Source ZIP strings and acreage can be malformed or rounded and should be checked against municipal records.
- **Building characteristics.** `AYB` and `EYB` are actual and effective year built. `Living_Area` and `Effective_Area` are reported area measures in square feet. They do not establish gross building area, rentable area or a building count. Missing, zero or negative building measures are unavailable. Statewide metadata has no explicit construction type or story count. `Model` and `State_Use_Description` describe appraisal/use classifications. Consult municipal building cards for construction, stories and discrepancies. No ownership or mailing fields are requested.
- **Geometry and confirmation.** The layer returns polygons in WGS 84. Each candidate needs user confirmation against the municipal assessor. A confirmed record reports the statewide attributes and source vintage, while municipal records can supersede or disagree with the state submission.

## CT ECO aerial imagery

Spring 2023 imagery uses the non-tiled `Ortho_2023/ImageServer/exportImage` service. The app checks the actual JPEG response and serves the same fixed export through the app for display with the vintage and location scope. Before parcel confirmation the image is centered on an accepted Census point. After confirmation it is centered on the parcel bounds. The app does not store image bytes. Confirm applicable usage terms before deployment. [CT ECO service directory](https://maps.cteco.uconn.edu/map-services/) · [2023 imagery metadata](https://cteco.uconn.edu/download/metadata/CT_ortho_2023_metadata.htm)

## Flood hazard

The app requests National Flood Hazard Layer flood hazard polygons (layer 28) directly from FEMA. The direct service returned HTTP 503 in this environment. On failure it queries Esri Living Atlas’s October 14, 2026 snapshot derived from FEMA’s `S_Fld_Haz_Ar` feature class and records that source explicitly. This view excludes several categories, including Zone X minimal hazard and Zone D, so an empty response leaves hazard undetermined. [FEMA NFHL information](https://www.fema.gov/flood-maps/national-flood-hazard-layer) · [Direct layer](https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28) · [Esri snapshot metadata](https://www.arcgis.com/home/item.html?id=ccd29fb4bd5e4b44a2d61638829a5d7e)

Before confirmation, the query intersects the approximate Census point. After confirmation, it intersects the full parcel polygon using a form POST and Esri ring winding. Results retain `FLD_ZONE`, `ZONE_SUBTY`, `SFHA_TF`, `DFIRM_ID` and `FLD_AR_ID`. Intersections can include multiple zones or boundary touches. The findings do not determine flood conditions for a particular building footprint. Use the effective map and applicable revisions for that determination. [FEMA Map Service Center](https://msc.fema.gov/portal/home)

## Navigation and basemap

OpenStreetMap supplies standard interactive tiles with attribution. Google Maps, Google Earth, the site-restricted LoopNet search and municipal assessor search are navigation links. [OpenStreetMap tile usage policy](https://operations.osmfoundation.org/policies/tiles/)

## Hartford municipal building cards

The City of Hartford publishes its public CAMAGIS Property Details table through ArcGIS layer 6. The app queries a confirmed Hartford parcel by `GISParcelNumber` and checks the returned street number and name before displaying the cards. The published `CardNumber` keeps card values separate. `YearBuilt`, `GrossBuiltArea`, `TotFinishdArea`, `StoryHeight`, `BldgFrameType` and `PrimExtWall` provide city-reported measures. The live city data can report finished area larger than gross built area and a story value whose building scope is unclear. Verify the definitions and card scope with the city before relying on those figures. Frame type and primary exterior wall are separate fields. The app keeps statewide values, flags differing reported actual years, and compares only year built. [City dataset catalog](https://catalog.data.gov/dataset/camagis-property-details) · [ArcGIS layer metadata](https://utility.arcgis.com/usrsvcs/servers/d6c914471d5948f0be196e6ac95e69a5/rest/services/HartfordOpenDataTables/FeatureServer/6?f=pjson)
