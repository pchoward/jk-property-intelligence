# Municipal data coverage

This matrix tracks the sources evaluated for underwriting research. Live evidence and known differences are recorded in [LIVE_VALIDATION.md](LIVE_VALIDATION.md).

| Municipality | Municipal publication | App coverage | Verified evidence and limits |
| --- | --- | --- | --- |
| Hartford | City CAMAGIS ArcGIS table | Integrated | Three live commercial parcel joins. Year, gross and finished area, stories, frame and exterior are city-reported. Area and story scope needs review for large complexes. |
| Waterbury | City ArcGIS parcel layer | Integrated | Four live commercial joins using the local ID, including leading zeros. Publishes year, living area and assessment fields. Missing area and the 835 Wolcott year conflict remain explicit. |
| Bridgeport | Vision Government Solutions public field card | Independently compared | 850 Main Street matched the municipal card and statewide values for year and living area. The card also displayed stories and assessed improvements. City ArcGIS parcel metadata uses opaque joined field names, so it has no verified building mapping in the app. |
| Stamford | Vision Government Solutions public field card | Independently compared | The 300 Atlantic Street building card matched year, area and total assessment. The Vision MBL and statewide key still require a crosswalk. Suite 100 has only a building-level match. |
| Greenwich | Municipal assessment roll and parcel records | Independently compared | 100 West Putnam Avenue matched parcel ID and assessments. Year and area have multiple building-level interpretations. |
| Wethersfield | eQuality portal and municipal field card reproduced in a public filing | Independently compared | 100 Great Meadow Road matched the local ID, year and area. Construction and stories are present in the filed card. Assessment vintage differs across publications. |
| Norwalk | actDataScout field-card portal linked by the city | Assessor comparison blocked | City engineering records corroborated the site ID for 200 Connecticut Avenue. The field-card portal returned HTTP 403. |

## Reusable integration priorities

- Prefer municipality-published ArcGIS services with readable field metadata and a stable, documented ID join. Hartford and Waterbury share the request path and maintain separate mappings.
- Evaluate Vision as a reusable platform across Bridgeport and Stamford if the publisher documents a supported public feed and the municipalities expose verifiable identifiers. Their public field cards serve as comparison records.
- Evaluate eQuality and actDataScout when there is a documented public integration path. Record access restrictions and compare municipal records independently when available.
- Add a municipality only when evidence improves the underwriting workflow. Preserve source differences, access limitations and unknowns even when comparability cannot be established.
