import pytest
from app.import_export import parse_csv, parse_xml

def test_csv_rejects_missing_columns():
    with pytest.raises(ValueError, match="Missing required columns"):
        parse_csv(b"title,steps\nLogin,Click")

def test_xml_validates_xsd():
    invalid = b"<test_cases><test_case><title>Missing fields</title></test_case></test_cases>"
    with pytest.raises(ValueError, match="schema validation failed"):
        parse_xml(invalid)

def test_valid_xml():
    valid = b"""<test_cases><test_case><title>Login</title><steps>Submit</steps><expected_result>Success</expected_result><priority>High</priority></test_case></test_cases>"""
    assert parse_xml(valid)[0]["priority"] == "High"

