"""Démo 2 — XML parsing défensif (stdlib) — Séance 7 live coding."""

import logging
import xml.etree.ElementTree as ET

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MAX_XML_SIZE = 1_000_000
EXPECTED_FIELDS = {"id", "title", "author", "date"}


def parse_document_xml(raw_xml: str) -> dict:
    """Parse un XML de métadonnées document de manière défensive."""
    if len(raw_xml) > MAX_XML_SIZE:
        logger.warning("XML trop volumineux : %d octets", len(raw_xml))
        raise ValueError("Payload trop volumineux")

    upper = raw_xml.upper()
    if "<!DOCTYPE" in upper or "<!ENTITY" in upper:
        logger.warning("DOCTYPE/ENTITY détecté dans XML — rejeté")
        raise ValueError("Payload invalide")

    try:
        root = ET.fromstring(raw_xml)
    except ET.ParseError as e:
        logger.warning("XML mal formé : %s", e)
        raise ValueError("Payload invalide") from e

    result: dict[str, str] = {}
    for field_name in EXPECTED_FIELDS:
        elem = root.find(field_name)
        if elem is not None and elem.text:
            result[field_name] = elem.text.strip()

    missing = {"id", "title"} - result.keys()
    if missing:
        logger.warning("Champs manquants dans XML : %s", missing)
        raise ValueError("Payload invalide")

    return result


if __name__ == "__main__":
    xml_input = """<?xml version="1.0" encoding="UTF-8"?>
    <document>
        <id>42</id>
        <title>Rapport annuel</title>
        <author>Bob</author>
        <date>2026-01-15</date>
    </document>"""

    result = parse_document_xml(xml_input)
    print("Parsé :", result)

    # Test rejet DOCTYPE
    try:
        parse_document_xml('<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe "bad">]><document><id>1</id><title>X</title></document>')
    except ValueError as e:
        print("DOCTYPE rejeté :", e)
