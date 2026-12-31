
from unittest.mock import MagicMock, patch

from app.services.admin_dashboard import get_dashboard_overview


def test_dashboard_overview_returns_expected_structure():
    db = MagicMock()

    scalar_values = [
        12,       # total orders
        8,        # customers
        15,       # active products
        4,        # active categories
        12500,    # paid revenue
        3,        # pending orders
        2,        # low stock
    ]

    db.scalar.side_effect = scalar_values
    db.execute.return_value.all.return_value = [
        ("confirmed", 2),
        ("delivered", 10),
    ]
    db.scalars.return_value.all.return_value = []

    result = get_dashboard_overview(db)

    assert result["metrics"]["total_orders"] == 12
    assert result["metrics"]["total_customers"] == 8
    assert result["metrics"]["active_products"] == 15
    assert result["metrics"]["paid_revenue"] == 12500.0
    assert result["metrics"]["low_stock_count"] == 2
    assert result["order_statuses"] == {
        "confirmed": 2,
        "delivered": 10,
    }
    assert result["recent_orders"] == []
