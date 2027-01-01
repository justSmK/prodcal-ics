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


class MainTests(unittest.TestCase):
    def run_main(self, **isdayoff) -> int:
        months = [{1: "holiday"}] + [{} for _ in range(11)]
        with (
            mock.patch.object(cross_check, "load_years", return_value={2027: months}),
            mock.patch.object(cross_check.requests, "get", **isdayoff),
            mock.patch("builtins.print"),
        ):
            return cross_check.main()

    def test_a_different_day_fails_the_job(self):
        answer = mock.Mock(status_code=200, text="0" * 365)

        self.assertEqual(self.run_main(return_value=answer), 1)

    def test_unavailable_isdayoff_does_not_fail_the_job(self):
        self.assertEqual(self.run_main(side_effect=requests.ConnectionError()), 0)
