from __future__ import annotations

from src.data_pipeline.parsers.csv_parser import parse_csv_text
from src.data_pipeline.parsers.hk_data import (
    extract_citywide_rainfall,
    extract_citywide_humidity,
    extract_citywide_temperature,
    extract_rainfall_map_from_current_weather,
    parse_aqhi_history_feed,
    parse_current_aqhi_feed,
    parse_current_weather_feed,
    parse_humidity_feed,
    parse_pollutants_feed,
    parse_rainfall_feed,
    parse_temperature_feed,
    parse_wind_feed,
)
from src.data_pipeline.parsers.json_parser import parse_json_text
from src.data_pipeline.parsers.xml_parser import parse_xml_to_dict


def test_parse_xml_to_dict():
    xml_text = "<root><station>Central/Western</station><aqhi>5</aqhi></root>"
    parsed = parse_xml_to_dict(xml_text)
    assert parsed["root"]["station"] == "Central/Western"
    assert parsed["root"]["aqhi"] == "5"


def test_parse_json_text():
    parsed = parse_json_text('{"station":"Central/Western","aqhi":5}')
    assert parsed["station"] == "Central/Western"
    assert parsed["aqhi"] == 5


def test_parse_csv_text():
    rows = parse_csv_text("station,temperature\nCentral/Western,24.8\n")
    assert rows == [{"station": "Central/Western", "temperature": "24.8"}]


def test_parse_hk_current_aqhi_feed():
    xml_text = """
    <rss>
      <channel>
        <item>
          <title>Central/Western</title>
          <aqhi>5</aqhi>
          <health_risk>Moderate</health_risk>
          <pubDate>2026-04-01T10:00:00+08:00</pubDate>
        </item>
      </channel>
    </rss>
    """
    rows = parse_current_aqhi_feed(xml_text)
    assert rows[0].station_name == "Central/Western"
    assert rows[0].current_aqhi == 5
    assert rows[0].risk_level == "Moderate"


def test_parse_hk_current_aqhi_feed_extracts_station_from_title_text():
    xml_text = """
    <rss>
      <channel>
        <item>
          <title>Central/Western AQHI at 10:00</title>
          <description>Health risk is Moderate. AQHI is 5.</description>
        </item>
      </channel>
    </rss>
    """
    rows = parse_current_aqhi_feed(xml_text)
    assert rows[0].station_name == "Central/Western"
    assert rows[0].current_aqhi == 5


def test_parse_hk_aqhi_history_feed():
    xml_text = """
    <aqhi_history>
      <record><station>Central/Western</station><aqhi>3</aqhi></record>
      <record><station>Central/Western</station><aqhi>5</aqhi></record>
    </aqhi_history>
    """
    rows = parse_aqhi_history_feed(xml_text)
    assert rows[0].aqhi_values == [3, 5]


def test_parse_hk_pollutant_feed():
    xml_text = """
    <pollutants>
      <record>
        <station>Central/Western</station>
        <pm25>18.2</pm25>
        <no2>44.0</no2>
      </record>
    </pollutants>
    """
    rows = parse_pollutants_feed(xml_text)
    assert rows[0].pollutant_summary["pm25"] == 18.2
    assert rows[0].pollutant_summary["no2"] == 44.0


def test_parse_hk_weather_feeds():
    current_weather = parse_current_weather_feed(
        '{"updateTime":"2026-04-01T10:00:00+08:00","temperature":{"data":[{"place":"Hong Kong Observatory","value":24.8}]},"humidity":{"data":[{"place":"Hong Kong Observatory","value":71}]},"rainfall":{"data":[{"place":"Hong Kong Observatory","value":0.3}]}}'
    )
    rainfall = parse_rainfall_feed(
        '{"hourlyRainfall":{"data":[{"place":"Central & Western District","max":0.0},{"place":"Wan Chai","max":0.2}]}}'
    )
    temperatures = parse_temperature_feed(
        "Automatic Weather Station,Air Temperature(degree Celsius)\nHong Kong Observatory,24.8\nHappy Valley,25.1\n"
    )
    humidities = parse_humidity_feed(
        "Automatic Weather Station,Relative Humidity(percent)\nHong Kong Observatory,71\nHappy Valley,74\n"
    )
    winds = parse_wind_feed(
        "Automatic Weather Station,10-Minute Mean Wind Direction,10-Minute Mean Speed(km/hour),10-Minute Maximum Gust(km/hour)\nHong Kong Observatory,E,13.4,21\nHappy Valley,SE,10.1,17\n"
    )

    assert extract_citywide_temperature(current_weather) == 24.8
    assert extract_citywide_humidity(current_weather) == 71.0
    assert extract_citywide_rainfall(current_weather) == 0.3
    assert rainfall["Wan Chai"] == 0.2
    assert temperatures["Happy Valley"] == 25.1
    assert humidities["Hong Kong Observatory"] == 71.0
    assert winds["Happy Valley"]["wind_direction"] == "SE"


def test_parse_hourly_rainfall_list_shape():
    rainfall = parse_rainfall_feed(
        '{"hourlyRainfall":[{"automaticWeatherStation":"Central & Western District","value":0},{"automaticWeatherStation":"Wan Chai","value":2}]}'
    )
    assert rainfall["Central & Western District"] == 0.0
    assert rainfall["Wan Chai"] == 2.0


def test_extract_rainfall_map_from_current_weather():
    current_weather = parse_current_weather_feed(
        '{"updateTime":"2026-04-01T10:00:00+08:00","rainfall":{"data":[{"place":"Central & Western District","max":0},{"place":"Wan Chai","max":1.6}]}}'
    )
    rainfall = extract_rainfall_map_from_current_weather(current_weather)
    assert rainfall["Central & Western District"] == 0.0
    assert rainfall["Wan Chai"] == 1.6
