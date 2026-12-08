# UAT status

| Build | Run | Passed | Failed |
|---|---|---|---|
| 1.0.0 | 6 | 6 | 0 |
| 1.1.0 | 9 | 6 | 3 |

**Bugs:** 3 ready to raise, 0 need info or a rerun.

- [NW13] Filter: max price: shows "2 properties found" instead of "3 properties found" (3 - Medium, ready)
- [NW20] Filter: clear filters: Pool is checked, expected not checked (3 - Medium, ready)
- [NW27] Booking: shows "Total: S$555" instead of "Total: S$1,110" (2 - High, ready)

**Coverage:** 1 release-note line is not fully tested.

- REQ-03 (partly covered): The new filter works together with the existing price, star rating, property type and amenity filters.
