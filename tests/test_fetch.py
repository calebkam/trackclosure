import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from fetch import parse, merge


def num(n):
    out = bytearray()
    while n > 127:
        out.append(n & 127 | 128)
        n >>= 7
    return bytes(out + bytes([n]))


def f(number, value):
    if isinstance(value, int):
        return num(number << 3) + num(value)
    return num(number << 3 | 2) + num(len(value)) + value


def string(s):
    return f(1, f(1, s.encode()))


def feed(title, body):
    # 9 Jan 2027 01:00 to 10 Jan 2027 22:59, Brisbane
    period = f(1, 1799420400) + f(2, 1799585940)
    alert = f(1, period) + f(10, string(title)) + f(11, string(body))
    return f(1, f(1, b"2.0")) + f(2, f(1, b"1") + f(5, alert))


class FetchTests(unittest.TestCase):
    def test_closure(self):
        [e] = parse(feed("Weekend track closure - T4 Shorncliffe",
                         "Railbuses will replace trains between Shorncliffe and Northgate stations."))
        self.assertEqual(e["dates"], ["2027-01-09", "2027-01-10"])
        self.assertEqual(e["lines"], ["sho"])
        self.assertEqual(e["sections"], ["Shorncliffe and Northgate"])

    def test_unrelated_alert_ignored(self):
        self.assertEqual(parse(feed("Temporary stop closure", "Bus stop moved.")), [])

    def test_run_together_text(self):
        [e] = parse(feed("Late night track closures", "Affected lines: All linesNext normal service: Thursday"))
        self.assertEqual(len(e["lines"]), 12)
        [e] = parse(feed("Weekend track closure", "Affected lines: T4 ShorncliffeDates: also T6 Beenleigh"))
        self.assertEqual(e["lines"], ["sho"])

    def test_station_closure_ignored(self):
        self.assertEqual(parse(feed("Moorooka station - extended closure", "Ongoing track closures.")), [])

    def test_empty_feed_rejected(self):
        with self.assertRaises(ValueError):
            parse(f(1, f(1, b"2.0")))

    def test_history_kept(self):
        old = [{"title": "a", "dates": ["2026-01-01"]}, {"title": "b", "dates": ["2030-01-01"]}]
        self.assertEqual([e["title"] for e in merge(old, [], "2027-01-01")], ["a"])


if __name__ == "__main__":
    unittest.main()
