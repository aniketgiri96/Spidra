# Spidra MCP Server

Expose your Spidra web scraping API as MCP tools for AI agents (Claude, Cursor, etc.).

## Available Tools

| Tool | Description |
|------|-------------|
| `scrape_url` | Scrape a URL and return clean markdown or HTML |
| `map_site` | Discover all URLs on a website |
| `extract_structured` | Scrape + extract structured JSON via LLM |

## Installation

```bash
pip install -e .
```

## Claude Desktop Configuration

Add to `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "spidra": {
      "command": "python",
      "args": ["-m", "mcp.server"],
      "cwd": "/path/to/spidra",
      "env": {
        "ANTHROPIC_API_KEY": "sk-ant-xxxx"
      }
    }
  }
}
```

## Cursor Configuration

Add to `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "spidra": {
      "command": "python",
      "args": ["-m", "mcp.server"],
      "cwd": "/path/to/spidra"
    }
  }
}
```

## Usage Examples

Once configured, AI agents can call:

- **Scrape**: `scrape_url(url="https://example.com")`
- **Map**: `map_site(url="https://example.com", max_links=100)`
- **Extract**: `extract_structured(url="https://example.com", schema={"type": "object", "properties": {"title": {"type": "string"}}})`

## Running Standalone

```bash
python -m mcp.server
```
