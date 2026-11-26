# 调研简报：MCP 授权流程和安全注意事项

## 关键发现（抽取自开源文档）

1. Authorization is OPTIONAL for MCP implementations. **[1]**
2. When implementing Client ID Metadata Documents, authorization servers MUST consider the security implications **[2]**
3. Authorization servers providing OpenID Connect Discovery 1.0 MUST include code_challenge_methods_supported in their metadata to ensure MCP compatibility. **[3]**

## 来源

[1] mcp · docs-specification-2026-07-28-basic-authorization-index › Protocol Requirements — https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/basic/authorization/index.mdx
[2] mcp · docs-specification-2026-07-28-basic-authorization-security-considerations › Client ID Metadata Document Security — https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/basic/authorization/security-considerations.mdx
[3] mcp · docs-specification-2026-07-28-basic-authorization-security-considerations › Authorization Code Protection — https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/basic/authorization/security-considerations.mdx

## 检索诊断

- 检索轮次：2；累计证据块：9
- 查询改写：双语术语桥接（authorization, security）
- 答案 groundedness（词汇覆盖代理指标）：1.0

> 本报告为抽取式简报，所有句子均来自真实开源文档；接入真实 LLM 后可做生成式综合。

- round 1: MCP 授权流程和安全注意事项
- round 2: authorization security specification details and best practices

### Trace
```
{'run_id': '05f9b92cd439', 'duration_ms': 12.5, 'spans': 11, 'llm_calls': 6, 'tool_calls': 5, 'tool_errors': 0, 'tokens_in': 11385, 'tokens_out': 570, 'est_cost_usd': 0.003427, 'blocked': 0}
```
