import io
import unittest
from contextlib import redirect_stderr, redirect_stdout

from scripts.compare_quotes import main


def compare(*extra, mass="100", limit="20"):
    output = io.StringIO()
    with redirect_stdout(output), redirect_stderr(output):
        main(["--mass", "100", mass, "--limit", limit, *extra])
    return output.getvalue()


class QuoteTests(unittest.TestCase):
    def test_exact_limits_and_unrounded_decision(self):
        for value in ("80", "120"):
            self.assertIn("符合质量范围", compare(mass=value))
        for value in ("79.9999", "120.0001"):
            self.assertIn("超出质量范围", compare(mass=value))
        self.assertIn("符合质量范围", compare(limit="0"))

    def test_no_implicit_comparison(self):
        out = compare("--price", "15", "10", "--minutes", "8", "4")
        self.assertIn("跳过", out)
        self.assertNotIn("均下降", out)
        self.assertNotIn("-50.00%", out)

    def test_unavailable_minutes(self):
        for missing in [[], ["--minutes", "8", "-"], ["--minutes", "", "6"]]:
            out = compare("--same-conditions", "--price", "40", "30", *missing)
            self.assertIn("-25.00%", out)
            self.assertIn("无法判定", out)
            self.assertNotIn("均下降", out)

    def test_unchanged_price_or_increasing_time(self):
        self.assertIn("持平", compare("--same-conditions", "--price", "40", "40.00"))
        for price, minutes in (("40", "4"), ("30", "10")):
            out = compare("--same-conditions", "--price", "40", price, "--minutes", "8", minutes)
            self.assertIn("未同时下降", out)

    def test_both_decline_with_and_without_mass_compliance(self):
        inputs = ("--same-conditions", "--price", "40", "30", "--minutes", "8", "4")
        self.assertIn("均下降。满足质量约束", compare(*inputs))
        self.assertIn("质量越界", compare(*inputs, mass="121"))

    def test_invalid_and_abbreviated_inputs(self):
        for args in [("--price", "0", "10"), ("--minutes", "nan", "1"),
                     ("--price", "inf", "-"), ("--price", "?", "3"),
                     ("--minutes", "-1", "2"), ("--same",)]:
            with self.subTest(args=args), self.assertRaises(SystemExit) as error:
                compare(*args)
            self.assertEqual(error.exception.code, 2)
        for kwargs in (dict(limit="-1"), dict(limit="101"), dict(mass="0"), dict(mass="-2")):
            with self.assertRaises(SystemExit):
                compare(**kwargs)


if __name__ == "__main__":
    unittest.main()
