#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import UTC, date, datetime, timedelta
import sys

import requests
from requests.adapters import HTTPAdapter
from urllib3.util import Retry

from prodcal_ics import load_years


ISDAYOFF_URL = "https://isdayoff.ru/api/getdata"

CODES = {None: "0", "holiday": "1", "dayoff": "1", "shortened": "2"}
CODE_NAMES = {"0": "workday", "1": "day off", "2": "shortened workday"}


def make_session() -> requests.Session:
    session = requests.Session()
    retries = Retry(total=3, backoff_factor=5, status_forcelist=[429, 500, 502, 503, 504])
    session.mount("https://", HTTPAdapter(max_retries=retries))
    return session


def fetch_codes(session: requests.Session, year: int, current_year: int) -> str | None:
    r = session.get(ISDAYOFF_URL, params={"year": year, "cc": "ru", "pre": 1}, timeout=20)
    if r.status_code == 404 and year > current_year:
        print(f"::warning::isdayoff.ru has no calendar for {year} yet, not compared")
        return None

    r.raise_for_status()
    return r.text


def find_mismatches(year: int, months: list[dict], codes: str) -> list[str]:
    first = date(year, 1, 1)
    days = (date(year + 1, 1, 1) - first).days
    if len(codes) != days or not set(codes) <= CODE_NAMES.keys():
        raise RuntimeError(f"Unexpected answer of isdayoff.ru for {year}: {codes[:80]!r}")

    mismatches: list[str] = []
    for offset, theirs in enumerate(codes):
        day = first + timedelta(days=offset)
        ours = CODES[months[day.month - 1].get(day.day)]
        if ours != theirs:
            mismatches.append(f"{day}: xmlcalendar says {CODE_NAMES[ours]}, isdayoff.ru says {CODE_NAMES[theirs]}")

    return mismatches


def main() -> int:
    current_year = datetime.now(UTC).year
    session = make_session()
    errors: list[str] = []

    for year, months in load_years(current_year, current_year + 1, current_year).items():
        try:
            codes = fetch_codes(session, year, current_year)
        except requests.RequestException as e:
            errors.append(f"isdayoff.ru is unavailable, {year} not compared: {type(e).__name__}")
            continue
        if codes is None:
            continue
        found = find_mismatches(year, months, codes)
        print(f"{year}: compared {len(codes)} days, {len(found)} differ")
        errors.extend(found)

    for error in errors:
        print(f"::error::{error}")

    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
