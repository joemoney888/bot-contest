"""Frozen US equity calendar for the contest window (GLM v1.1 list). Extending it is calendar maintenance (bug-level)."""
from datetime import date, timedelta
CLOSED = {date(2026, 12, 25), date(2027, 1, 1), date(2027, 1, 18), date(2027, 2, 15), date(2027, 3, 26)}
EARLY = {date(2026, 12, 24)}


def is_trading_day(d):
    return d.weekday() < 5 and d not in CLOSED


def next_weekday(d):
    d += timedelta(days=1)
    while d.weekday() > 4:
        d += timedelta(days=1)
    return d


def next_trading_day(d):
    d = next_weekday(d)
    while d in CLOSED:
        d = next_weekday(d)
    return d
