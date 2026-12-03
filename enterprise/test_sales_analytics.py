"""Offline and database-backed contract checks for the first vertical slice."""
from datetime import date
import pytest
from enterprise.sales_analytics import sales_monthly
def test_invalid_range():
    with pytest.raises(ValueError):
        sales_monthly(None,1,1,date(2026,1,1),date(2026,1,1))
