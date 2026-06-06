"""Tests for A-share ticker normalization."""

import unittest

from tradingagents.dataflows.ticker_utils import (
    a_share_benchmark_ticker,
    is_a_share_ticker,
    to_baostock_code,
)


class TestTickerUtils(unittest.TestCase):
    def test_is_a_share(self):
        self.assertTrue(is_a_share_ticker("600118.SS"))
        self.assertTrue(is_a_share_ticker("000001.SZ"))
        self.assertTrue(is_a_share_ticker("sh.600118"))
        self.assertTrue(is_a_share_ticker("600118"))
        self.assertFalse(is_a_share_ticker("NVDA"))
        self.assertFalse(is_a_share_ticker("AAPL"))

    def test_to_baostock_code(self):
        self.assertEqual(to_baostock_code("600118.SS"), "sh.600118")
        self.assertEqual(to_baostock_code("000001.SZ"), "sz.000001")
        self.assertEqual(to_baostock_code("sh.600118"), "sh.600118")
        self.assertEqual(to_baostock_code("600118"), "sh.600118")

    def test_benchmark(self):
        self.assertEqual(a_share_benchmark_ticker(), "sh.000300")


if __name__ == "__main__":
    unittest.main()
