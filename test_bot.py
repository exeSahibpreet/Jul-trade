import unittest
import pandas as pd
import numpy as np
from bot import run_backtest

class TestTradingBot(unittest.TestCase):
    def test_backtest_execution(self):
        results = run_backtest(period='5d', interval='1h')
        self.assertIsNotNone(results)
        self.assertIn('metrics', results)
        self.assertIn('trades', results)
        self.assertIsInstance(results['metrics']['total_return'], (int, float))

    def test_metrics_calculation(self):
        # Even with no trades, it should return default metrics
        # We can't easily force no trades without mocking yfinance,
        # but we can check if metrics are within reasonable bounds or types.
        results = run_backtest(period='1d', interval='1h')
        if results and 'metrics' in results:
            self.assertGreaterEqual(results['metrics']['win_rate'], 0)
            self.assertLessEqual(results['metrics']['win_rate'], 100)

if __name__ == '__main__':
    unittest.main()
