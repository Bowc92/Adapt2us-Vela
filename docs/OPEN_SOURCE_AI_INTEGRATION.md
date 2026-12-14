# Open-source AI integration scope

Additive candidate register. No dependency installation, upstream import, live connector, data transfer or change to runtime behavior. Preserve existing standalone behavior, permissions, licensing and product ownership. Do not download or execute unreviewed code or weights. Use only explicitly authorized versioned adapters; all candidate versions/licenses/SBOM remain pending. Public distributions require separate review.

| Blueprint | Capability | Candidate upstream |
|---|---|---|
| C2/C4 | Mission graph and durable work | [Apache AGE](https://github.com/apache/age); [PostgreSQL](https://github.com/postgres/postgres); [Temporal](https://github.com/temporalio/temporal); [LangGraph](https://github.com/langchain-ai/langgraph) |
| C2 | Memory compiler | [pgvector](https://github.com/pgvector/pgvector); [Docling](https://github.com/docling-project/docling) |
| C4 | Studio and collaboration | [React](https://github.com/facebook/react); [Tiptap](https://github.com/ueberdosis/tiptap); [Yjs](https://github.com/yjs/yjs) |
| G1.2 | OmniVal perception and asset graphs | [OpenCV](https://github.com/opencv/opencv); [PostGIS](https://github.com/postgis/postgis) |
| G4 | Automotive interfaces | [python-can](https://github.com/hardbyte/python-can); local read-only diagnostic adapters |
| C4 | Forge and Edge | Versioned AI Builder, Deploy and AI interfaces; [MCP](https://github.com/modelcontextprotocol/python-sdk) |

G = Gemini; O = OpenAI; C = Claude. Each row is a target capability, not proof of implementation. Use synthetic fixtures, verify existing tests, isolate optional feature integration and document rollback. No automatic paid fallback.
