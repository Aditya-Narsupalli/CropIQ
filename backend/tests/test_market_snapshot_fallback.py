import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services import market_scraper
from app.services.market_insights import get_market_insights


class MarketSnapshotFallbackTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        market_scraper._FALLBACK_CACHE = None
        market_scraper._FALLBACK_CACHE_TIME = 0.0
        market_scraper._LIVE_COOLDOWN_UNTIL = 0.0
        market_scraper._DASHBOARD_CACHE.clear()
        market_scraper._DASHBOARD_CACHE_TIME.clear()

    async def test_falls_back_to_snapshot_log_on_agmarknet_400(self):
        request = httpx.Request("POST", market_scraper.AGMARKNET_API_URL)
        response = httpx.Response(
            400,
            json={"status": False, "message": "Captcha key and captcha value are required."},
            request=request,
        )
        http_400 = httpx.HTTPStatusError("400 Bad Request", request=request, response=response)

        fake_log = {
            "2026-10-27": {"Wheat": 2500.0, "Onion": 3200.0},
            "2026-10-28": {"Wheat": 2550.0, "Onion": 3040.0},
        }

        with patch.object(
            market_scraper.AgmarknetAPI, "_fetch_dashboard", new=AsyncMock(side_effect=http_400)
        ) as mock_live, patch.object(
            market_scraper, "_load_snapshot_log", new=AsyncMock(return_value=fake_log)
        ):
            records = await market_scraper.get_all_prices()
            # Subsequent call within cooldown uses cached fallback without retrying live API
            records_cached = await market_scraper.get_all_prices()
            insights = await get_market_insights()

        self.assertEqual(mock_live.await_count, 1)
        self.assertEqual(len(records), 2)
        self.assertEqual(records, records_cached)

        by_crop = {r["crop"]: r for r in records}
        self.assertEqual(by_crop["Wheat"]["price_per_quintal"], 2550.0)
        self.assertEqual(by_crop["Wheat"]["price_1d_ago"], 2500.0)
        self.assertEqual(by_crop["Wheat"]["price_change_pct"], 2.0)
        self.assertEqual(by_crop["Wheat"]["trend"], "up")
        self.assertEqual(by_crop["Wheat"]["msp_price"], 2585.0)
        self.assertEqual(by_crop["Wheat"]["date"], "2026-10-28")
        self.assertEqual(by_crop["Wheat"]["source"], "Agmarknet (Last Saved Snapshot)")

        self.assertEqual(by_crop["Onion"]["price_change_pct"], -5.0)
        self.assertEqual(by_crop["Onion"]["trend"], "down")
        self.assertIsNone(by_crop["Onion"]["msp_price"])

        self.assertEqual(insights["date"], "2026-10-28")
        self.assertEqual(insights["gainers"][0]["crop"], "Wheat")
        self.assertEqual(insights["losers"][0]["crop"], "Onion")
        self.assertEqual(insights["below_msp"][0]["crop"], "Wheat")


if __name__ == "__main__":
    unittest.main()
