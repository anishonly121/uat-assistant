# Bug drafts

3 failed tests: 1 ready to raise, 2 need something first.

## [NW13] Filter: max price: Only 2 properties show after setting max price to 200. Tidewater Residences (...

- **Readiness:** ready
- **Build:** v2 | **Severity:** 3 - Medium | **Priority:** 2
- **Expected:** After clicking Apply filters, the results line reads "3 properties found". Exactly 3 property cards are shown (in any order): Lantern Quay Hotel, Kestrel Garden Inn and Tidewater Residences.
- **Actual:** Only 2 properties show after setting max price to 200. Tidewater Residences (S$200) is missing.
- **Steps:**
  1. Open https://anishonly121.github.io/northwind-stays/v2/results.html?as=tester&city=Singapore&checkin=12/03/2027&checkout=15/03/2027&guests=2&rooms=1
  2. Type 200 into the Max price per night (S$) field
  3. Click the Apply filters button

## [NW20] Filter: clear filters: result does not match the test sheet

- **Readiness:** needs info
- **Build:** v2 | **Severity:** 3 - Medium | **Priority:** 3
- **Expected:** After clicking Apply filters, the results line reads "1 property found". After clicking Clear filters, the 4 stars checkbox is unticked. The Pool checkbox is unticked. The results line reads "4 properties found". Exactly 4 property cards are shown (in any order): Northwind Marina Suites, Lantern Quay Hotel, Kestrel Garden Inn and Tidewater Residences.
- **Actual:** _not given yet_
- **Steps:**
  1. Open https://anishonly121.github.io/northwind-stays/v2/results.html?as=tester&city=Singapore&checkin=12/03/2027&checkout=15/03/2027&guests=2&rooms=1
  2. Tick the 4 stars checkbox
  3. Tick the Pool checkbox
  4. Click the Apply filters button
  5. Check the results line
  6. Click the Clear filters button
- **Questions for the tester:**
  - What did you see on screen instead? Quote the exact text if you can.
  - Can you attach a screenshot or screen recording?
  - Does it happen every time you repeat the steps?

## [NW27] Booking: result does not match the test sheet

- **Readiness:** needs info
- **Build:** v2 | **Severity:** 2 - High | **Priority:** 1
- **Expected:** Before confirming, on the booking page, "Nights: 3" is shown on the page. "Rooms: 2" is shown on the page. "Total: S$1,110" is shown on the page. After clicking Confirm booking, the page heading is "Booking confirmed". "Total: S$1,110" is shown on the page.
- **Actual:** _not given yet_
- **Steps:**
  1. Open https://anishonly121.github.io/northwind-stays/v2/results.html?as=tester&city=Singapore&checkin=12/03/2027&checkout=15/03/2027&guests=2&rooms=2
  2. Click the View details button on the Lantern Quay Hotel card
  3. On the details page, click the Book now button
  4. On the booking page, check the booking summary
  5. Type Alex Tester into the Full name field
  6. Type alex.tester@northwind.test into the Email field
  7. Type 91234567 into the Mobile number (+65) field
  8. Click the Confirm booking button
- **Questions for the tester:**
  - What did you see on screen instead? Quote the exact text if you can.
  - Can you attach a screenshot or screen recording?
  - Does it happen every time you repeat the steps?
