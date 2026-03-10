from extraction.schema_validator import SchemaValidator
from extraction.chunker import ContentChunker
from extraction.prompt_builder import PromptBuilder


class TestSchemaValidatorDetailed:
    def test_validates_nested_object(self):
        validator = SchemaValidator()
        schema = {
            "type": "object",
            "properties": {
                "user": {
                    "type": "object",
                    "properties": {"name": {"type": "string"}, "email": {"type": "string"}},
                    "required": ["name"],
                },
            },
        }
        is_valid, errors = validator.validate(
            {"user": {"name": "John", "email": "john@test.com"}}, schema
        )
        assert is_valid

    def test_validates_array(self):
        validator = SchemaValidator()
        schema = {
            "type": "object",
            "properties": {
                "items": {
                    "type": "array",
                    "items": {"type": "object", "properties": {"title": {"type": "string"}}},
                },
            },
        }
        is_valid, errors = validator.validate(
            {"items": [{"title": "Item 1"}, {"title": "Item 2"}]}, schema
        )
        assert is_valid


class TestContentChunker:
    def test_no_split_small_content(self):
        chunker = ContentChunker(max_chunk_size=1000)
        chunks = chunker.split("Short content")
        assert len(chunks) == 1

    def test_splits_large_content(self):
        chunker = ContentChunker(max_chunk_size=100, overlap=10)
        content = "\n".join([f"Line {i}: some content here" for i in range(50)])
        chunks = chunker.split(content)
        assert len(chunks) > 1

    def test_merge_arrays(self):
        chunker = ContentChunker()
        schema = {
            "type": "object",
            "properties": {
                "items": {"type": "array", "items": {"type": "string"}},
                "title": {"type": "string"},
            },
        }
        results = [
            {"items": ["a", "b"], "title": "First"},
            {"items": ["c", "d"], "title": None},
        ]
        merged = chunker.merge(results, schema)
        assert merged["items"] == ["a", "b", "c", "d"]
        assert merged["title"] == "First"


class TestPromptBuilder:
    def test_builds_prompt(self):
        builder = PromptBuilder()
        prompt = builder.build("Some markdown", {"type": "object", "properties": {"name": {"type": "string"}}})
        assert "Some markdown" in prompt
        assert "JSON Schema" in prompt

    def test_builds_error_prompt(self):
        builder = PromptBuilder()
        prompt = builder.build_with_errors(
            "Content", {"type": "object"}, ["Missing field: name"], '{"bad": true}'
        )
        assert "validation errors" in prompt.lower()
        assert "Missing field: name" in prompt
