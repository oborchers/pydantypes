"""All exported identifiers must consume the entire input."""

import pytest
from pydantic import TypeAdapter, ValidationError

from pydantypes import data, devops, web
from pydantypes.cloud import aws, azure, gcp


@pytest.mark.parametrize(
    "identifier",
    [
        pytest.param(getattr(module, name), id=f"{module.__name__}.{name}")
        for module in (aws, azure, gcp, data, devops, web)
        for name in module.__all__
    ],
)
def test_reject_trailing_newline(identifier: object) -> None:
    adapter = TypeAdapter(identifier)
    schema = adapter.json_schema()
    example = (schema["enum"] if "enum" in schema else schema["examples"])[0]
    adapter.validate_python(example)
    with pytest.raises(ValidationError):
        adapter.validate_python(example + "\n")
