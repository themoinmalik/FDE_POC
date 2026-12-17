"""Tools the agents can call. Plain functions with docstrings: ADK turns them into tool schemas."""
from __future__ import annotations

import re

from . import db, rag

_FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|alter|create|attach|pragma|replace)\b", re.I)
AGENT_REFUND_LIMIT = 100.0


def search_policy_docs(query: str) -> dict:
    """Search company policy documents (refunds, shipping, accounts) and return cited passages.

    Args:
        query: The customer's question in plain language.
    """
    results = rag.search_policies(query)
    return {"status": "ok" if results else "no_match", "passages": results}


def run_sql_query(query: str) -> dict:
    """Run a read-only SQL SELECT on the support database.

    Tables: customers(id, name, email, tier), orders(id, customer_id, product, amount,
    status, ordered_on, delivered_on, final_sale), tickets(id, customer_id, subject, body, status).

    Args:
        query: A single SELECT statement.
    """
    q = query.strip().rstrip(";")
    if not q.lower().startswith("select") or ";" in q or _FORBIDDEN.search(q):
        return {"status": "error", "message": "Only a single read-only SELECT is allowed."}
    conn = db.connect()
    try:
        rows = [dict(r) for r in conn.execute(q).fetchmany(50)]
        return {"status": "ok", "rows": rows}
    except Exception as exc:  # surface SQL errors so the model can self-correct
        return {"status": "error", "message": str(exc)}
    finally:
        conn.close()


def get_order(order_id: int) -> dict:
    """Look up one order with its customer.

    Args:
        order_id: The numeric order id, e.g. 1001.
    """
    conn = db.connect()
    row = conn.execute(
        "SELECT o.*, c.name AS customer_name, c.tier FROM orders o "
        "JOIN customers c ON c.id = o.customer_id WHERE o.id = ?", (order_id,)).fetchone()
    conn.close()
    return {"status": "ok", "order": dict(row)} if row else {"status": "not_found"}


def draft_refund(order_id: int, reason: str) -> dict:
    """Prepare a refund for review. Never pays out: returns who must approve it.

    Args:
        order_id: Order to refund.
        reason: Customer's reason, in one sentence.
    """
    found = get_order(order_id)
    if found["status"] != "ok":
        return found
    o = found["order"]
    if o["final_sale"]:
        return {"status": "denied", "reason": "Item is final sale and non-refundable."}
    if o["status"] != "delivered":
        return {"status": "denied", "reason": f"Order is '{o['status']}', not delivered yet."}
    amount = o["amount"]
    approver = ("support_agent" if amount <= AGENT_REFUND_LIMIT
                else "support_manager" if amount <= 1000 else "finance_review")
    return {"status": "pending_approval", "order_id": order_id, "amount": amount,
            "reason": reason, "requires_approval_from": approver}


def create_ticket(customer_id: int, subject: str, body: str) -> dict:
    """Create a support ticket (e.g. to escalate to a human).

    Args:
        customer_id: Customer id.
        subject: Short subject line.
        body: Full description of the issue.
    """
    conn = db.connect()
    cur = conn.execute("INSERT INTO tickets (customer_id, subject, body) VALUES (?,?,?)",
                       (customer_id, subject, body))
    conn.commit()
    ticket_id = cur.lastrowid
    conn.close()
    return {"status": "created", "ticket_id": ticket_id}
