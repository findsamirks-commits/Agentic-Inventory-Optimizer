"""Main runner script for the Autonomous Agentic Inventory Optimization System.
Compiles the LangGraph workflow and runs end-to-end execution for SKU-1001
and healthy inventory scenarios.
"""

import json
import sys
from typing import Any, Dict

# Ensure robust standard output encoding across platforms and Windows code pages
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from graph import create_inventory_optimization_graph


def run_inventory_pipeline(sku: str) -> Dict[str, Any]:
    """Execute the compiled LangGraph inventory state machine for a specific SKU."""
    print("\n" + "=" * 70)
    print(f"[START] INITIATING AGENTIC INVENTORY OPTIMIZATION FOR: {sku}")
    print("=" * 70)

    # Compile the LangGraph state machine
    app = create_inventory_optimization_graph()

    initial_state = {
        "sku": sku,
        "audit_trail": [f"Session started for {sku}"],
    }

    # Run the graph
    final_state = app.invoke(initial_state)

    # 1. Print Execution Audit Trail
    print("\n[AUDIT TRAIL] Execution Step Logs:")
    for step in final_state.get("audit_trail", []):
        print(f"  * {step}")

    # 2. Print Summary Decision
    needs_reorder = final_state.get("needs_reorder", False)
    doc = final_state.get("days_of_cover", 0.0)
    effective_stock = final_state.get("effective_stock", 0)

    print("\n" + "-" * 70)
    print(f"[SUMMARY] SKU Analysis: {sku}")
    print(f"  * Effective Available Stock : {effective_stock} units")
    print(f"  * Days of Cover (DoC)       : {doc:.2f} days")
    print(f"  * Reorder Decision          : {'[REORDER TRIGGERED]' if needs_reorder else '[HEALTHY STOCK - NO ACTION]'}")
    print(f"  * Decision Rationale        : {final_state.get('reorder_reason')}")
    print("-" * 70)

    # 3. Print Generated Purchase Order if generated
    po = final_state.get("purchase_order")
    if po:
        print("\n[PURCHASE ORDER] Generated Structured JSON:")
        print(json.dumps(po, indent=2))
    else:
        print("\n[INFO] No Purchase Order generated (Inventory within healthy thresholds).")

    print("=" * 70)
    return final_state


def main():
    target_sku = "SKU-1001"
    if len(sys.argv) > 1:
        target_sku = sys.argv[1]

    # Primary test execution for SKU-1001 (Requested by user)
    run_inventory_pipeline(target_sku)

    # Secondary test execution demonstrating healthy stock conditional routing
    if target_sku == "SKU-1001":
        print("\n\n" + "#" * 70)
        print("RUNNING CONDITIONAL ROUTING VALIDATION TEST ON HEALTHY SKU (SKU-1002)")
        print("#" * 70)
        run_inventory_pipeline("SKU-1002")


if __name__ == "__main__":
    main()
