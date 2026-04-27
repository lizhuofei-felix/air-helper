from __future__ import annotations

from src.data_pipeline.services.live_contexts import build_live_station_contexts
from src.data_pipeline.services.refresh_data import RefreshBundle
from src.data_pipeline.normalizers.merged_context import merge_station_context
from src.data_pipeline.normalizers.station_model import derive_trend, normalize_air_quality
from src.data_pipeline.normalizers.weather_model import normalize_weather


def test_derive_trend_identifies_worsening():
    assert derive_trend([2, 3, 5]) == "worsening"


def test_normalizers_build_station_context():
    air_quality = normalize_air_quality(
        station_name="Central/Western",
        current_aqhi=5,
        risk_level="Moderate",
        trend="stable",
        pollutant_summary={"pm25": 12.0},
    )
    weather = normalize_weather(
        station_name="Central/Western",
        rainfall_mm=0.0,
        temperature_c=24.0,
        humidity_pct=70.0,
        wind_speed_kmh=13.0,
    )
    context = merge_station_context("Central/Western", air_quality, weather)

    assert context.station_name == "Central/Western"
    assert context.air_quality.current_aqhi == 5
    assert context.weather.temperature_c == 24.0


def test_live_context_builder_merges_feed_shapes():
    bundle = RefreshBundle(
        current_aqhi="""
        <rss><channel>
          <item><title>Central/Western</title><aqhi>5</aqhi><health_risk>Moderate</health_risk></item>
          <item><title>Causeway Bay</title><aqhi>7</aqhi><health_risk>High</health_risk></item>
        </channel></rss>
        """,
        aqhi_history="""
        <aqhi_history>
          <record><station>Central/Western</station><aqhi>3</aqhi></record>
          <record><station>Central/Western</station><aqhi>5</aqhi></record>
          <record><station>Causeway Bay</station><aqhi>7</aqhi></record>
          <record><station>Causeway Bay</station><aqhi>7</aqhi></record>
        </aqhi_history>
        """,
        pollutants_history="""
        <pollutants>
          <record><station>Central/Western</station><pm25>18.2</pm25><no2>44.0</no2></record>
          <record><station>Causeway Bay</station><pm25>24.3</pm25><no2>61.2</no2></record>
        </pollutants>
        """,
        current_weather='{"updateTime":"2026-04-01T10:00:00+08:00","temperature":{"data":[{"place":"Hong Kong Observatory","value":24.8}]},"humidity":{"data":[{"place":"Hong Kong Observatory","value":71}]}}',
        rainfall='{"hourlyRainfall":{"data":[{"place":"Central & Western District","max":0.0},{"place":"Wan Chai","max":0.2}]}}',
        temperature="Automatic Weather Station,Air Temperature(degree Celsius)\nHong Kong Observatory,24.8\nHappy Valley,25.1\n",
        humidity="Automatic Weather Station,Relative Humidity(percent)\nHong Kong Observatory,71\nHappy Valley,74\n",
        wind="Automatic Weather Station,10-Minute Mean Wind Direction,10-Minute Mean Speed(km/hour),10-Minute Maximum Gust(km/hour)\nHong Kong Observatory,E,13.4,21\nHappy Valley,SE,10.1,17\n",
    )

    contexts = build_live_station_contexts(bundle)
    central = next(context for context in contexts if context.station_name == "Central/Western")
    causeway = next(context for context in contexts if context.station_name == "Causeway Bay")

    assert central.air_quality.aqhi_trend == "worsening"
    assert central.air_quality.pollutant_summary["pm25"] == 18.2
    assert central.weather.temperature_c == 24.8
    assert causeway.weather.wind_direction == "SE"


def test_live_context_builder_uses_history_value_when_current_missing():
    bundle = RefreshBundle(
        current_aqhi="""
        <rss><channel>
          <item><title>Central/Western AQHI at 10:00</title><description>Health risk is Moderate.</description></item>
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
          <record><station>Central/Western</station><pm25>18.2</pm25></record>
        </pollutants>
        """,
        current_weather='{"updateTime":"2026-04-01T10:00:00+08:00","temperature":{"data":[{"place":"Hong Kong Observatory","value":24.8}]},"humidity":{"data":[{"place":"Hong Kong Observatory","value":71}]},"rainfall":{"data":[{"place":"Hong Kong Observatory","value":0.4}]}}',
        rainfall='{"hourlyRainfall":[{"automaticWeatherStation":"Central & Western District","value":0}]}',
        temperature="Automatic Weather Station,Air Temperature(degree Celsius)\nHong Kong Observatory,24.8\n",
        humidity="Automatic Weather Station,Relative Humidity(percent)\nHong Kong Observatory,71\n",
        wind="Automatic Weather Station,10-Minute Mean Wind Direction,10-Minute Mean Speed(km/hour),10-Minute Maximum Gust(km/hour)\nHong Kong Observatory,E,13.4,21\n",
    )

    contexts = build_live_station_contexts(bundle)
    central = next(context for context in contexts if context.station_name == "Central/Western")

    assert central.air_quality.current_aqhi == 5
    assert central.air_quality.risk_level == "Moderate"
    assert central.weather.rainfall_mm == 0.0


def test_live_context_builder_uses_default_wind_when_alias_missing():
    bundle = RefreshBundle(
        current_aqhi="""
        <rss><channel>
          <item><title>Causeway Bay</title><aqhi>7</aqhi><health_risk>High</health_risk></item>
        </channel></rss>
        """,
        aqhi_history="""
        <aqhi_history>
          <record><station>Causeway Bay</station><aqhi>6</aqhi></record>
          <record><station>Causeway Bay</station><aqhi>7</aqhi></record>
        </aqhi_history>
        """,
        pollutants_history="""
        <pollutants>
          <record><station>Causeway Bay</station><pm25>24.3</pm25></record>
        </pollutants>
        """,
        current_weather='{"updateTime":"2026-04-01T10:00:00+08:00","temperature":{"data":[{"place":"Hong Kong Observatory","value":24.8}]},"humidity":{"data":[{"place":"Hong Kong Observatory","value":71}]}}',
        rainfall='{"hourlyRainfall":[{"automaticWeatherStation":"Wan Chai","value":1}]}',
        temperature="Automatic Weather Station,Air Temperature(degree Celsius)\nHong Kong Observatory,24.8\n",
        humidity="Automatic Weather Station,Relative Humidity(percent)\nHong Kong Observatory,71\n",
        wind="Automatic Weather Station,10-Minute Mean Wind Direction,10-Minute Mean Speed(km/hour),10-Minute Maximum Gust(km/hour)\nSome Other Station,SE,10.1,17\n",
    )

    contexts = build_live_station_contexts(bundle)
    causeway = next(context for context in contexts if context.station_name == "Causeway Bay")

    assert causeway.weather.wind_speed_kmh == 10.1
    assert causeway.weather.wind_direction == "SE"


def test_live_context_builder_uses_current_weather_rainfall_map_when_hourly_missing():
    bundle = RefreshBundle(
        current_aqhi="""
        <rss><channel>
          <item><title>Causeway Bay</title><aqhi>7</aqhi><health_risk>High</health_risk></item>
        </channel></rss>
        """,
        aqhi_history="""
        <aqhi_history>
          <record><station>Causeway Bay</station><aqhi>6</aqhi></record>
          <record><station>Causeway Bay</station><aqhi>7</aqhi></record>
        </aqhi_history>
        """,
        pollutants_history="""
        <pollutants>
          <record><station>Causeway Bay</station><pm25>24.3</pm25></record>
        </pollutants>
        """,
        current_weather='{"updateTime":"2026-04-01T10:00:00+08:00","temperature":{"data":[{"place":"Hong Kong Observatory","value":24.8}]},"humidity":{"data":[{"place":"Hong Kong Observatory","value":71}]},"rainfall":{"data":[{"place":"Wan Chai","max":1.2}]}}',
        rainfall='{"hourlyRainfall":[]}',
        temperature="Automatic Weather Station,Air Temperature(degree Celsius)\nHong Kong Observatory,24.8\n",
        humidity="Automatic Weather Station,Relative Humidity(percent)\nHong Kong Observatory,71\n",
        wind="Automatic Weather Station,10-Minute Mean Wind Direction,10-Minute Mean Speed(km/hour),10-Minute Maximum Gust(km/hour)\nHappy Valley,SE,10.1,17\n",
    )

    contexts = build_live_station_contexts(bundle)
    causeway = next(context for context in contexts if context.station_name == "Causeway Bay")

    assert causeway.weather.rainfall_mm == 1.2


def test_live_context_builder_uses_hourly_station_rainfall_aliases():
    bundle = RefreshBundle(
        current_aqhi="""
        <rss><channel>
          <item><title>Mong Kok</title><aqhi>6</aqhi><health_risk>Moderate</health_risk></item>
          <item><title>Causeway Bay</title><aqhi>7</aqhi><health_risk>High</health_risk></item>
        </channel></rss>
        """,
        aqhi_history="""
        <aqhi_history>
          <record><station>Mong Kok</station><aqhi>5</aqhi></record>
          <record><station>Mong Kok</station><aqhi>6</aqhi></record>
          <record><station>Causeway Bay</station><aqhi>6</aqhi></record>
          <record><station>Causeway Bay</station><aqhi>7</aqhi></record>
        </aqhi_history>
        """,
        pollutants_history="""
        <pollutants>
          <record><station>Mong Kok</station><pm25>20.1</pm25></record>
          <record><station>Causeway Bay</station><pm25>24.3</pm25></record>
        </pollutants>
        """,
        current_weather='{"updateTime":"2026-04-01T13:02:00+08:00","rainfall":{"data":[]}}',
        rainfall='{"obsTime":"2026-04-01T13:15:00+08:00","hourlyRainfall":[{"automaticWeatherStation":"King\\u2019s Park","value":"0","unit":"mm"},{"automaticWeatherStation":"Happy Valley","value":"0","unit":"mm"}]}',
        temperature="Automatic Weather Station,Air Temperature(degree Celsius)\nHong Kong Observatory,24.8\nHappy Valley,25.1\nKing's Park,26.4\n",
        humidity="Automatic Weather Station,Relative Humidity(percent)\nHong Kong Observatory,71\n",
        wind="Automatic Weather Station,10-Minute Mean Wind Direction,10-Minute Mean Speed(km/hour),10-Minute Maximum Gust(km/hour)\nHappy Valley,SE,10.1,17\nKing's Park,E,11.3,18\n",
    )

    contexts = build_live_station_contexts(bundle)
    mong_kok = next(context for context in contexts if context.station_name == "Mong Kok")
    causeway = next(context for context in contexts if context.station_name == "Causeway Bay")

    assert mong_kok.weather.rainfall_mm == 0.0
    assert causeway.weather.rainfall_mm == 0.0
