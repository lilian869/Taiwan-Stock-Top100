import unittest
from unittest.mock import Mock, patch

import requests

from src.data_sources import _get_json


class InterruptedMarketResponseTests(unittest.TestCase):
    def test_retries_when_response_body_is_interrupted(self):
        response = Mock()
        response.text = '[{"Code":"2330"}]'
        response.json.return_value = [{"Code": "2330"}]
        response.raise_for_status.return_value = None
        response.close.return_value = None

        session = Mock()
        session.get.side_effect = [
            requests.exceptions.ChunkedEncodingError("Response ended prematurely"),
            response,
        ]

        with patch("src.data_sources.time.sleep") as sleep:
            payload = _get_json(
                "https://example.test/market",
                session=session,
                attempts=3,
                retry_delay=0.01,
            )

        self.assertEqual(payload, [{"Code": "2330"}])
        self.assertEqual(session.get.call_count, 2)
        sleep.assert_called_once_with(0.01)
        response.close.assert_called_once()

    def test_raises_after_bounded_transport_retries(self):
        session = Mock()
        session.get.side_effect = requests.exceptions.ChunkedEncodingError("cut")

        with patch("src.data_sources.time.sleep"):
            with self.assertRaises(requests.exceptions.ChunkedEncodingError):
                _get_json(
                    "https://example.test/market",
                    session=session,
                    attempts=3,
                    retry_delay=0,
                )

        self.assertEqual(session.get.call_count, 3)


if __name__ == "__main__":
    unittest.main()
