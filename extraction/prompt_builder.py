import json


class PromptBuilder:
    def build(self, markdown: str, schema: dict) -> str:
        schema_str = json.dumps(schema, indent=2)
        return f"""Extract structured data from the following content according to the JSON schema provided.

## JSON Schema
{schema_str}

## Content
{markdown}

## Instructions
- Extract ALL relevant data from the content that matches the schema
- Return ONLY valid JSON matching the schema
- If a field cannot be found, use null
- For arrays, include all matching items found in the content
- Be precise and accurate — only include data that is explicitly stated"""

    def build_with_errors(
        self, markdown: str, schema: dict, errors: list[str], previous_output: str
    ) -> str:
        schema_str = json.dumps(schema, indent=2)
        errors_str = "\n".join(f"- {e}" for e in errors)
        return f"""Your previous extraction had validation errors. Please fix them and try again.

## Previous Output
{previous_output}

## Validation Errors
{errors_str}

## JSON Schema
{schema_str}

## Content
{markdown}

## Instructions
- Fix the validation errors listed above
- Return ONLY valid JSON matching the schema
- Ensure all required fields are present and correctly typed"""
