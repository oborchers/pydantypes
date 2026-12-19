"""Validated type for Data URIs (RFC 2397)."""

from __future__ import annotations

import base64
import binascii
import re
from typing import Any, ClassVar
from urllib.parse import unquote

from pydantic import GetCoreSchemaHandler, GetJsonSchemaHandler
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import CoreSchema, PydanticCustomError

from pydantypes._internal import _str_type_core_schema

# ---------------------------------------------------------------------------
# Pattern A: DataUri
# ---------------------------------------------------------------------------

_TOKEN = r"[a-zA-Z0-9][a-zA-Z0-9!#$&\-^_.+]*"
_MEDIA_TYPE_RE = re.compile(rf"^{_TOKEN}/{_TOKEN}$")
_PARAM_RE = re.compile(rf"^{_TOKEN}=(?:\"[^\"]+\"|[^;\s\"]+)$")


# Source: https://datatracker.ietf.org/doc/html/rfc2397
class DataUri(str):
    """A data URI like data:text/plain;base64,SGVsbG8= with parsed components.

    Parameters follow RFC 2397 name=value syntax, Base64 payloads must be padded,
    and parameter values cannot contain commas or semicolons.
    """

    _pattern: ClassVar[re.Pattern[str]] = re.compile(r"^(?i:data):(?P<header>[^,]*),(?P<data>.*)$")

    media_type: str
    is_base64: bool
    data: str

    def __new__(cls, value: str) -> DataUri:
        """Create and validate a new DataUri instance."""
        m = cls._pattern.fullmatch(value)
        if not m:
            raise PydanticCustomError(
                "data_uri",
                "Invalid Data URI: {value}",
                {"value": value},
            )

        header = m.group("header")
        data = m.group("data")

        parts = header.split(";") if header else []
        is_base64 = bool(parts) and parts[-1].lower() == "base64"
        if is_base64:
            parts = parts[:-1]

        type_part = parts[0] if parts else ""
        params = parts[1:] if parts else []

        if type_part:
            if not _MEDIA_TYPE_RE.fullmatch(type_part):
                raise PydanticCustomError(
                    "data_uri",
                    "Invalid Data URI: invalid media type. Got: {value}",
                    {"value": value},
                )
            media_type = ";".join(parts)
        elif params:
            media_type = "text/plain;" + ";".join(params)
        else:
            media_type = "text/plain;charset=US-ASCII"

        for param in params:
            if not _PARAM_RE.fullmatch(param):
                raise PydanticCustomError(
                    "data_uri",
                    "Invalid Data URI: invalid media type parameter. Got: {value}",
                    {"value": value},
                )

        if is_base64 and data:
            try:
                base64.b64decode(unquote(data), validate=True)
            except (binascii.Error, ValueError) as e:
                raise PydanticCustomError(
                    "data_uri",
                    "Invalid Data URI: invalid base64 data. Got: {value}",
                    {"value": value},
                ) from e

        instance = str.__new__(cls, value)
        instance.media_type = media_type
        instance.is_base64 = is_base64
        instance.data = data
        return instance

    @classmethod
    def _validate(cls, value: str) -> DataUri:
        """Validate a string as a Data URI."""
        return cls(value)

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source_type: Any, handler: GetCoreSchemaHandler
    ) -> CoreSchema:
        """Return the Pydantic core schema for DataUri."""
        return _str_type_core_schema(cls, source_type, handler)

    @classmethod
    def __get_pydantic_json_schema__(
        cls, _core_schema: CoreSchema, handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        """Return the JSON schema for DataUri."""
        return {
            "type": "string",
            "format": "data-uri",
            "pattern": cls._pattern.pattern,
            "description": "A Data URI (RFC 2397) like data:text/plain;base64,SGVsbG8=",
            "examples": [
                "data:text/plain;charset=utf-8,hello",
                "data:image/png;base64,iVBORw0KGgo=",
            ],
            "title": "DataUri",
        }
