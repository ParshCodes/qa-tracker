import csv
import io
from pathlib import Path
from lxml import etree

from .models import Priority

FIELDS = ["title", "steps", "expected_result", "priority", "tags", "linked_requirement"]
XSD_PATH = Path(__file__).parent / "test_cases.xsd"


def parse_csv(content: bytes) -> list[dict]:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("CSV must be UTF-8 encoded") from exc
    reader = csv.DictReader(io.StringIO(text))
    missing = set(FIELDS[:4]) - set(reader.fieldnames or [])
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")
    rows = []
    for line, row in enumerate(reader, start=2):
        if not row.get("title", "").strip():
            raise ValueError(f"Row {line}: title is required")
        try:
            priority = Priority(row.get("priority", "Medium").title()).value
        except ValueError as exc:
            raise ValueError(f"Row {line}: invalid priority '{row.get('priority')}'") from exc
        rows.append({key: (row.get(key) or "").strip() or None for key in FIELDS} | {"priority": priority})
    return rows


def parse_xml(content: bytes) -> list[dict]:
    try:
        parser = etree.XMLParser(resolve_entities=False, no_network=True)
        document = etree.fromstring(content, parser)
        schema = etree.XMLSchema(etree.parse(str(XSD_PATH)))
    except etree.XMLSyntaxError as exc:
        raise ValueError(f"Malformed XML: {exc}") from exc
    if not schema.validate(document):
        errors = "; ".join(error.message for error in schema.error_log)
        raise ValueError(f"XML schema validation failed: {errors}")
    return [{
        "title": node.findtext("title"), "steps": node.findtext("steps"),
        "expected_result": node.findtext("expected_result"), "priority": node.findtext("priority"),
        "tags": node.findtext("tags") or "", "linked_requirement": node.findtext("linked_requirement"),
    } for node in document.findall("test_case")]


def to_csv(cases) -> str:
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["id", *FIELDS])
    writer.writeheader()
    for case in cases:
        writer.writerow({key: getattr(case, key) for key in ["id", *FIELDS]})
    return output.getvalue()


def to_xml(cases) -> bytes:
    root = etree.Element("test_cases")
    for case in cases:
        node = etree.SubElement(root, "test_case")
        for field in FIELDS:
            value = getattr(case, field)
            if value is not None:
                etree.SubElement(node, field).text = value.value if hasattr(value, "value") else str(value)
    return etree.tostring(root, pretty_print=True, xml_declaration=True, encoding="UTF-8")

