# Coverage check

8 requirements: 6 covered, 1 partly covered, 0 not covered, 1 needs a decision.

| ID | Requirement | Status | Tests | Why |
|---|---|---|---|---|
| REQ-01 | On the search results page, the filter panel has a new Cancellation section with a Free cancellation checkbox. | covered | NW35, NW38 | Checked by NW35, NW38. |
| REQ-02 | Tick Free cancellation and click Apply filters to show only properties that offer free cancellation. | covered | NW35, NW38 | Checked by NW35, NW38. |
| REQ-03 | The new filter works together with the existing price, star rating, property type and amenity filters. | partly covered | NW35, NW38 | NW35 and NW38 are the closest rows, but only part of this line is checked. |
| REQ-04 | Clear filters unticks Free cancellation along with the other filters. | covered | NW38 | Checked by NW38. |
| REQ-05 | A green Free cancellation badge appears on qualifying property cards in the search results. | covered | NW36 | Checked by NW36. |
| REQ-06 | The same badge appears on the property details page, under the price. | covered | NW36, NW37 | Checked by NW36, NW37. |
| REQ-07 | Properties without free cancellation show no badge. | covered | NW36 | Checked by NW36. |
| REQ-08 | Performance improvements to search filters and booking summary. | needs a decision | - | Not something a tester can see on screen. Decide whether it needs a separate check (for example timing) or can be signed off without a UAT row. |

## Suggested new rows

- **REQ-03:** Add a row for Free cancellation: The new filter works together with the existing price, star rating, property type and amenity filters. Start from the full URL of the new build, quote the exact on-screen text you expect, and add one negative check (something that should not appear or change).
