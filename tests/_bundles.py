"""Shared RefreshBundle fixture used by repository and route tests."""
from __future__ import annotations

from src.data_pipeline.services.refresh_data import SOURCE_LABELS, RefreshBundle


FIXTURE_BUNDLE = RefreshBundle(
    current_aqhi="""
    <rss><channel>
      <item><title>Central/Western</title><aqhi>5</aqhi><health_risk>Moderate</health_risk></item>
    </channel></rss>
    """,
    aqhi_history="""
    <aqhi_history>
      <record><station>Central/Western</station><aqhi>3</aqhi></record>
      <record><station>Central/Western</station><aqhi>5</aqhi></record>
    </aqhi_history>
    """,
    pollutants_history="""
    <pollutants>
      <record><station>Central/Western</station><pm25>18.2</pm25><no2>44.0</no2></record>
    </pollutants>
    """,
    current_weather=(
        '{"updateTime":"2026-04-01T10:00:00+08:00",'
        '"temperature":{"data":[{"place":"Hong Kong Observatory","value":24.8}]},'
        '"humidity":{"data":[{"place":"Hong Kong Observatory","value":71}]}}'
    ),
    rainfall='{"hourlyRainfall":{"data":[{"place":"Central & Western District","max":0.0}]}}',
    temperature=(
        "Automatic Weather Station,Air Temperature(degree Celsius)\n"
        "Hong Kong Observatory,24.8\n"
    ),
    humidity=(
        "Automatic Weather Station,Relative Humidity(percent)\n"
        "Hong Kong Observatory,71\n"
    ),
    wind=(
        "Automatic Weather Station,10-Minute Mean Wind Direction,"
        "10-Minute Mean Speed(km/hour),10-Minute Maximum Gust(km/hour)\n"
        "Hong Kong Observatory,E,13.4,21\n"
    ),
)


def all_failed_bundle() -> RefreshBundle:
    """A bundle where every upstream feed is marked as failed. No live content."""
    return RefreshBundle(
        failures={key: "ConnectError: stubbed by test conftest" for key in SOURCE_LABELS}
    )
