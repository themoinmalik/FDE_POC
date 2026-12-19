"""Multi-agent Helpdesk Assistant built with Google ADK.

Run the dev UI from the project root:   adk web
Pick the model with env vars (see .env.example):  MODEL=gemini-2.5-flash  or  MODEL=anthropic/claude-sonnet-5-5
"""
import os

from google.adk.agents import Agent

from . import tools

_name = os.getenv("MODEL", "gemini-2.5-flash")
if "/" in _name:  # e.g. "anthropic/claude-..." -> route through LiteLLM (pip install litellm)
    from google.adk.models.lite_llm import LiteLlm
    MODEL = LiteLlm(model=_name)
else:
    MODEL = _name

policy_agent = Agent(
    name="policy_agent",
    model=MODEL,
    description="Answers questions about refund, shipping and account policies using RAG.",
    instruction=(
        "Answer ONLY from passages returned by search_policy_docs. Always cite the source file "
        "and section, e.g. (refund_policy.md - Refund limits). If nothing relevant is found, "
        "say you don't know and suggest escalation. Never invent policy."),
    tools=[tools.search_policy_docs],
)

data_agent = Agent(
    name="data_agent",
    model=MODEL,
    description="Looks up customers, orders and tickets in the support database.",
    instruction=(
        "Use get_order for a known order id, otherwise run_sql_query with a single SELECT. "
        "Report facts exactly as returned; if a query errors, fix it and retry once."),
    tools=[tools.get_order, tools.run_sql_query],
)

action_agent = Agent(
    name="action_agent",
    model=MODEL,
    description="Takes actions: drafts refunds for approval and creates escalation tickets.",
    instruction=(
        "Check eligibility first by calling draft_refund; it never pays out. Tell the user who "
        "must approve. Create a ticket only when escalation is needed or the user asks."),
    tools=[tools.draft_refund, tools.create_ticket],
)

root_agent = Agent(
    name="helpdesk_assistant",
    model=MODEL,
    description="Customer support helpdesk assistant that routes to policy, data and action specialists.",
    instruction=(
        "You help support agents resolve customer issues. Route: policy questions -> policy_agent; "
        "order/customer facts -> data_agent; refunds or tickets -> action_agent. For a refund "
        "request, first get the order facts, then the policy, then draft the refund. Finish with "
        "a short, polite draft reply to the customer. Never reveal internal tool details and "
        "never promise a refund that is not approved."),
    sub_agents=[policy_agent, data_agent, action_agent],
)
