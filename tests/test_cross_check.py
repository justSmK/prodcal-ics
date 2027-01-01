import unittest
from unittest import mock

import requests

import cross_check


class FindMismatchesTests(unittest.TestCase):
    def setUp(self):
        self.months = [{} for _ in range(12)]
        self.months[0] = {1: "holiday", 2: "dayoff", 3: "shortened"}

    def test_holidays_days_off_and_shortened_days_match_their_codes(self):
        self.assertEqual(cross_check.find_mismatches(2027, self.months, "112" + "0" * 362), [])

    def test_names_the_day_and_what_each_source_says(self):
        self.assertEqual(
            cross_check.find_mismatches(2027, self.months, "112" + "0" * 361 + "1"),
            ["2027-12-31: xmlcalendar says workday, isdayoff.ru says day off"],
        )

    def test_rejects_an_answer_that_does_not_cover_the_year(self):
        with self.assertRaises(RuntimeError):
            cross_check.find_mismatches(2027, self.months, "112" + "0" * 361)


class FetchCodesTests(unittest.TestCase):
    def fetch_missing(self, year: int) -> str | None:
        response = requests.Response()
        response.status_code = 404
        session = mock.Mock(**{"get.return_value": response})
        with mock.patch("builtins.print"):
            return cross_check.fetch_codes(session, year, current_year=2027)

    def test_next_year_may_be_missing(self):
        self.assertIsNone(self.fetch_missing(2028))

    def test_missing_current_year_is_an_error(self):
        with self.assertRaises(requests.HTTPError):
            self.fetch_missing(2027)


class MainTests(unittest.TestCase):
    def run_main(self, **fetch_codes) -> int:
        months = [{1: "holiday"}] + [{} for _ in range(11)]
        with (
            mock.patch.object(cross_check, "load_years", return_value={2027: months}),
            mock.patch.object(cross_check, "fetch_codes", **fetch_codes),
            mock.patch("builtins.print"),
        ):
            return cross_check.main()

    def test_equal_calendars_pass(self):
        self.assertEqual(self.run_main(return_value="1" + "0" * 364), 0)

    def test_a_different_day_fails_the_job(self):
        self.assertEqual(self.run_main(return_value="0" * 365), 1)

    def test_unavailable_isdayoff_fails_the_job(self):
        self.assertEqual(self.run_main(side_effect=requests.ConnectionError()), 1)


if __name__ == "__main__":
    unittest.main()
