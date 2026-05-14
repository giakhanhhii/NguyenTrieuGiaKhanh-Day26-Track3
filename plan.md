# Agent với MCP Database + GitHub Tools

## 1. Agent với MCP Database + GitHub Tools

1. **Setup:** Claude Desktop + custom PostgreSQL MCP server + official GitHub MCP server
2. **Inspector test:** verify tool schemas, output format, error handling
3. **Task:** “Query sales DB rồi create GitHub issue with analysis” — requires cả 2 servers
4. **E2E:** Claude routes `query_db` sang `postgres-mcp`, `create_issue` sang `github-mcp` seamlessly

---

## 2. Demo Architecture — Multi-Server MCP

```text
User
  │ prompt
  ▼
Claude Desktop
(Host + LLM)
  │ stdio                         ┌─────────────┐
  ├──────────────────────────────►│ postgres-mcp│
  │                               └──────┬──────┘
  │                                      ├── query_sales
  │                                      └── get_schema
  │ stdio                         ┌───────────┐
  └──────────────────────────────►│ github-mcp│
                                  └─────┬─────┘
                                        ├── create_issue
                                        └── list_repos
```

> User hỏi: “phân tích doanh số Q3 rồi tạo issue” → Claude tự route `query_sales` sang `postgres-mcp`, nhận data, phân tích, rồi gọi `create_issue` sang `github-mcp`.
>
> **Seamless multi-tool orchestration.**

---

## 3. Lab #26

**Mục tiêu:** Build custom MCP server + test cross-client compatibility

**Deliverable:** GitHub repo: MCP server (3 tools) + Inspector test screenshots + Claude Desktop integration demo

**Thời gian:** 2 giờ

---

## 4. Lab 26 — Các bước thực hành

1. **Build MCP Server:** FastMCP, expose 3 tools (search, insert, aggregate) cho database
2. **Add Resource:** expose database schema qua `@mcp.resource()` cho dynamic context
3. **Test với Inspector:** verify tool schemas, test calls, check error responses
4. **Claude Desktop:** config json, E2E test, verify multi-tool routing

> GitHub repo + README: tool descriptions, Inspector screenshots, Claude Desktop demo video (2 phút). **Bonus:** implement auth cho SSE transport.
