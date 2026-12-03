"""The statuses a route declares are the ones it can answer. A request that fails validation is answered by errors.py as
`{"error": "bad_request"}` (422), so a route that can fail validation declares that body, and FastAPI's own
HTTPValidationError is removed from the contract (`strip_default_validation`): it is left only on routes that cannot fail
validation, which a path of plain text ids cannot."""
from collections.abc import Callable
from typing import Any

from fastapi import FastAPI
from fastapi.dependencies.models import Dependant
from fastapi.dependencies.utils import get_dependant

DEFAULT_SCHEMAS = ("HTTPValidationError", "ValidationError")


def _fails(dependant: Dependant) -> bool:
    return bool(dependant.query_params or dependant.header_params or dependant.cookie_params or dependant.body_params
                or any(p.field_info.annotation is not str for p in dependant.path_params)
                or any(_fails(sub) for sub in dependant.dependencies))


def can_fail_validation(path: str, endpoint: Callable[..., Any]) -> bool:
    return _fails(get_dependant(path=path, call=endpoint))


def strip_default_validation(app: FastAPI) -> None:
    """Serves the contract without FastAPI's default 422, which the routes that can answer one declare as ErrorBody."""
    served = app.openapi

    def openapi() -> dict[str, Any]:
        first = app.openapi_schema is None
        schema = served()
        if first:
            for operations in schema["paths"].values():
                for operation in operations.values():
                    answer = operation["responses"].get("422", {}).get("content", {}).get("application/json", {})
                    if answer.get("schema", {}).get("$ref", "").endswith("/HTTPValidationError"):
                        del operation["responses"]["422"]
            for name in DEFAULT_SCHEMAS:
                schema["components"]["schemas"].pop(name, None)
        return schema

    app.openapi = openapi
