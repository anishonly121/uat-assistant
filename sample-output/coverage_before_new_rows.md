# Coverage check

8 requirements: 0 covered, 0 partly covered, 7 not covered, 1 needs a decision.

| ID | Requirement | Status | Tests | Why |
|---|---|---|---|---|
| REQ-01 | On the search results page, the filter panel has a new Cancellation section with a Free cancellation checkbox. | not covered | - | No test row mentions "Free cancellation". |
| REQ-02 | Tick Free cancellation and click Apply filters to show only properties that offer free cancellation. | not covered | - | No test row mentions "Free cancellation". |
| REQ-03 | The new filter works together with the existing price, star rating, property type and amenity filters. | not covered | - | No test row mentions "Free cancellation". |
| REQ-04 | Clear filters unticks Free cancellation along with the other filters. | not covered | - | No test row mentions "Free cancellation". |
| REQ-05 | A green Free cancellation badge appears on qualifying property cards in the search results. | not covered | - | No test row mentions "Free cancellation". |
| REQ-06 | The same badge appears on the property details page, under the price. | not covered | - | No test row mentions "Free cancellation". |
| REQ-07 | Properties without free cancellation show no badge. | not covered | - | No test row mentions "Free cancellation". |
| REQ-08 | Performance improvements to search filters and booking summary. | needs a decision | - | Not something a tester can see on screen. Decide whether it needs a separate check (for example timing) or can be signed off without a UAT row. |

## Suggested new rows

- **REQ-01:** Add a row for Free cancellation: On the search results page, the filter panel has a new Cancellation section with a Free cancellation checkbox. Start from the full URL of the new build, quote the exact on-screen text you expect, and add one negative check (something that should not appear or change).
- **REQ-02:** Add a row for Free cancellation: Tick Free cancellation and click Apply filters to show only properties that offer free cancellation. Start from the full URL of the new build, quote the exact on-screen text you expect, and add one negative check (something that should not appear or change).
- **REQ-03:** Add a row for Free cancellation: The new filter works together with the existing price, star rating, property type and amenity filters. Start from the full URL of the new build, quote the exact on-screen text you expect, and add one negative check (something that should not appear or change).
- **REQ-04:** Add a row for Free cancellation: Clear filters unticks Free cancellation along with the other filters. Start from the full URL of the new build, quote the exact on-screen text you expect, and add one negative check (something that should not appear or change).
- **REQ-05:** Add a row for Free cancellation: A green Free cancellation badge appears on qualifying property cards in the search results. Start from the full URL of the new build, quote the exact on-screen text you expect, and add one negative check (something that should not appear or change).
- **REQ-06:** Add a row for Free cancellation: The same badge appears on the property details page, under the price. Start from the full URL of the new build, quote the exact on-screen text you expect, and add one negative check (something that should not appear or change).
- **REQ-07:** Add a row for Free cancellation: Properties without free cancellation show no badge. Start from the full URL of the new build, quote the exact on-screen text you expect, and add one negative check (something that should not appear or change).
