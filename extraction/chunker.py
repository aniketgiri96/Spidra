class ContentChunker:
    def __init__(self, max_chunk_size: int = 6000, overlap: int = 500):
        self.max_chunk_size = max_chunk_size
        self.overlap = overlap

    def split(self, content: str) -> list[str]:
        if len(content) <= self.max_chunk_size:
            return [content]

        chunks = []
        lines = content.split("\n")
        current_chunk = []
        current_size = 0

        for line in lines:
            line_size = len(line) + 1
            if current_size + line_size > self.max_chunk_size and current_chunk:
                chunks.append("\n".join(current_chunk))
                overlap_lines = []
                overlap_size = 0
                for prev_line in reversed(current_chunk):
                    if overlap_size + len(prev_line) > self.overlap:
                        break
                    overlap_lines.insert(0, prev_line)
                    overlap_size += len(prev_line)
                current_chunk = overlap_lines
                current_size = overlap_size

            current_chunk.append(line)
            current_size += line_size

        if current_chunk:
            chunks.append("\n".join(current_chunk))

        return chunks

    def merge(self, results: list[dict], schema: dict) -> dict:
        if not results:
            return {}
        if len(results) == 1:
            return results[0]

        merged = {}
        schema_props = schema.get("properties", {})

        for key, prop_schema in schema_props.items():
            if prop_schema.get("type") == "array":
                merged[key] = []
                for result in results:
                    if key in result and isinstance(result[key], list):
                        merged[key].extend(result[key])
            else:
                for result in results:
                    if key in result and result[key] is not None:
                        merged[key] = result[key]
                        break

        return merged
