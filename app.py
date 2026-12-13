import sqlite3
from pathlib import Path
from datetime import date
import pandas as pd
import plotly.express as px
import streamlit as st

DB = Path(__file__).parent / "data" / "expenses.db"
CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Health", "Education", "Travel", "Other"]

st.set_page_config(page_title="Smart Expense Tracker", page_icon="💸", layout="wide")
st.markdown("""<style>
.stApp {background:#f7f8fc}
div[data-testid="stMetric"] {background:white;padding:15px;border-radius:12px;border:1px solid #e8ebf2}
</style>""", unsafe_allow_html=True)

def db():
    DB.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    con.execute("""CREATE TABLE IF NOT EXISTS expenses(
        id INTEGER PRIMARY KEY AUTOINCREMENT, expense_date TEXT NOT NULL,
        title TEXT NOT NULL, category TEXT NOT NULL, amount REAL NOT NULL,
        payment_method TEXT NOT NULL, notes TEXT DEFAULT '')""")
    con.execute("""CREATE TABLE IF NOT EXISTS budgets(
        month TEXT PRIMARY KEY, amount REAL NOT NULL)""")
    con.commit()
    return con

def load_data():
    with db() as con:
        data = pd.read_sql_query("SELECT * FROM expenses ORDER BY expense_date DESC, id DESC", con)
    if not data.empty:
        data["expense_date"] = pd.to_datetime(data["expense_date"])
    return data

def get_budget(month):
    with db() as con:
        row = con.execute("SELECT amount FROM budgets WHERE month=?", (month,)).fetchone()
    return float(row[0]) if row else 0.0

def rupees(n):
    return f"₹{n:,.2f}"

st.title("💸 Smart Expense Tracker")
st.caption("Track spending, manage monthly budgets and understand your financial habits.")

with st.sidebar:
    st.header("➕ Add expense")
    with st.form("add_expense", clear_on_submit=True):
        d = st.date_input("Date", date.today())
        title = st.text_input("Expense name", placeholder="e.g. Lunch")
        category = st.selectbox("Category", CATEGORIES)
        amount = st.number_input("Amount (₹)", min_value=0.0, step=50.0)
        payment = st.selectbox("Payment method", ["UPI", "Cash", "Debit Card", "Credit Card", "Net Banking", "Other"])
        notes = st.text_input("Notes (optional)")
        save = st.form_submit_button("Save expense", use_container_width=True)
        if save:
            if not title.strip() or amount <= 0:
                st.error("Enter an expense name and an amount greater than zero.")
            else:
                with db() as con:
                    con.execute("INSERT INTO expenses(expense_date,title,category,amount,payment_method,notes) VALUES(?,?,?,?,?,?)",
                                (d.isoformat(), title.strip(), category, amount, payment, notes.strip()))
                st.success("Expense saved.")
                st.rerun()

    st.divider()
    st.header("🎯 Monthly budget")
    budget_date = st.date_input("Choose month", date.today().replace(day=1), key="budget_date")
    month_key = budget_date.strftime("%Y-%m")
    budget_value = st.number_input("Budget amount (₹)", min_value=0.0, value=get_budget(month_key), step=500.0)
    if st.button("Save budget", use_container_width=True):
        with db() as con:
            con.execute("INSERT INTO budgets(month,amount) VALUES(?,?) ON CONFLICT(month) DO UPDATE SET amount=excluded.amount",
                        (month_key, budget_value))
        st.success("Budget saved.")
        st.rerun()

data = load_data()
if data.empty:
    st.info("Your tracker is ready. Add your first expense from the sidebar.")
    st.markdown("### Features\n- Expense records with categories and payment methods\n- Monthly budgets and spending alerts\n- Interactive charts and spending insights\n- Search, filter and CSV export")
    st.stop()

st.subheader("Filter transactions")
c1, c2, c3 = st.columns(3)
with c1:
    date_range = st.date_input("Date range", (data.expense_date.min().date(), data.expense_date.max().date()))
with c2:
    cats = st.multiselect("Categories", sorted(data.category.unique()), default=sorted(data.category.unique()))
with c3:
    methods = st.multiselect("Payment methods", sorted(data.payment_method.unique()), default=sorted(data.payment_method.unique()))

if isinstance(date_range, tuple) and len(date_range) == 2:
    start, end = date_range
else:
    start = end = date_range
filtered = data[data.expense_date.dt.date.between(start, end) & data.category.isin(cats) & data.payment_method.isin(methods)].copy()
if filtered.empty:
    st.warning("No transactions match these filters.")
    st.stop()

current_month = date.today().strftime("%Y-%m")
month_data = data[data.expense_date.dt.strftime("%Y-%m") == current_month]
month_spend = month_data.amount.sum()
budget = get_budget(current_month)
total = filtered.amount.sum()
a, b, c, d = st.columns(4)
a.metric("Total spending (filtered)", rupees(total))
b.metric("This month's spending", rupees(month_spend))
c.metric("Transactions", f"{len(filtered):,}")
d.metric("Average expense", rupees(filtered.amount.mean()))

if budget > 0:
    st.subheader("Monthly budget progress")
    st.progress(min(month_spend / budget, 1.0))
    remaining = budget - month_spend
    st.write(f"Budget: **{rupees(budget)}** · Spent: **{rupees(month_spend)}** · " +
             (f"Remaining: **{rupees(remaining)}**" if remaining >= 0 else f"Over budget by: **{rupees(-remaining)}**"))
    if remaining < 0:
        st.warning("You have exceeded your monthly budget.")
    elif month_spend >= budget * .8:
        st.warning("You have used at least 80% of your monthly budget.")
    else:
        st.success("You are within your monthly budget.")
else:
    st.caption("Set a monthly budget in the sidebar to monitor your spending limit.")

left, right = st.columns(2)
with left:
    st.subheader("Spending by category")
    cat = filtered.groupby("category", as_index=False).amount.sum().sort_values("amount", ascending=False)
    fig = px.pie(cat, names="category", values="amount", hole=.55, template="plotly_white")
    fig.update_layout(height=340, margin=dict(l=8,r=8,t=20,b=8))
    st.plotly_chart(fig, use_container_width=True)
with right:
    st.subheader("Monthly spending trend")
    monthly = filtered.set_index("expense_date").resample("MS").amount.sum().reset_index()
    fig = px.bar(monthly, x="expense_date", y="amount", labels={"expense_date":"Month","amount":"Spending (₹)"}, template="plotly_white")
    fig.update_layout(height=340, margin=dict(l=8,r=8,t=20,b=8))
    st.plotly_chart(fig, use_container_width=True)

left, right = st.columns(2)
with left:
    st.subheader("Spending by payment method")
    payments = filtered.groupby("payment_method", as_index=False).amount.sum()
    fig = px.bar(payments, x="payment_method", y="amount", template="plotly_white",
                 labels={"payment_method":"Payment method","amount":"Spending (₹)"})
    fig.update_layout(height=320, margin=dict(l=8,r=8,t=20,b=8))
    st.plotly_chart(fig, use_container_width=True)
with right:
    st.subheader("Smart spending insights")
    biggest_category = cat.iloc[0]
    biggest_expense = filtered.loc[filtered.amount.idxmax()]
    st.markdown(f"- Highest spending category: **{biggest_category.category}** ({rupees(biggest_category.amount)}).")
    st.markdown(f"- Largest transaction: **{biggest_expense.title}** ({rupees(biggest_expense.amount)}).")
    st.markdown(f"- Average transaction: **{rupees(filtered.amount.mean())}**.")
    st.markdown(f"- You recorded **{len(filtered)} transactions** in this selection.")

st.divider()
st.subheader("Transaction history")
query = st.text_input("Search expense, category or notes")
records = filtered.copy()
if query:
    mask = (records.title.str.contains(query, case=False, na=False) |
            records.category.str.contains(query, case=False, na=False) |
            records.notes.str.contains(query, case=False, na=False))
    records = records[mask]
shown = records[["expense_date","title","category","amount","payment_method","notes"]].copy()
shown["expense_date"] = shown.expense_date.dt.strftime("%Y-%m-%d")
shown.columns = ["Date","Expense","Category","Amount (₹)","Payment method","Notes"]
st.dataframe(shown, use_container_width=True, hide_index=True)
st.download_button("⬇️ Export filtered transactions (CSV)", records.to_csv(index=False).encode("utf-8"),
                   "expense_transactions.csv", "text/csv")

with st.expander("Delete a transaction"):
    choices = {f"#{r.id} · {r.title} · {rupees(r.amount)}": int(r.id) for r in records.itertuples()}
    if choices:
        selected = st.selectbox("Select transaction", list(choices))
        if st.button("Delete selected transaction"):
            with db() as con:
                con.execute("DELETE FROM expenses WHERE id=?", (choices[selected],))
            st.success("Transaction deleted.")
            st.rerun()
    else:
        st.caption("No matching transactions to delete.")

st.caption("Data is stored locally in data/expenses.db. Back up the data folder to preserve your records.")
