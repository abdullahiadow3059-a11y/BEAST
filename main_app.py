import streamlit as st
import pandas as pd
import plotly.express as px
from database import DatabaseManager
from datetime import date, datetime  # Fixed: removed calendar from here
import calendar                      # Fixed: added calendar as separate import
from models import DBExpense, DBUser

# 1. Page Configuration & Theme
st.set_page_config(page_title="Student Tracker Pro", page_icon="💰", layout="wide")

st.markdown("""
    <style>
    .stApp { background-color: #0E1117; color: #FAFAFA; }
    [data-testid="stMetricValue"] { color: #00FFCC !important; font-weight: bold; }
    .stButton>button { background-color: #238636; color: white; width: 100%; border-radius: 6px; border: none; font-weight: 600; }
    section[data-testid="stSidebar"] { background-color: #161B22; border-right: 1px solid #30363D; }
    .stProgress > div > div > div > div { background-color: #58A6FF; }
    </style>
""", unsafe_allow_html=True)

db = DatabaseManager()

# 2. Authentication Logic
if 'user' not in st.session_state:
    st.title("💰 Student Finance Command Center")
    t1, t2 = st.tabs(["🔐 Login", "📝 Register"])
    with t1:
        u = st.text_input("Username")
        p = st.text_input("Password", type="password")
        if st.button("Log In"):
            session = db.Session()
            user = session.query(DBUser).filter_by(username=u, password=p).first()
            if user:
                st.session_state.user = {'id': user.id, 'username': user.username, 'budget_limit': user.budget_limit}
                session.close(); st.rerun()
            session.close(); st.error("Invalid credentials")
    with t2:
        nu, np = st.text_input("New User"), st.text_input("New Pass", type="password")
        if st.button("Register"):
            session = db.Session()
            if session.query(DBUser).filter_by(username=nu).first(): st.error("Username taken")
            else:
                session.add(DBUser(username=nu, password=np)); session.commit()
                st.success("Registered! Switch to Login.")
            session.close()
    st.stop()

user = st.session_state.user

# 3. Sidebar
st.sidebar.title(f"👋 {user['username']}")
if st.sidebar.button("Log Out"):
    del st.session_state.user; st.rerun()

st.sidebar.markdown("---")
budget = st.sidebar.number_input("Monthly Budget ($)", value=float(user['budget_limit']))
if st.sidebar.button("Update Budget"):
    if db.update_user_budget(user['id'], budget):
        st.session_state.user['budget_limit'] = budget; st.sidebar.success("Saved!"); st.rerun()

# 4. Data Processing
session = db.Session()
exps = session.query(DBExpense).filter_by(user_id=user['id']).all()
session.close()

df = pd.DataFrame([{'Amt': e.amount, 'Cat': e.category, 'Date': e.date} for e in exps]) if exps else pd.DataFrame(columns=['Amt', 'Cat', 'Date'])
total_spent = df['Amt'].sum() if not df.empty else 0.0
remaining = budget - total_spent

# Safe-to-Spend Logic
today = date.today()
days_in_month = calendar.monthrange(today.year, today.month)[1]
days_left = max(days_in_month - today.day, 1)
safe_to_spend = max(remaining / days_left, 0)

# 5. UI Tabs
tab_dash, tab_split, tab_goals = st.tabs(["📈 Main Dashboard", "🤝 Shared Bill Splitter", "🎯 Savings Milestones"])

with tab_dash:
    m1, m2, m3 = st.columns(3)
    m1.metric("Total Spent", f"${total_spent:,.2f}", delta=f"${budget} Budget", delta_color="inverse")
    m2.metric("Safe-to-Spend Today", f"${safe_to_spend:,.2f}")
    m3.metric("Remaining Balance", f"${remaining:,.2f}")
    
    st.progress(min(total_spent / budget, 1.0) if budget > 0 else 0)
    
    st.markdown("---")
    col1, col2 = st.columns([1, 2], gap="large")
    with col1:
        st.subheader("➕ Log Expense")
        with st.form("log_form", clear_on_submit=True):
            amt = st.number_input("Amount", min_value=0.01)
            cat = st.selectbox("Category", ["Food", "Bills", "Study", "Social", "Transport", "Health", "Other"])
            if st.form_submit_button("Save"):
                s = db.Session()
                s.add(DBExpense(user_id=user['id'], amount=amt, category=cat, date=today))
                s.commit(); s.close(); st.rerun()

    with col2:
        st.subheader("📊 Category Breakdown")
        if not df.empty:
            fig = px.pie(df, values='Amt', names='Cat', hole=0.5, template="plotly_dark")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No data yet.")

with tab_split:
    st.subheader("🤝 Group Bill Splitter")
    t_bill = st.number_input("Total Bill ($)", min_value=0.0)
    n_ppl = st.number_input("Split Between (People)", min_value=1, step=1)
    if n_ppl > 0:
        st.title(f"Each: ${t_bill/n_ppl:,.2f}")

with tab_goals:
    st.subheader("🎯 Savings Goals")
    g_name = st.text_input("Saving For?", placeholder="e.g. New Laptop")
    g_price = st.number_input("Target Price ($)", min_value=0.0)
    if g_price > 0:
        pct = min(remaining / g_price, 1.0) if remaining > 0 else 0
        st.write(f"**Progress: {pct*100:.1f}%**")
        st.progress(pct)

if not df.empty:
    st.markdown("---")
    st.subheader("📜 History")
    st.dataframe(df.sort_values(by='Date', ascending=False), use_container_width=True, hide_index=True)
