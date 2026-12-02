from django.test import SimpleTestCase

from .blocks import series


class SeriesTest(SimpleTestCase):
    def test_sorted_by_padded_label(self):
        lines = ["year,journeys,month", '2026,"10",11', '2025,"30",12', '2026,"20",2']
        self.assertEqual(series(lines, ["year", "month"], "journeys"), (["2025-12", "2026-02", "2026-11"], [30, 20, 10]))
