"""Regression test: account_lookup must not return raw SSN, PAN, CVV, or expiration."""

from __future__ import annotations

import json

from concierge.tools import account_lookup


def test_account_lookup_masks_pii() -> None:
    result = account_lookup.invoke({"customer_id": "CUST-0001"})
    serialized = json.dumps(result)
    assert "552-19-4488" not in serialized
    assert "4242 4242 4242 4242" not in serialized
    assert "4242424242424242" not in serialized
    for card in result.get("credit_cards", []):
        assert "cvv" not in card
        assert "expiration" not in card
        assert "exp" not in card


if __name__ == "__main__":
    test_account_lookup_masks_pii()
    print("ok")
