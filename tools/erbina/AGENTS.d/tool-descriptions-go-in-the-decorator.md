---
applies_to:
  - tools/erbina/server.py
---

## An MCP tool's model-facing text goes in description=

The model reads it at call time, and the repo caps docstrings at one line, so pass long text as `@mcp.tool(description=...)`; shortening it changes how the agent uses the tool.
