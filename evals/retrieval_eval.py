"""Offline RAG eval: does the right policy section come back in the top-k? No API key needed.

    python -m evals.retrieval_eval
"""
from helpdesk_assistant import rag

CASES = [
    ("Can I return headphones after 20 days?", "refund_policy.md", "Eligibility"),
    ("Who approves a 300 dollar refund?", "refund_policy.md", "Refund limits"),
    ("Can gift cards be refunded?", "refund_policy.md", "Non-refundable items"),
    ("How long does express shipping take?", "shipping_policy.md", "Delivery times"),
    ("Is shipping free on a 60 dollar order?", "shipping_policy.md", "Free shipping"),
    ("My parcel arrived broken", "shipping_policy.md", "Damaged items"),
    ("How do I reset my password?", "account_faq.md", "Resetting a password"),
    ("When should I escalate to a manager?", "account_faq.md", "Escalation"),
    ("How do I delete my account?", "account_faq.md", "Closing an account"),
]


def main(k: int = 3) -> float:
    hits = 0
    for question, source, section in CASES:
        got = [(r["source"], r["section"]) for r in rag.search_policies(question, k)]
        ok = (source, section) in got
        hits += ok
        print(f"{'PASS' if ok else 'FAIL'}  {question}")
    rate = hits / len(CASES)
    print(f"\nHit@{k}: {hits}/{len(CASES)} = {rate:.0%}")
    return rate


if __name__ == "__main__":
    main()
