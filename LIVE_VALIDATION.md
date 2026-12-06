# Live validation

Tested December 6, 2026 (Eastern Time) against the running FastAPI application and live providers. Baseline was `c75803c`, the merge of PR #1. Six public commercial addresses represented six Connecticut municipalities. Five were compared with public assessor records. For the sixth, Norwalk, the city’s engineering record independently confirmed the parcel and site address while the assessor’s linked field-card service returned HTTP 403.

For each case, the app first returned a statewide address candidate, then re-queried and confirmed it by stable selection key. After confirmation, all six returned CAMA fields and a CT ECO JPEG. The direct FEMA service failed and all six parcel-polygon queries completed against the Esri FEMA-derived snapshot. Longitude precedes latitude below.

| Property | Census returned | CT parcel ID / statewide CAMA key | State assessment / valuation year | CT ECO JPEG | Esri flood polygons on confirmed parcel |
| --- | --- | --- | --- | --- | --- |
| 100 Pearl Street, Hartford, CT 06103 | 100 PEARL ST, HARTFORD, CT 06103, −72.674447, 41.766056 | `246346034` / `37070-246346034` | $11,200,000 / 2021 | HTTP 200, 119,777 bytes | Empty |
| 300 Atlantic Street, Stamford, CT 06901 | 300 ATLANTIC ST, STAMFORD, CT 06901, −73.539409, 41.051468 | Missing / `73070-E 024 0320` | $47,059,160 / 2025 | HTTP 200, 123,764 bytes | Empty |
| 850 Main Street, Bridgeport, CT 06604 | 850 MAIN ST, BRIDGEPORT, CT 06604, −73.188444, 41.176061 | `939-1K` / `08070-6167` | $40,142,600 / 2025 | HTTP 200, 122,916 bytes | AE, SFHA T, `09001C_3014` |
| 100 West Putnam Avenue, Greenwich, CT 06830 | 100 PUTNAM PARK (−73.619674, 41.034057) and 100 PUTNAM GREEN (−73.650115, 41.013166), both Greenwich CT 06830. Both excluded. | Missing / `33620-01-1914/S` | $149,058,210 / 2025 | HTTP 200, 141,176 bytes | Empty |
| 100 Great Meadow Road, Wethersfield, CT 06109 | 100 GREAT MEADOW RD, WETHERSFIELD, CT 06109, −72.645616, 41.712569 | `57165` / `84900-286001` | $12,084,090 / 2026 | HTTP 200, 96,956 bytes | AE, SFHA T, `09003C_1139`, and AE floodway, SFHA T, `09003C_5806` |
| 200 Connecticut Avenue, Norwalk, CT 06854 | 200 CONNECTICUT AVE, NORWALK, CT 06854, −73.432639, 41.104022 | `5-64-42-0` / `56060-5-64-42-0` | $10,510,410 / 2025 | HTTP 200, 126,209 bytes | Empty |

Every imagery response was `image/jpeg` with JPEG signature bytes. The app did not persist imagery. A headless Chromium check confirmed that the parcel outline and JPEG render for Greenwich and Bridgeport. Chromium rejected the direct CT ECO TLS certificate in this environment, so the display uses the app’s fixed-source JPEG endpoint. An empty flood result is a successful query with zero polygons returned by the reduced Esri layer. Bridgeport demonstrated why geocoded-point results should be replaced after confirmation. Its approximate point returned zero snapshot polygons, while the parcel intersected AE.

## Independent comparisons

- **Hartford.** The city assessor’s CAMAGIS query matched parcel `246346034` and 100 Pearl Street. It reported 1989, 244,899.5 gross built sq ft, 217,140 finished sq ft, 13 stories, fireproof frame and glass exterior. Statewide actual/effective year and area were null. The local $16,000,000 field is an appraised value. Its basis differs from the $11,200,000 statewide assessment. [Hartford assessor query](https://utility.arcgis.com/usrsvcs/servers/d6c914471d5948f0be196e6ac95e69a5/rest/services/HartfordOpenDataTables/FeatureServer/6/query?where=GISParcelNumber%3D%27246346034%27&outFields=GISParcelNumber%2CStreetNumberFrom%2CStreetName%2CYearBuilt%2CTotApprsdValue%2CGrossBuiltArea%2CTotFinishdArea%2CStoryHeight%2CBldgFrameType%2CPrimExtWall&f=pjson)
- **Stamford.** The Vision card at the exact situs matched the statewide 2025 assessed total ($47,059,160), 1986 actual year and 267,935 living sq ft. The card uses MBL `002/6140`, which differs from the state’s local key `E 024 0320`. The crosswalk between those identifiers remains unverified. The card’s stories field was blank and exterior walls were listed as metal/sandwich panel and stone. The state reported effective year 2005 and effective area 270,565 sq ft. [Stamford assessor card](https://gis.vgsi.com/stamfordct/Parcel.aspx?pid=9363)
- **Bridgeport.** The Vision card matched the situs, local card key 6167, $40,142,600 assessed total, 1988 actual year and 497,430 living sq ft. The local card reported 16 stories, a glass/concrete exterior and $32,975,400 assessed improvements. Statewide assessed building was null. The state reported effective year 2008 and effective area 475,811 sq ft. [Bridgeport assessor card](https://gis.vgsi.com/bridgeportct/Parcel.aspx?Pid=6167)
- **Greenwich.** The town’s 2025 assessment roll matched the statewide local key `01-1914/S`, situs, assessed total and $20,504,890 assessed land. It listed 3.317 acres versus 3 in the statewide record and contained multiple rows with different area entries. The statewide row reported actual year 1970 and both areas as 229,472 sq ft. One municipal row listed 1909 and 296,588 sq ft. The building-level year and area basis remain unresolved. [Greenwich final 2025 revaluation roll, page 437](https://www.greenwichct.gov/DocumentCenter/View/53876/2025-Revaluation-Final-Real-Estate-Assessment-by-Street#page=437)
- **Wethersfield.** The municipal field card reproduced in a public state filing matched `286001`, the situs, 1985 and 175,694 sq ft (GLA on the card, living area statewide). The card reported steel construction and seven stories for the main office building. The town’s 2024 Grand List showed $12,107,610 versus the statewide $12,084,090 with valuation year 2026. Those dates differ. Statewide effective year was 2010 and effective area was null. [Wethersfield field card, pages 96–97](https://portal.ct.gov/-/media/csc/2_ems-medialibrary/wethersfield/greatmeadowrd/verizon/em-ver-159-211026_filing_greatmeadowrd_wethersfield.pdf#page=96) · [Wethersfield 2024 Grand List](https://wethersfieldct.gov/172/Top-10-Taxpayer-Report---2024-Grand-List)
- **Norwalk.** A city plan review independently names 200 Connecticut Avenue as District 05, Block 64, Lot 42, consistent with the first three components of `5-64-42-0`. The assessor’s linked field-card site returned HTTP 403 from this environment. The statewide assessment, actual/effective years 1977/2005 and living/effective areas 118,636/121,486 sq ft remain unverified against the municipal assessor. [Norwalk engineering plan review](https://norwalkct.gov/DocumentCenter/View/38285/DPW--WPCA_Comments_200-CT-Ave_2026-01-14#page=1) · [Norwalk assessor](https://norwalkct.gov/224/Tax-Assessor)

## Reproduction and open issues

1. Build the frontend, run Uvicorn, enter each complete address and compare the candidate with its linked municipal evidence above.
2. Confirm the candidate. In the network response from `POST /api/research`, check the raw source status, provider, warning, assessment and flood zone fields. Confirm the CT ECO source URL and the app’s same-origin display endpoint both return a JPEG.
3. Run `python -m pytest` for deterministic regressions. Tests cover mismatching Census matches, municipality and exact-situs filtering, stable IDs after reordering, stale and duplicate IDs, truncation, field null handling, provider failure, the flood fallback and actual JPEG response validation.

Direct FEMA retrieval still needs a successful check from a network that reaches the official service. Reconcile the Stamford ID crosswalk, Greenwich building records, Norwalk assessor data and Wethersfield’s more recent assessment when the municipal evidence is available. Evaluate municipal building sources individually before integrating construction type, stories or gross building area. Keep snapshot findings separate from effective FEMA mapping and keep imagery use within applicable terms.

## Hartford pilot and FEMA recheck

On December 6, 2026, the municipal integration returned card 1 for each of three Hartford high-rise office addresses via the running application. Each card’s municipal GIS parcel number and situs matched its confirmed statewide candidate. Statewide actual year built was null for these three cases.

| Hartford property | GIS parcel number | Actual year | Gross built sq ft | Finished sq ft | Stories field | Frame / primary exterior |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 100 Pearl Street | `246346034` | 1989 | 244,899.5 | 217,140 | 13 | Fireproof / Glass |
| 20 Church Street | `245343110` | 1981 | 248,647 | 758,707.375 | 23 | Fireproof / Glass |
| 185 Asylum Street | `245340100` | 1980 | 448,851 | 1,001,279 | 1 | Fireproof / Concrete |

The table records the source’s values verbatim in meaning. The areas and story field may describe different scopes and should be confirmed with the city before any building-level use. In particular, the value of 1 at 185 Asylum does not establish that the entire property has one story. [Hartford assessor dataset](https://catalog.data.gov/dataset/camagis-property-details)

Direct FEMA metadata and full-polygon queries for Bridgeport and Wethersfield again returned HTTP 503. The documented FEMA GIS alias and Map Service Center also returned HTTP 503. The Esri snapshot reproduced AE at Bridgeport and AE plus floodway at Wethersfield with the same feature IDs listed above. Effective FEMA mapping remains independently unverified. Norwalk’s official assessor portal again returned HTTP 403. Stamford’s municipal ID crosswalk and Greenwich’s building-level year and area remain open. [FEMA NFHL](https://www.fema.gov/flood-maps/national-flood-hazard-layer) · [Esri snapshot](https://www.arcgis.com/home/item.html?id=ccd29fb4bd5e4b44a2d61638829a5d7e)

## Address and situs matching recheck

On December 6, 2026, a live Chromium run exercised the address form and parcel confirmation through the running application.

| Input | Observed result |
| --- | --- |
| 300 Atlantic Street, Suite 100, Stamford, CT 06901 | Census returned the base address. The statewide candidate was `73070-E 024 0320` at the building address. Confirmation retained building-only scope and displayed the statewide $47,059,160 assessed total. The suite itself was not verified. |
| 1 Constitution Plaza, Hartford, CT 06103 | Census returned the entered situs. The statewide parcel query had no exact match. A separate Hartford statewide query by street name returned records numbered 3, 5, 100 and 200. No nearby situs was substituted. |
| 300 Atlantic Street, Stamford, CT 06103 | Census returned a candidate that failed the requested ZIP check. Its status was unverified and its coordinates were excluded. |

The automated matching cases also cover explicit unit precedence, conflicting unit data and a stale building-only selection after an exact unit appears. [Stamford’s published base-address card](https://gis.vgsi.com/stamfordct/Parcel.aspx?pid=9363) · [Statewide parcel metadata](https://services3.arcgis.com/3FL1kr7L4LvwA2Kb/ArcGIS/rest/services/Connecticut_CAMA_and_Parcel_Layer/FeatureServer/0?f=pjson)

## Waterbury municipal parcel pilot

On December 6, 2026, the City of Waterbury layer returned one record at each tested situs. The published `UNIQUE_ID` matched the statewide local `Link` in each case, including the leading zero. The state `Parcel_ID` was null for all four. Assessed amounts below are from the municipal response and its valuation date was not independently verified.

| Waterbury address | Municipal ID | Year built, city / state | Living sq ft, city / state | City assessed total / building |
| --- | --- | --- | --- | --- |
| 835 Wolcott Street | `022205630004` | 1972 / 1980 | 1,062 / 1,062 | $2,636,690 / $2,177,280 |
| 650 Wolcott Street | `025905700121` | 2003 / 2003 | 6,336 / 6,336 | $4,260,830 / $3,597,860 |
| 84 Progress Lane | `047304900037` | 1987 / 1987 | Unavailable / 149,109 | $3,670,660 / $3,116,190 |
| 495 Union Street | `034700930011` | 1997 / 1997 | Unavailable / 142,224 | $24,104,010 / $7,646,170 |

Live Chromium confirmed the parcel and rendered the city evidence at all four addresses. A separate Chromium check confirmed that Hartford’s existing card still renders. For 835 Wolcott Street, the app displays both reported years and flags the disagreement. The city returned zero for the living-area field at 84 Progress Lane and 495 Union Street. Both remain unavailable in municipal evidence. City design type was blank in all four cases. City data here is parcel-level evidence. [Waterbury layer metadata](https://services5.arcgis.com/lQ8fWUjOAVyeAdVo/arcgis/rest/services/Waterbury_Parcels/FeatureServer/0?f=pjson)

## Provider reliability and official FEMA download recheck

On December 6, 2026, the official Map Service Center download requests for `NFHL_09001C` and `NFHL_09003C` returned HTTP 503 in this environment. No official geodatabases were retrieved for the Bridgeport and Wethersfield comparisons. Official effective mapping remains unverified. [FEMA’s direct-download instructions](https://msc.fema.gov/msccontent/FEMA_Hazard_Products_Direct_Download.pdf)

Live Chromium again rendered aerial imagery and the confirmed parcel at 100 West Putnam Avenue in Greenwich and 850 Main Street in Bridgeport. The Greenwich image was 141,176 bytes and contained 102 trailing bytes after its JPEG end marker. Validation accepts that observed format and rejects bodies missing the marker. Separate browser runs injected a 502 at the image display endpoint and checked that the image error, parcel outline, and assessment remained visible for both properties. The 502 was injected by the test. [CT ECO imagery metadata](https://cteco.uconn.edu/download/metadata/CT_ortho_2023_metadata.htm)

## Local history recheck

On December 6, 2026, a headless Chromium check researched and confirmed 850 Main Street, Bridgeport against live providers. With history enabled on a temporary local SQLite database, the confirmed result appeared in history only after explicit save. After an application restart, the saved entry still displayed its assessment and source evidence, with imagery excluded. Deleting the entry removed it from the list after reload. Automated tests separately exercised expiry, failed storage, and unsaved or stale parcel confirmations.

## Underwriter print workflow

On December 6, 2026, a headless Chromium run generated US Letter PDFs from the running app. At a 390 px viewport, the Waterbury preview fit without horizontal overflow. The confirmed 835 Wolcott Street PDF contained both reported construction years, evidence timestamps, and the labeled Esri fallback. The 1 Constitution Plaza PDF retained the pending parcel status and unavailable building evidence. The saved 850 Main Street case was reopened after an application restart and printed with its $40,142,600 assessed total before deletion. Print controls were hidden in print media. The PDFs are evidence summaries and omit the live map and image.

## Research summary review

On December 6, 2026, the research screen was checked in Chromium at a 390 px viewport. The confirmed 835 Wolcott Street result displayed both reported construction years in the summary. Its parcel-level Esri fallback returned no matching polygon, leaving flood hazard undetermined. The 1 Constitution Plaza result kept parcel confirmation pending even when the Esri snapshot returned Zone X for the approximate Census point. That point result did not establish a parcel finding. The CI fixture also verifies that failed image delivery and unavailable flood findings remain visible beside a confirmed parcel and source conflict.
