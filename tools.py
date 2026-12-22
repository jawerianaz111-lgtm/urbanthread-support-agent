from datetime import date, datetime

AUTO_REFUND_LIMIT = 100.0
REFUND_WINDOW_DAYS = 30

# Nakli database: asli store mein yeh real database hoga
ORDERS = {
    "1234": {"email": "ali@example.com", "status": "delivered",
             "item": "Blue Hoodie", "total": 45.0,
             "delivered_on": "2026-11-20", "final_sale": False},
    "1235": {"email": "sara@example.com", "status": "processing",
             "item": "Leather Wallet", "total": 120.0,
             "delivered_on": None, "final_sale": False},
    "1236": {"email": "omar@example.com", "status": "delivered",
             "item": "Denim Jacket", "total": 80.0,
             "delivered_on": "2026-10-01", "final_sale": False},
    "1237": {"email": "hina@example.com", "status": "delivered",
             "item": "Winter Coat", "total": 150.0,
             "delivered_on": "2026-12-05", "final_sale": False},
    "1238": {"email": "zara@example.com", "status": "processing",
             "item": "Silk Scarf", "total": 25.0,
             "delivered_on": None, "final_sale": False},
}


def lookup_order(order_id: str, email: str) -> dict:
    order = ORDERS.get(order_id)
    if order is None:
        return {"found": False, "reason": "Order not found"}
    if order["email"] != email:
        return {"found": False, "reason": "Email does not match this order"}
    return {"found": True, "order": order}


def check_refund_eligibility(order: dict, today=None) -> dict:
    if today is None:
        today = date.today()

    if order["final_sale"]:
        return {"decision": "denied",
                "reason": "Final sale items cannot be refunded"}

    if order["delivered_on"] is None:
        return {"decision": "denied",
                "reason": "Order has not been delivered yet"}

    delivered = datetime.strptime(order["delivered_on"], "%Y-%m-%d").date()
    days = (today - delivered).days

    if days > REFUND_WINDOW_DAYS:
        return {"decision": "escalate",
                "reason": f"Delivered {days} days ago, outside the 30-day window"}

    if order["total"] > AUTO_REFUND_LIMIT:
        return {"decision": "needs_human_approval",
                "reason": f"Refund of ${order['total']} is above the ${AUTO_REFUND_LIMIT} limit"}

    return {"decision": "auto_approve",
            "reason": "Within 30 days and under the limit"}


def cancel_order(order: dict) -> dict:
    """Sirf 'processing' order cancel ho sakta hai."""
    if order["status"] == "cancelled":
        return {"ok": False, "reason": "This order is already cancelled"}
    if order["status"] != "processing":
        return {"ok": False,
                "reason": f"It is already {order['status']}. Please request a return or refund instead"}
    order["status"] = "cancelled"
    return {"ok": True}


if __name__ == "__main__":
    fixed_today = date(2026, 12, 15)
    tests = [("1234", "ali@example.com"), ("1235", "sara@example.com"),
             ("1236", "omar@example.com"), ("1237", "hina@example.com")]
    for order_id, email in tests:
        result = lookup_order(order_id, email)
        print(order_id, check_refund_eligibility(result["order"], fixed_today))
    print("cancel 1238:", cancel_order(lookup_order("1238", "zara@example.com")["order"]))
    print("cancel 1234:", cancel_order(lookup_order("1234", "ali@example.com")["order"]))