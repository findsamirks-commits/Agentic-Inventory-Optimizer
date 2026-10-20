"""Autonomous Agentic Inventory Optimization State Machine.
Defines the LangGraph workflow with Analyzer, Procurement, and PO Generator nodes.
"""

from datetime import datetime, timezone
import math
from typing import Any, Dict, List, Optional, TypedDict

from langgraph.graph import END, StateGraph
from pydantic import BaseModel, Field

from tools import check_inventory, get_sales_velocity, get_vendor_terms


# --- Pydantic Schemas for Structured Purchase Order ---
class VendorSummary(BaseModel):
    vendor_id: str
    vendor_name: str
    vendor_email: str
    payment_terms: str
    currency: str = "USD"


class POLineItem(BaseModel):
    sku: str
    product_name: str
    quantity: int
    case_packs: int
    unit_cost: float
    line_total: float


class PurchaseOrder(BaseModel):
    po_number: str
    created_at_utc: str
    status: str = "PENDING_APPROVAL"
    vendor: VendorSummary
    shipping_destination: str
    shipping_method: str
    line_items: List[POLineItem]
    subtotal: float
    currency: str
    current_days_of_cover: float
    projected_days_of_cover_after_receipt: float
    replenishment_justification: str


# --- LangGraph State Definition ---
class InventoryOptimizationState(TypedDict, total=False):
    sku: str
    inventory: Dict[str, Any]
    sales_velocity: Dict[str, Any]
    vendor_terms: Dict[str, Any]
    effective_stock: int
    days_of_cover: float
    reorder_threshold_days: float
    needs_reorder: bool
    reorder_reason: str
    net_requirement: int
    optimal_order_quantity: int
    case_pack_count: int
    purchase_order: Dict[str, Any]
    audit_trail: List[str]


# --- Node 1: Analyzer Node ---
def analyzer_node(state: InventoryOptimizationState) -> Dict[str, Any]:
    """Analyzes live inventory and sales velocity to calculate Days of Cover (DoC).

    Flags whether replenishment is required.
    """
    sku = state["sku"]
    audit_trail = list(state.get("audit_trail", []))

    # 1. Fetch live metrics from simulated ERP APIs
    inv_data = check_inventory(sku)
    sales_data = get_sales_velocity(sku)

    on_hand = inv_data.get("on_hand", 0)
    reserved = inv_data.get("reserved", 0)
    in_transit = inv_data.get("in_transit", 0)
    effective_stock = max(0, on_hand - reserved + in_transit)

    daily_sales = sales_data.get("average_daily_sales", 1.0)
    if daily_sales <= 0:
        daily_sales = 0.01

    # 2. Compute Days of Cover
    days_of_cover = round(effective_stock / daily_sales, 2)

    # 3. Policy threshold: Lead time buffer + safety stock
    safety_stock_days = inv_data.get("safety_stock_days", 7)
    # Estimate standard lead time buffer (14 days default if vendor terms not yet loaded)
    reorder_threshold_days = safety_stock_days + 14

    needs_reorder = days_of_cover <= reorder_threshold_days

    if needs_reorder:
        reason = (
            f"CRITICAL REORDER: Days of cover ({days_of_cover:.1f}d) is below "
            f"reorder threshold ({reorder_threshold_days}d). "
            f"Effective available stock is {effective_stock} units vs daily run rate of {daily_sales:.1f} units/day."
        )
    else:
        reason = (
            f"HEALTHY INVENTORY: Days of cover ({days_of_cover:.1f}d) exceeds "
            f"reorder threshold ({reorder_threshold_days}d). No reorder required."
        )

    log_entry = (
        f"[ANALYZER] {sku} | Effective Stock: {effective_stock} | "
        f"Velocity: {daily_sales}/day | Days of Cover: {days_of_cover}d | Needs Reorder: {needs_reorder}"
    )
    audit_trail.append(log_entry)

    return {
        "inventory": inv_data,
        "sales_velocity": sales_data,
        "effective_stock": effective_stock,
        "days_of_cover": days_of_cover,
        "reorder_threshold_days": reorder_threshold_days,
        "needs_reorder": needs_reorder,
        "reorder_reason": reason,
        "audit_trail": audit_trail,
    }


# --- Node 2: Procurement Node ---
def procurement_node(state: InventoryOptimizationState) -> Dict[str, Any]:
    """Calculates optimal reorder quantity factoring in lead times, safety buffers,

    supplier Minimum Order Quantities (MOQ), and case pack sizes.
    """
    sku = state["sku"]
    audit_trail = list(state.get("audit_trail", []))
    inventory = state.get("inventory", {})
    sales_velocity = state.get("sales_velocity", {})
    effective_stock = state.get("effective_stock", 0)

    # 1. Fetch vendor procurement terms
    vendor_terms = get_vendor_terms(sku)
    lead_time_days = vendor_terms.get("lead_time_days", 14)
    moq = vendor_terms.get("moq", 1)
    case_pack_size = vendor_terms.get("case_pack_size", 1)

    daily_sales = sales_velocity.get("average_daily_sales", 1.0)
    target_stock_days = inventory.get("target_stock_days", 30)
    safety_stock_days = inventory.get("safety_stock_days", 7)

    # 2. Calculate Gross & Net replenishment demand
    # Replenishment cycle covers lead time + target cycle stock + safety buffer
    lead_time_demand = daily_sales * lead_time_days
    cycle_demand = daily_sales * target_stock_days
    safety_stock_demand = daily_sales * safety_stock_days
    total_target_demand = lead_time_demand + cycle_demand + safety_stock_demand

    net_requirement = max(0, int(math.ceil(total_target_demand - effective_stock)))

    # 3. Apply Supplier Constraints: MOQ and Pack Increments
    unconstrained_order_qty = max(net_requirement, moq)
    case_packs = math.ceil(unconstrained_order_qty / case_pack_size)
    optimal_order_quantity = case_packs * case_pack_size

    log_entry = (
        f"[PROCUREMENT] {sku} | Lead Time: {lead_time_days}d | Target Cycle: {target_stock_days}d | "
        f"Net Req: {net_requirement} | MOQ: {moq} | Pack Size: {case_pack_size} | "
        f"Optimal Order: {optimal_order_quantity} units ({case_packs} packs)"
    )
    audit_trail.append(log_entry)

    return {
        "vendor_terms": vendor_terms,
        "net_requirement": net_requirement,
        "optimal_order_quantity": optimal_order_quantity,
        "case_pack_count": case_packs,
        "audit_trail": audit_trail,
    }


# --- Node 3: PO Generator Node ---
def po_generator_node(state: InventoryOptimizationState) -> Dict[str, Any]:
    """Generates a structured, validated JSON Purchase Order using Pydantic."""
    sku = state["sku"]
    audit_trail = list(state.get("audit_trail", []))
    inventory = state.get("inventory", {})
    sales_velocity = state.get("sales_velocity", {})
    vendor_terms = state.get("vendor_terms", {})
    order_qty = state.get("optimal_order_quantity", 0)
    case_packs = state.get("case_pack_count", 0)
    effective_stock = state.get("effective_stock", 0)
    daily_sales = sales_velocity.get("average_daily_sales", 1.0)

    unit_cost = vendor_terms.get("unit_cost", 0.0)
    line_total = round(order_qty * unit_cost, 2)
    po_timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    po_number = f"PO-{sku}-{po_timestamp}"

    # Projected days of cover post receipt
    projected_stock = effective_stock + order_qty
    projected_doc = round(projected_stock / (daily_sales if daily_sales > 0 else 1.0), 2)

    vendor_summary = VendorSummary(
        vendor_id=vendor_terms.get("vendor_id", "UNKNOWN"),
        vendor_name=vendor_terms.get("vendor_name", "Supplier"),
        vendor_email=vendor_terms.get("vendor_email", ""),
        payment_terms=vendor_terms.get("payment_terms", "Net 30"),
        currency=vendor_terms.get("currency", "USD"),
    )

    line_item = POLineItem(
        sku=sku,
        product_name=inventory.get("product_name", sku),
        quantity=order_qty,
        case_packs=case_packs,
        unit_cost=unit_cost,
        line_total=line_total,
    )

    po = PurchaseOrder(
        po_number=po_number,
        created_at_utc=datetime.now(timezone.utc).isoformat(),
        status="PENDING_APPROVAL",
        vendor=vendor_summary,
        shipping_destination=inventory.get("warehouse_location", "Main DC"),
        shipping_method=vendor_terms.get("shipping_method", "Standard Freight"),
        line_items=[line_item],
        subtotal=line_total,
        currency=vendor_terms.get("currency", "USD"),
        current_days_of_cover=state.get("days_of_cover", 0.0),
        projected_days_of_cover_after_receipt=projected_doc,
        replenishment_justification=state.get("reorder_reason", "Automated reorder."),
    )

    log_entry = (
        f"[PO GENERATOR] Generated {po_number} for {order_qty} units "
        f"(${line_total:,.2f}) -> Supplier: {vendor_summary.vendor_name}"
    )
    audit_trail.append(log_entry)

    return {
        "purchase_order": po.model_dump(),
        "audit_trail": audit_trail,
    }


# --- Conditional Routing Function ---
def should_reorder(state: InventoryOptimizationState) -> str:
    """Conditional router: Proceeds to procurement if reorder required, otherwise terminates."""
    if state.get("needs_reorder", False):
        return "procurement"
    return "end"


# --- Graph Construction ---
def create_inventory_optimization_graph():
    """Builds and compiles the LangGraph StateMachine workflow."""
    workflow = StateGraph(InventoryOptimizationState)

    # Add Nodes
    workflow.add_node("analyzer", analyzer_node)
    workflow.add_node("procurement", procurement_node)
    workflow.add_node("po_generator", po_generator_node)

    # Set Entry Point
    workflow.set_entry_point("analyzer")

    # Add Conditional Edges from Analyzer
    workflow.add_conditional_edges(
        "analyzer",
        should_reorder,
        {
            "procurement": "procurement",
            "end": END,
        },
    )

    # Sequential edges for procurement -> PO generation -> END
    workflow.add_edge("procurement", "po_generator")
    workflow.add_edge("po_generator", END)

    return workflow.compile()
