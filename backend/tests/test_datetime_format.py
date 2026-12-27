import unittest
from datetime import datetime, timedelta, timezone

from app.services.datetime_format import DATETIME_FORMAT, format_timestamp


class TimestampFormatTests(unittest.TestCase):
    def test_offset_formatted_in_utc(self):
        value = datetime(2026, 12, 27, 12, 30, 45, 123456, timezone(timedelta(hours=8)))
        self.assertEqual(format_timestamp(value, tz=timezone.utc), "2026-12-27 04:30:45")

    def test_naive_timestamp_is_treated_as_utc(self):
        self.assertEqual(format_timestamp(datetime(2026, 1, 1), tz=timezone.utc),
                         "2026-01-01 00:00:00")

    def test_default_uses_local_timezone(self):
        value = datetime(2026, 12, 27, 4, 30, 45, tzinfo=timezone.utc)
        self.assertEqual(format_timestamp(value),
                         value.astimezone().strftime(DATETIME_FORMAT))

    def test_milliseconds_are_dropped(self):
        value = datetime(2026, 12, 27, 13, 13, 0, 999999, tzinfo=timezone.utc)
        self.assertEqual(format_timestamp(value, tz=timezone.utc), "2026-12-27 13:13:00")
