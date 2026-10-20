# Autonomous Agentic Inventory Optimization (LangGraph)

An autonomous supply chain decision agent built with **LangGraph**, **LangChain**, and **Pydantic** that automates retail replenishment, demand velocity sensing, vendor constraint resolution, and purchase order generation.

---

## 🏛️ System Architecture

```mermaid
flowchart TD
    Start([SKU Input: e.g. SKU-1001]) --> Analyzer[Analyzer Node]
    
    subgraph Analyzer_Step["1. Inventory & Velocity Sensing"]
        Analyzer --> API1["check_inventory(sku)"]
        Analyzer --> API2["get_sales_velocity(sku)"]
        API1 & API2 --> Calc1["Calculate Days of Cover (DoC)"]
        Calc1 --> Gate{"DoC <= Reorder Threshold?"}
    end

    Gate -- No --> EndHealthy([END: Healthy Stock])
    Gate -- Yes --> Procurement[Procurement Node]

    subgraph Procurement_Step["2. Constraint Resolution"]
        Procurement --> API3["get_vendor_terms(sku)"]
        API3 --> Calc2["Compute Net Replenishment Demand"]
        Calc2 --> VendorRules["Enforce MOQ & Case Pack Rounding"]
        VendorRules --> Calc3["Determine Optimal Order Qty"]
    end

    Procurement --> POGen[PO Generator Node]

    subgraph PO_Step["3. Structured PO Generation"]
        POGen --> Pydantic["Pydantic PurchaseOrder Model"]
        Pydantic --> POJSON["Output Validated JSON Purchase Order"]
    end

    POGen --> EndPO([END: PO Drafted])
```

---

## 📁 Project Structure

```text
Agentic-Inventory-Optimizer/
├── requirements.txt      # Project dependencies (langgraph, langchain, pandas, pydantic)
├── tools.py              # Simulated Retail ERP & Supplier API endpoints
├── graph.py              # LangGraph state machine, nodes, and conditional edges
├── main.py               # Compilation and test runner
└── README.md             # Architecture and usage documentation
```

---

## ⚙️ Workflow Breakdown

1. **Analyzer Node ([`graph.py`](graph.py))**:
   - Queries `check_inventory(sku)` to determine effective available stock (`on_hand - reserved + in_transit`).
   - Queries `get_sales_velocity(sku)` to compute daily run rate.
   - Calculates **Days of Cover (DoC)**:
     $$\text{DoC} = \frac{\text{Effective Stock}}{\text{Daily Run Rate}}$$
   - Evaluates against the dynamic reorder point ($\text{Lead Time Buffer} + \text{Safety Stock Days}$).
   - Routes to `procurement` if DoC is deficient, or terminates at `END` if healthy.

2. **Procurement Node ([`graph.py`](graph.py))**:
   - Queries `get_vendor_terms(sku)` for vendor lead times, MOQ, pack sizes, and unit costs.
   - Computes total horizon demand ($\text{Lead Time Demand} + \text{Cycle Stock Demand} + \text{Safety Buffer}$).
   - Derives net unit requirement and strictly enforces:
     - Supplier **Minimum Order Quantity (MOQ)**.
     - **Case Pack Increments** (rounding up to whole cartons/cases).

3. **PO Generator Node ([`graph.py`](graph.py))**:
   - Uses strict Pydantic models (`PurchaseOrder`, `POLineItem`, `VendorSummary`).
   - Computes financials, line totals, and projected post-delivery Days of Cover.
   - Generates a structured JSON payload ready for transmission to ERP/EDI systems.

---

## 🚀 Quickstart

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run Test Execution for SKU-1001
```bash
python main.py
```

### 3. Run for a Custom SKU
```bash
python main.py SKU-1003
```
