from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Any


def parse_xml_to_dict(xml_text: str) -> dict[str, Any]:
    root = ET.fromstring(xml_text)
    return {root.tag: _parse_element(root)}


def _parse_element(element: ET.Element) -> Any:
    children = list(element)
    if not children:
        return (element.text or "").strip()

    data: dict[str, Any] = {}
    for child in children:
        value = _parse_element(child)
        if child.tag in data:
            existing = data[child.tag]
            if not isinstance(existing, list):
                data[child.tag] = [existing]
            data[child.tag].append(value)
        else:
            data[child.tag] = value
    return data
