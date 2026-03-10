import json

import structlog
from anthropic import AsyncAnthropic

from extraction.prompt_builder import PromptBuilder
from extraction.schema_validator import SchemaValidator
from extraction.chunker import ContentChunker

logger = structlog.get_logger()


class LLMExtractor:
    def __init__(self, api_key: str, model: str = "claude-sonnet-4-20250514"):
        self.client = AsyncAnthropic(api_key=api_key)
        self.model = model
        self.prompt_builder = PromptBuilder()
        self.schema_validator = SchemaValidator()
        self.chunker = ContentChunker()

    async def extract(self, markdown: str, schema: dict, max_retries: int = 2) -> dict:
        if len(markdown) > 8000:
            return await self._extract_chunked(markdown, schema)

        prompt = self.prompt_builder.build(markdown, schema)

        for attempt in range(max_retries + 1):
            try:
                response = await self.client.messages.create(
                    model=self.model,
                    max_tokens=4096,
                    system="You are a data extraction assistant. Return ONLY valid JSON matching the provided schema. No explanation, no markdown code blocks, just raw JSON.",
                    messages=[{"role": "user", "content": prompt}],
                )

                raw_text = response.content[0].text.strip()
                if raw_text.startswith("```"):
                    raw_text = raw_text.split("\n", 1)[1]
                    if raw_text.endswith("```"):
                        raw_text = raw_text[:-3].strip()

                parsed = json.loads(raw_text)

                is_valid, errors = self.schema_validator.validate(parsed, schema)
                if is_valid:
                    return parsed

                if attempt < max_retries:
                    prompt = self.prompt_builder.build_with_errors(markdown, schema, errors, raw_text)
                    logger.info("extraction.retry", attempt=attempt, errors=errors)
                else:
                    logger.warning("extraction.validation_failed", errors=errors)
                    return parsed

            except json.JSONDecodeError as e:
                if attempt < max_retries:
                    logger.info("extraction.json_error", attempt=attempt, error=str(e))
                else:
                    raise

        return {}

    async def _extract_chunked(self, markdown: str, schema: dict) -> dict:
        chunks = self.chunker.split(markdown)
        results = []

        for chunk in chunks:
            result = await self.extract(chunk, schema)
            results.append(result)

        return self.chunker.merge(results, schema)
