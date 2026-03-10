from typing import Any


class SchemaValidator:
    def validate(self, data: Any, schema: dict) -> tuple[bool, list[str]]:
        errors = []
        self._validate_value(data, schema, "", errors)
        return len(errors) == 0, errors

    def _validate_value(self, value: Any, schema: dict, path: str, errors: list[str]):
        schema_type = schema.get("type")

        if schema_type == "object":
            if not isinstance(value, dict):
                errors.append(f"{path}: expected object, got {type(value).__name__}")
                return

            required = schema.get("required", [])
            for field in required:
                if field not in value:
                    errors.append(f"{path}.{field}: required field missing")

            properties = schema.get("properties", {})
            for key, prop_schema in properties.items():
                if key in value:
                    self._validate_value(value[key], prop_schema, f"{path}.{key}", errors)

        elif schema_type == "array":
            if not isinstance(value, list):
                errors.append(f"{path}: expected array, got {type(value).__name__}")
                return

            items_schema = schema.get("items", {})
            for i, item in enumerate(value):
                self._validate_value(item, items_schema, f"{path}[{i}]", errors)

        elif schema_type == "string":
            if value is not None and not isinstance(value, str):
                errors.append(f"{path}: expected string, got {type(value).__name__}")

        elif schema_type in ("number", "integer"):
            if value is not None and not isinstance(value, (int, float)):
                errors.append(f"{path}: expected {schema_type}, got {type(value).__name__}")

        elif schema_type == "boolean":
            if value is not None and not isinstance(value, bool):
                errors.append(f"{path}: expected boolean, got {type(value).__name__}")
