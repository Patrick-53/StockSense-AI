# Master Project Specification: Agentic Inventory & Procurement System

## 1. System Overview
A B2B SaaS platform that ingests e-commerce sales data, uses machine learning to predict inventory stockouts, and utilizes an LLM to autonomously draft and queue Purchase Orders (POs) and supplier emails for human approval.

## 2. Technology Stack
* **Backend API:** Python 3.10+, FastAPI (high performance, async).
* **Database:** PostgreSQL (accessed via SQLAlchemy ORM).
* **Machine Learning (The Brain):** `pandas`, `xgboost` or `prophet` (for time-series forecasting).
* **Agentic Layer (The Hands):** `openai` or `google-generativeai` SDK (using Structured JSON Outputs).
* **Email Dispatch:** `resend` Python SDK.
* **Frontend (UI):** Next.js (React), Tailwind CSS, Axios for API calls.

---

## 3. Database Schema (PostgreSQL)
The CLI must build SQLAlchemy models for the following tables:

1.  **`users`**: `id`, `company_name`, `email`, `hashed_password`, `created_at`.
2.  **`suppliers`**: `id`, `user_id`, `name`, `contact_email`, `lead_time_days`.
3.  **`products` (SKUs)**: `id`, `user_id`, `supplier_id`, `sku`, `name`, `current_stock`, `unit_cost`, `minimum_order_qty` (MOQ).
4.  **`sales_history`**: `id`, `product_id`, `date`, `units_sold`. (Used to train the ML model).
5.  **`purchase_orders`**: `id`, `product_id`, `status` (Pending Approval, Sent, Fulfilled), `drafted_email_body`, `recommended_qty`, `created_at`.

---

## 4. Backend Architecture (`/backend` directory)
The FastAPI backend must be modularized into the following files:

### `database.py` & `models.py`
* Setup SQLAlchemy engine, session maker, and define the 5 database tables.

### `ml_engine.py` (The Brain)
* **Function:** `predict_stockout(product_id)`
* **Logic:** Fetch the last 365 days of `sales_history` for the product. Calculate the Average Daily Sales velocity.
* **Output:** Return the `predicted_stockout_date` (Current Stock / Daily Velocity) and the `recommended_reorder_qty` (accounting for the supplier's lead time).

### `agent.py` (The Hands)
* **Function:** `draft_purchase_order(product_data, prediction_data)`
* **Logic:** Take the output from `ml_engine.py` and the supplier details. Pass them to the LLM with a strict System Prompt to output a JSON object containing `email_subject`, `email_body`, and `po_line_items`.
* **Output:** Save the LLM's JSON output into the `purchase_orders` table with the status `"Pending Approval"`.

### `mailer.py`
* **Function:** `dispatch_approved_po(po_id)`
* **Logic:** Triggered only when the user clicks "Approve" on the frontend. Fetches the drafted email from the DB and sends it via the Resend API. Updates PO status to `"Sent"`.

### `main.py` (API Router)
* `POST /api/upload-sales`: Endpoint to upload CSV data and populate `sales_history`.
* `POST /api/run-predictions`: Triggers the `ml_engine` and `agent` to scan all products and draft necessary POs.
* `GET /api/pending-approvals`: Returns all POs waiting for human review.
* `POST /api/approve-po/{po_id}`: Triggers the `mailer.py` dispatch.

---

## 5. Frontend Architecture (`/frontend` directory)
A clean Next.js dashboard with three primary views:

1.  **`/dashboard`**: High-level metrics. Total products, products at risk of stockout, and total capital tied up in inventory.
2.  **`/inventory`**: A data table listing all SKUs, their current stock, and the ML-predicted stockout date. Includes a "Run AI Analysis" button.
3.  **`/approvals` (The Core Value Prop)**: 
    * A feed of cards showing drafted Purchase Orders.
    * Each card shows: The SKU, the Supplier, the reason ("Predicting stockout in 14 days"), the drafted email text, and the Total Cost.
    * Two big buttons on each card: **"Approve & Send"** (Green) or **"Edit/Reject"** (Red).