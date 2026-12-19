import pytest

from helpdesk_assistant import db, rag, tools


@pytest.fixture(autouse=True)
def fresh_db():
    db.seed()


def test_rag_finds_refund_limits():
    top = rag.search_policies("who can approve a refund above 100 dollars")[0]
    assert top["source"] == "refund_policy.md" and top["section"] == "Refund limits"


def test_rag_finds_password_reset():
    assert rag.search_policies("I forgot my password")[0]["source"] == "account_faq.md"


def test_rag_no_match():
    assert rag.search_policies("zxqv plugh") == []


def test_sql_is_read_only():
    assert tools.run_sql_query("SELECT name FROM customers")["status"] == "ok"
    assert tools.run_sql_query("DELETE FROM orders")["status"] == "error"
    assert tools.run_sql_query("SELECT 1; DROP TABLE orders")["status"] == "error"


def test_refund_small_order_agent_approves():
    r = tools.draft_refund(1001, "too loud")
    assert r["status"] == "pending_approval" and r["requires_approval_from"] == "support_agent"


def test_refund_large_order_needs_manager():
    assert tools.draft_refund(1003, "faulty")["requires_approval_from"] == "support_manager"


def test_refund_denied_for_final_sale_and_undelivered():
    assert tools.draft_refund(1004, "x")["status"] == "denied"
    assert tools.draft_refund(1002, "x")["status"] == "denied"


def test_create_ticket():
    assert tools.create_ticket(1, "Escalation", "details")["status"] == "created"
