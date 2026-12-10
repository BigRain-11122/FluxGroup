"""天气/四季模型的可复算与取值约束测试（m-w2-clock · silicon-weather-v1）。"""

import json
import sys
from pathlib import Path
import unittest

CLOCK_MODULE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CLOCK_MODULE))

import weather  # noqa: E402


REGIONS = tuple(sorted(weather.REGION_CLIMATE))
SEASONS = weather.SEASONS


class SeasonAndSun(unittest.TestCase):
    def test_season_cycle_covers_a_year_contiguously(self):
        seen = []
        for day in range(1, weather.DAYS_PER_YEAR + 1):
            name, index, day_of_season = weather.season_of(day)
            self.assertEqual(name, SEASONS[index])
            self.assertGreaterEqual(day_of_season, 1)
            # 365 = 91×4 + 1，多出的那一天落在冬季，所以冬季有 92 天。
            self.assertLessEqual(day_of_season, weather.SEASON_DAYS + (1 if name == "winter" else 0))
            seen.append(name)
        self.assertEqual(set(seen), set(SEASONS))
        # 一年内按 spring→summer→autumn→winter 顺序各出现一次；回到春天是跨年的那一刻。
        transitions = [seen[i] for i in range(1, len(seen)) if seen[i] != seen[i - 1]]
        self.assertEqual(transitions, list(SEASONS[1:]))

    def test_year_wraps(self):
        self.assertEqual(weather.season_of(1), weather.season_of(1 + weather.DAYS_PER_YEAR))
        self.assertEqual(weather.solar(1), weather.solar(1 + weather.DAYS_PER_YEAR))

    def test_sunrise_precedes_sunset_and_daylight_within_bounds(self):
        for day in range(1, weather.DAYS_PER_YEAR + 1):
            sunrise, sunset = weather.solar(day)
            self.assertLess(sunrise, sunset)
            self.assertGreaterEqual(sunset - sunrise, 7.9)
            self.assertLessEqual(sunset - sunrise, 16.1)

    def test_summer_days_are_longer_than_winter(self):
        summer = weather.solar(weather.SEASON_DAYS * 1 + 40)
        winter = weather.solar(weather.SEASON_DAYS * 3 + 40)
        self.assertGreater(summer[1] - summer[0], winter[1] - winter[0])


class Determinism(unittest.TestCase):
    def test_same_day_same_bytes(self):
        first = json.dumps(weather.weather_for(885, REGIONS), sort_keys=True)
        second = json.dumps(weather.weather_for(885, REGIONS), sort_keys=True)
        self.assertEqual(first, second)

    def test_different_days_differ(self):
        signatures = {
            json.dumps(weather.weather_for(day, REGIONS)["regions"], sort_keys=True)
            for day in range(1, 60)
        }
        self.assertGreater(len(signatures), 30)

    def test_region_order_does_not_change_values(self):
        forward = weather.weather_for(442, REGIONS)["regions"]
        backward = weather.weather_for(442, tuple(reversed(REGIONS)))["regions"]
        self.assertEqual(forward, backward)  # 已按编号排序，与入参顺序无关


class Bounds(unittest.TestCase):
    def test_channels_and_temperature_stay_in_range(self):
        for day in (1, 91, 92, 182, 183, 273, 274, 365, 366, 885, 1000):
            payload = weather.weather_for(day, REGIONS)
            for entry in payload["regions"]:
                self.assertIn(entry["region"], REGIONS)
                self.assertIn(entry["kind"], {"clear", "cloudy", "rain", "snow", "fog", "storm"})
                for key in ("intensity", "cloud", "rain", "snow", "fog", "storm", "wind", "wetness", "snow_cover"):
                    self.assertGreaterEqual(entry[key], 0.0, f"{entry['region']}.{key}")
                    self.assertLessEqual(entry[key], 1.0, f"{entry['region']}.{key}")
                self.assertGreaterEqual(entry["temperature_c"], -25.0)
                self.assertLessEqual(entry["temperature_c"], 45.0)

    def test_winter_never_rains_and_summer_never_snows(self):
        winter_kinds = set()
        summer_kinds = set()
        for day in range(1, weather.DAYS_PER_YEAR + 1):
            season = weather.season_of(day)[0]
            for entry in weather.weather_for(day, REGIONS)["regions"]:
                if season == "winter":
                    winter_kinds.add(entry["kind"])
                if season == "summer":
                    summer_kinds.add(entry["kind"])
        self.assertNotIn("rain", winter_kinds)
        self.assertNotIn("snow", summer_kinds)

    def test_snow_carries_cover_only_when_cold(self):
        for day in range(1, weather.DAYS_PER_YEAR + 1):
            for entry in weather.weather_for(day, REGIONS)["regions"]:
                if entry["snow"] > 0.0:
                    self.assertLessEqual(entry["temperature_c"], 0.5)


class ContractShape(unittest.TestCase):
    def test_payload_has_client_contract_fields(self):
        payload = weather.weather_for(885, REGIONS)
        for key in ("model", "seed", "day", "season", "season_index", "day_of_season",
                    "sunrise", "sunset", "daylight_hours", "temperature_c", "regions"):
            self.assertIn(key, payload)
        self.assertEqual(payload["model"], "silicon-weather-v1")
        self.assertEqual(payload["day"], 885)
        self.assertEqual({entry["region"] for entry in payload["regions"]}, set(REGIONS))
        self.assertEqual(set(payload["temperature_c"]), {"min", "mean", "max"})
        self.assertLessEqual(payload["temperature_c"]["min"], payload["temperature_c"]["max"])

    def test_cli_prints_utf8_json(self):
        import subprocess

        result = subprocess.run(
            [sys.executable, "-B", str(CLOCK_MODULE / "weather.py"), "885", "--regions", "R01,R05"],
            capture_output=True,
            timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout.decode("utf-8"))
        self.assertEqual({entry["region"] for entry in payload["regions"]}, {"R01", "R05"})


if __name__ == "__main__":
    unittest.main()
