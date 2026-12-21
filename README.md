# Helpdesk Assistant - an FDE learning prototype

A multi-agent customer-support helpdesk assistant covering **Gen AI, RAG, agents and Google ADK** end to end.

```
support agent's question
        |
  root_agent (ADK)  -- routing + guardrails + draft reply
     |-- policy_agent  -> search_policy_docs   (RAG: chunk -> BM25 -> cited passages)
     |-- data_agent    -> get_order, run_sql_query (read-only SQLite)
     `-- action_agent  -> draft_refund (approval tiers), create_ticket
```

### Agent graph (as shown in `adk web`)

![Agent graph: helpdesk_assistant routes to policy_agent, data_agent and action_agent, each with its tools](docs/agent-graph.png)

This is the live graph from the `adk web` UI. Solid arrows are delegation between agents,
dashed arrows are the tools each agent can call. Highlighted nodes show the path taken for the
current request. Here `helpdesk_assistant` handed the request to `data_agent`, which called
`run_sql_query`.

| Node | Role | Tools |
|---|---|---|
| `helpdesk_assistant` | Root agent. Routes each request to a specialist and writes the final reply. | none (delegates only) |
| `policy_agent` | Answers policy questions from retrieved passages, with citations (RAG). | `search_policy_docs` |
| `data_agent` | Looks up customers, orders and tickets in the SQLite database. | `get_order`, `run_sql_query` |
| `action_agent` | Drafts refunds (with approval tiers) and creates escalation tickets. | `draft_refund`, `create_ticket` |

## Setup
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example helpdesk_assistant\.env     # then add your API key
```

## Run
| What | Command | Needs API key |
|---|---|---|
| Tests (tools, SQL safety, RAG) | `.\.venv\Scripts\python.exe -m pytest -q` | No |
| Retrieval eval | `.\.venv\Scripts\python.exe -m evals.retrieval_eval` | No |
| Agent dev UI | `.\.venv\Scripts\adk.exe web` (open the URL, pick `helpdesk_assistant`) | Yes |

Try in the UI: *"Customer Rahul wants a refund on order 1003, it is faulty. What do we do?"*
Expected flow: data_agent fetches the order, policy_agent cites the refund limits,
action_agent drafts a refund needing **support_manager** approval, root agent writes the reply.

## Where each topic lives
| Topic | File | What to study |
|---|---|---|
| Gen AI | `agent.py` | Instructions as prompts, grounding ("answer only from passages"), draft replies |
| RAG | `rag.py` | Chunking by heading, BM25 scoring, citations, no-match handling |
| Agents / tools | `tools.py` | Docstrings become tool schemas; read-only SQL guard; approval tiers |
| ADK | `agent.py` | `Agent`, `sub_agents` delegation, model switching, `adk web` |
| Evals | `evals/`, `tests/` | Measure before you improve |

## Learning exercise: fix the two failing eval cases
`retrieval_eval` scores 7/9. It fails on *"return headphones"* (policy says "refund") and
*"parcel arrived broken"* (policy says "damaged"). Keyword search cannot bridge synonyms.
Ways to fix it, in order of effort:
1. **Query expansion**: ask the LLM to rewrite the query with synonyms before searching.
2. **Add synonyms to chunks** (cheap, brittle).
3. **Embeddings**: embed chunks and query (e.g. Gemini `text-embedding-004`), blend cosine
   similarity with BM25 (hybrid search). Re-run the eval and watch Hit@3 go up.

## Next steps (FDE-style)
- Swap sample SQLite for a real customer source and handle messy data.
- Human-in-the-loop approval for `draft_refund` (ADK tool confirmation).
- Agent-level evals (`adk eval`) with expected tool trajectories.
- Logging/tracing, auth, deployment (Cloud Run / container).

## Notes
- Built on Python 3.15 where numpy/chromadb wheels were unavailable, hence pure-Python BM25.
- All data is fake. Do not put client data or secrets in this repo.
