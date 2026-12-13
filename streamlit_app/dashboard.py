import os

import pandas as pd
import requests
import streamlit as st

API_BASE = os.getenv("API_BASE", "http://127.0.0.1:8000/api/v1")

st.set_page_config(page_title="NEXUS Analytics", layout="wide")
st.title("NEXUS INVENTORY - Admin Analytics")

if "token" not in st.session_state:
    st.session_state.token = None

# ---------- Sidebar: Admin login ----------
with st.sidebar:
    st.header("Admin login")
    if st.session_state.token is None:
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        if st.button("Login"):
            try:
                r = requests.post(f"{API_BASE}/auth/login",
                                  json={"email": email, "password": password}, timeout=10)
            except requests.RequestException:
                st.error("FastAPI server chalu nahi hai")
            else:
                if r.status_code == 200:
                    st.session_state.token = r.json()["access_token"]
                    st.rerun()
                else:
                    st.error(str(r.json().get("detail", "Login failed")))
    else:
        st.success("Logged in")
        if st.button("Logout"):
            st.session_state.token = None
            st.rerun()

if st.session_state.token is None:
    st.info("Sidebar se Admin login karo.")
    st.stop()

# ---------- Dashboard data (FastAPI se) ----------
try:
    r = requests.get(f"{API_BASE}/dashboard",
                     headers={"Authorization": f"Bearer {st.session_state.token}"}, timeout=10)
except requests.RequestException:
    st.error("FastAPI server chalu nahi hai")
    st.stop()

if r.status_code == 401:
    st.session_state.token = None
    st.warning("Token expire ho gaya. Sidebar se dobara login karo.")
    st.stop()
if r.status_code == 403:
    st.error("Ye dashboard sirf Admin ke liye hai.")
    st.stop()
if r.status_code != 200:
    st.error(f"Error {r.status_code}: {r.text}")
    st.stop()

d = r.json()

c1, c2, c3 = st.columns(3)
c1.metric("Products", d["total_products"])
c2.metric("Warehouses", d["total_warehouses"])
c3.metric("Customers", d["total_customers"])
c4, c5, c6 = st.columns(3)
c4.metric("Stock units", d["total_stock_units"])
c5.metric("Bills", d["total_bills"])
c6.metric("Revenue", f"Rs. {float(d['total_revenue']):,.2f}")

st.subheader("Sales - last 7 days")
sales = pd.DataFrame(d["sales_last_7_days"])
sales["revenue"] = sales["revenue"].astype(float)
st.bar_chart(sales.set_index("day")["revenue"])

st.subheader("Low stock")
if d["low_stock"]:
    st.dataframe(pd.DataFrame(d["low_stock"]), use_container_width=True)
else:
    st.success("Koi product low stock mein nahi hai.")

st.subheader("Recent bills")
if d["recent_bills"]:
    st.dataframe(pd.DataFrame(d["recent_bills"]), use_container_width=True)
else:
    st.info("Abhi koi bill nahi bana.")
