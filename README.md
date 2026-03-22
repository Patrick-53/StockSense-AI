# StockSense AI 🤖📦

A B2B SaaS platform that predicts inventory stockouts using advanced time-series forecasting and autonomously drafts Purchase Orders (POs) via an LLM agent.

## 🌟 Features

*   **XGBoost Forecasting:** Ingests sales data and uses Machine Learning to predict exactly when each SKU will run out of stock.
*   **AI Procurement Agent:** Drafts professional, context-aware PO emails using Google Gemini Pro.
*   **Agent Terminal:** Real-time logging of the AI's decision-making process.
*   **Approval Workflow:** Review, edit, or reject drafted POs before sending.
*   **Sent History:** Audit trail of all dispatched purchase orders.
*   **Email Dispatch:** Integrated with Resend API for delivery.

## 🖼️ Dashboard Preview

### 1. Stockout Prediction & Drafting
![Drafting POs](docs/images/dashboard_with_pos.png)

### 2. Sent History & Audit Trail
![History](docs/images/dashboard_history.png)

## 🛠️ Tech Stack

*   **Backend:** Python 3.10+, FastAPI, SQLAlchemy, Pandas, XGBoost.
*   **Frontend:** Next.js 14, Tailwind CSS, Lucide React.
*   **AI:** Google Gemini Pro.
*   **Email:** Resend.

## 🚀 Quick Start

### 1. Setup Environment
Clone the repo and create a `.env` file in the root:

```env
# AI Agent Configuration
GOOGLE_API_KEY=your_gemini_key

# Email Configuration
RESEND_API_KEY=your_resend_key
SENDER_EMAIL=onboarding@resend.dev
```

### 2. Install Dependencies

**Backend:**
```bash
pip install -r requirements.txt
python -m backend.seed  # Seeds the DB with 60 days of demo sales data
```

**Frontend:**
```bash
cd frontend
npm install
cd ..
```

### 3. Run the App

Double-click **`start.bat`** (Windows) or run:

```bash
# Terminal 1
uvicorn backend.main:app --reload

# Terminal 2
cd frontend && npm run dev
```

*   **Frontend:** [http://localhost:3000](http://localhost:3000) (or 3001)
*   **Backend API:** [http://localhost:8000/docs](http://localhost:8000/docs)

## 🎮 Usage Guide

1.  **Analyze:** Click "Run AI Analysis" to trigger the XGBoost model.
2.  **Monitor:** Watch the "Agent Terminal" as it processes history and calculates reorder quantities.
3.  **Review:** Examine the drafted POs in the "Decision Queue".
4.  **Dispatch:** Click "Approve & Dispatch" to send the email.
5.  **Audit:** Switch to the "Sent History" tab to see previously sent orders.
