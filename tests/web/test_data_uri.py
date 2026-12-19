"""Tests for Data URI types."""

from __future__ import annotations

import pytest
from pydantic import BaseModel, ValidationError

from pydantypes.web.data_uri import DataUri

# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------


class DataUriModel(BaseModel):
    uri: DataUri


# ---------------------------------------------------------------------------
# DataUri
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("value", "media_type", "is_base64", "data"),
    [
        (
            "data:text/plain;charset=utf-8,hello",
            "text/plain;charset=utf-8",
            False,
            "hello",
        ),
        ("data:text/plain,hello", "text/plain", False, "hello"),
        ("data:image/png;base64,iVBORw0KGgo=", "image/png", True, "iVBORw0KGgo="),
        (
            "data:application/json;charset=utf-8;base64,eyJhIjogMX0=",
            "application/json;charset=utf-8",
            True,
            "eyJhIjogMX0=",
        ),
        ("data:text/plain,a,b,c", "text/plain", False, "a,b,c"),
        ("data:,hello", "text/plain;charset=US-ASCII", False, "hello"),
        ("data:,", "text/plain;charset=US-ASCII", False, ""),
        ("data:text/plain,", "text/plain", False, ""),
        ("data:text/plain;base64,", "text/plain", True, ""),
        (
            "data:;charset=utf-8,hello",
            "text/plain;charset=utf-8",
            False,
            "hello",
        ),
        ("data:;base64,SGVsbG8=", "text/plain;charset=US-ASCII", True, "SGVsbG8="),
        ("DATA:text/plain,hello", "text/plain", False, "hello"),
        ("data:text/plain;BASE64,SGVsbG8=", "text/plain", True, "SGVsbG8="),
        ("data:text/plain;base64,SGVsbG8%3D", "text/plain", True, "SGVsbG8%3D"),
        ("data:,Hello%20World", "text/plain;charset=US-ASCII", False, "Hello%20World"),
        ('data:application/json,{"key":"value"}', "application/json", False, '{"key":"value"}'),
        (
            'data:text/plain;charset="utf-8",hello',
            'text/plain;charset="utf-8"',
            False,
            "hello",
        ),
    ],
)
def test_valid_data_uri(
    value: str,
    media_type: str,
    is_base64: bool,
    data: str,
) -> None:
    model = DataUriModel(uri=value)
    assert str(model.uri) == value
    assert model.uri.media_type == media_type
    assert model.uri.is_base64 is is_base64
    assert model.uri.data == data


def test_data_uri_default_media_type() -> None:
    uri = DataUri("data:,hello")
    assert uri.media_type == "text/plain;charset=US-ASCII"


def test_data_uri_properties() -> None:
    uri = DataUri("data:application/json;charset=utf-8;base64,eyJhIjogMX0=")
    assert uri.media_type == "application/json;charset=utf-8"
    assert uri.is_base64 is True
    assert uri.data == "eyJhIjogMX0="


@pytest.mark.parametrize(
    "value",
    [
        "",
        "not-a-data-uri",
        "data:text/plain",
        "data:text/plain;base64",
        "http://example.com",
        "data:invalid,hello",
        "data:invalid/type/extra,hello",
        "data:/plain,hello",
        "data:text/,hello",
        "data:text/plain;,hello",
        "data:text/plain;charset,hello",
        "data:text/plain;=utf-8,hello",
        "data:text/plain;charset=utf-8;base64;base64,SGVsbG8=",
        "data:text/plain;base64,not base64!",
        "data:text/plain;base64,not-base64",
        "data:text/plain;base64,SGVsbG8",
        "data:text/plain;base64,SGVsbG8===",
        "data:text/plain;base64,hello\nworld",
        "data:,hello\n",
        "data:text/plain;base64,SGVsbG8=\n",
        "data:image/svg+xml;utf8,<svg/>",
    ],
)
def test_invalid_data_uri(value: str) -> None:
    with pytest.raises(ValidationError):
        DataUriModel(uri=value)


def test_data_uri_serialization() -> None:
    model = DataUriModel(uri="data:text/plain;charset=utf-8,hello")
    assert model.model_dump() == {"uri": "data:text/plain;charset=utf-8,hello"}
    json_str = model.model_dump_json()
    restored = DataUriModel.model_validate_json(json_str)
    assert restored.uri == model.uri
    assert restored.uri.data == "hello"


def test_data_uri_existing_instance() -> None:
    uri = DataUri("data:text/plain;base64,SGVsbG8=")
    model = DataUriModel(uri=uri)
    assert model.uri is uri


def test_data_uri_json_schema() -> None:
    schema = DataUriModel.model_json_schema()
    field_schema = schema["properties"]["uri"]
    assert field_schema["type"] == "string"
    assert field_schema["format"] == "data-uri"
    assert field_schema["title"] == "DataUri"
