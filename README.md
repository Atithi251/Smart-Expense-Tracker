# Smart Expense Tracker

A personal finance dashboard built using Python, Streamlit, Pandas, Plotly and SQLite.

## Features
- Add and delete expense transactions
- Categories and payment methods
- Persistent local SQLite storage
- Monthly budgets with progress and alerts
- KPIs for total spending, monthly spending, transaction count and average expense
- Category, monthly trend and payment-method charts
- Automatic spending insights
- Date, category and payment-method filters
- Search and CSV export

## Run the project

Requires Python 3.10 or newer.

```bash
pip install -r requirements.txt
streamlit run app.py
```

Open the local URL shown in the terminal, usually http://localhost:8501.

## Data
The SQLite database is created automatically at `data/expenses.db`.
Back up the `data` folder to keep your transaction history.

Currency is displayed in Indian Rupees (₹). This is a local portfolio/learning project and is not connected to bank accounts.

## Structure

```text
smart_expense_tracker/
├── app.py
├── requirements.txt
├── README.md
└── data/
    └── expenses.db  (created on first run)
```
