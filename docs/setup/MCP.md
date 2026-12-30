# MCP servers

Configured in `.mcp.json` at the repo root, so every worktree gets them. Claude Code asks
you to approve them the first time you start it in a worktree.

| Server | Source | Used for | Sign-in |
|---|---|---|---|
| `playwright` | `@playwright/mcp` (npm) | Reading public pages: papers, dataset pages, docs. Never log in to any site with it | None |
| `notion` | `https://mcp.notion.com/mcp` | Daily log and work board | Run `/mcp` in Claude Code and sign in |
| `huggingface` | `https://huggingface.co/mcp` | Searching models and datasets (optional) | See `/mcp` in Claude Code |

GitHub work uses the `gh` command, not an MCP server.
