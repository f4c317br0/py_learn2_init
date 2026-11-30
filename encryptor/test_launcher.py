"""Smoke tests for the desktop launcher helpers."""

import unittest
from unittest.mock import patch

from launch_app import wait_until_ready


class LauncherTests(unittest.TestCase):
    @patch("launch_app.urllib.request.urlopen")
    def test_wait_until_ready_accepts_successful_response(self, urlopen):
        response = urlopen.return_value.__enter__.return_value
        response.status = 200
        self.assertTrue(wait_until_ready("http://127.0.0.1:8765", timeout=0.1))

    @patch("launch_app.time.sleep")
    @patch("launch_app.urllib.request.urlopen", side_effect=OSError("not ready"))
    def test_wait_until_ready_times_out(self, _urlopen, _sleep):
        self.assertFalse(wait_until_ready("http://127.0.0.1:8765", timeout=0))


if __name__ == "__main__":
    unittest.main()
