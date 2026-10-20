"""Mock Retail ERP and Supply Chain API Tools for Inventory Optimization.
Simulates real-world inventory, sales velocity, and vendor contract endpoints.
"""

from typing import Any, Dict


# --- Mock ERP Databases ---
INVENTORY_DATABASE: Dict[str, Dict[str, Any]] = {
    "SKU-1001": {
        "sku": "SKU-1001",
        "product_name": "Wireless Noise-Cancelling Headphones",
        "category": "Electronics",
        "on_hand": 45,
        "reserved": 10,
        "in_transit": 0,
        "safety_stock_days": 7,
        "target_stock_days": 30,
        "warehouse_location": "DC-EAST-01",
    },
    "SKU-1002": {
        "sku": "SKU-1002",
        "product_name": "Ergonomic Mechanical Keyboard",
        "category": "Electronics",
        "on_hand": 320,
        "reserved": 20,
        "in_transit": 50,
        "safety_stock_days": 7,
        "target_stock_days": 30,
        "warehouse_location": "DC-CENTRAL-02",
    },
    "SKU-1003": {
        "sku": "SKU-1003",
        "product_name": "USB-C Dual 4K Docking Station",
        "category": "Electronics",
        "on_hand": 14,
        "reserved": 4,
        "in_transit": 0,
        "safety_stock_days": 10,
        "target_stock_days": 45,
        "warehouse_location": "DC-WEST-01",
    },
}

SALES_VELOCITY_DATABASE: Dict[str, Dict[str, Any]] = {
    "SKU-1001": {
        "sku": "SKU-1001",
        "average_daily_sales": 8.5,
        "lookback_period_days": 30,
        "total_period_sales": 255,
        "trend": "increasing",
        "trend_pct": 14.8,
        "seasonality_factor": 1.15,
    },
    "SKU-1002": {
        "sku": "SKU-1002",
        "average_daily_sales": 3.2,
        "lookback_period_days": 30,
        "total_period_sales": 96,
        "trend": "steady",
        "trend_pct": 1.2,
        "seasonality_factor": 1.0,
    },
    "SKU-1003": {
        "sku": "SKU-1003",
        "average_daily_sales": 2.8,
        "lookback_period_days": 30,
        "total_period_sales": 84,
        "trend": "increasing",
        "trend_pct": 8.5,
        "seasonality_factor": 1.1,
    },
}

VENDOR_TERMS_DATABASE: Dict[str, Dict[str, Any]] = {
    "SKU-1001": {
        "sku": "SKU-1001",
        "vendor_id": "VEND-A901",
        "vendor_name": "AcousticTech Global Ltd.",
        "vendor_email": "orders@acoustictech.com",
        "lead_time_days": 14,
        "moq": 100,  # Minimum Order Quantity
        "case_pack_size": 20,  # Units per case
        "unit_cost": 65.00,
        "currency": "USD",
        "payment_terms": "Net 30",
        "shipping_method": "Expedited Air Freight",
    },
    "SKU-1002": {
        "sku": "SKU-1002",
        "vendor_id": "VEND-K402",
        "vendor_name": "KeyCraft Electronics Corp.",
        "vendor_email": "sales@keycraft.com",
        "lead_time_days": 21,
        "moq": 50,
        "case_pack_size": 10,
        "unit_cost": 45.00,
        "currency": "USD",
        "payment_terms": "Net 45",
        "shipping_method": "Standard Ocean Freight",
    },
    "SKU-1003": {
        "sku": "SKU-1003",
        "vendor_id": "VEND-D108",
        "vendor_name": "Nexus Hub Innovations",
        "vendor_email": "replenishment@nexushub.io",
        "lead_time_days": 10,
        "moq": 40,
        "case_pack_size": 10,
        "unit_cost": 95.00,
        "currency": "USD",
        "payment_terms": "Net 30",
        "shipping_method": "Ground Priority",
    },
}


def check_inventory(sku: str) -> Dict[str, Any]:
    """Retrieve on-hand, reserved, in-transit, and warehouse stock levels for a given SKU.

    Args:
        sku: Unique stock keeping unit identifier.

    Returns:
        Dict containing warehouse inventory positions.
    """
    if sku in INVENTORY_DATABASE:
        return INVENTORY_DATABASE[sku].copy()

    # Generic fallback mock
    return {
        "sku": sku,
        "product_name": f"Generic Product ({sku})",
        "category": "General",
        "on_hand": 50,
        "reserved": 5,
        "in_transit": 0,
        "safety_stock_days": 7,
        "target_stock_days": 30,
        "warehouse_location": "DC-CENTRAL-01",
    }


def get_sales_velocity(sku: str) -> Dict[str, Any]:
    """Retrieve historical daily sales velocity and demand trends for a given SKU.

    Args:
        sku: Unique stock keeping unit identifier.

    Returns:
        Dict containing run rates and demand velocity parameters.
    """
    if sku in SALES_VELOCITY_DATABASE:
        return SALES_VELOCITY_DATABASE[sku].copy()

    # Generic fallback mock
    return {
        "sku": sku,
        "average_daily_sales": 5.0,
        "lookback_period_days": 30,
        "total_period_sales": 150,
        "trend": "steady",
        "trend_pct": 0.0,
        "seasonality_factor": 1.0,
    }


def get_vendor_terms(sku: str) -> Dict[str, Any]:
    """Retrieve vendor contracts, lead times, MOQs, case pack increments, and pricing.

    Args:
        sku: Unique stock keeping unit identifier.

    Returns:
        Dict containing supplier procurement terms.
    """
    if sku in VENDOR_TERMS_DATABASE:
        return VENDOR_TERMS_DATABASE[sku].copy()

    # Generic fallback mock
    return {
        "sku": sku,
        "vendor_id": "VEND-GEN-01",
        "vendor_name": "Standard Supply Partners",
        "vendor_email": "orders@standardsupply.com",
        "lead_time_days": 14,
        "moq": 50,
        "case_pack_size": 10,
        "unit_cost": 25.00,
        "currency": "USD",
        "payment_terms": "Net 30",
        "shipping_method": "Standard Ground",
    }
