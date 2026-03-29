import streamlit as st
import sys
import os
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from database import init_db, get_monthly_costs, save_monthly_costs
from auth import require_auth, show_sidebar_user, RTL_CSS, page_header

init_db()
st.set_page_config(page_title="التكاليف الشهرية", page_icon="📅", layout="wide")
st.markdown(RTL_CSS, unsafe_allow_html=True)
store_id = require_auth()
show_sidebar_user()

page_header("📅", "التكاليف الشهرية الثابتة", "إيجار · كهرباء · رواتب · وغيرها")

st.info("💡 أدخل جميع التكاليف الشهرية الثابتة. يُستخدم مجموعها في حساب سعر التكلفة لكل منتج.")

existing = get_monthly_costs(store_id)

if existing:
    df_init = pd.DataFrame(existing)[["cost_name", "amount"]]
    df_init.columns = ["البند", "المبلغ"]
else:
    df_init = pd.DataFrame([
        {"البند": "إيجار", "المبلغ": 0.0},
        {"البند": "كهرباء", "المبلغ": 0.0},
        {"البند": "رواتب", "المبلغ": 0.0},
    ])

st.markdown('<div class="card">', unsafe_allow_html=True)
st.markdown('<div class="card-title">📝 جدول التكاليف الشهرية</div>', unsafe_allow_html=True)

edited_df = st.data_editor(
    df_init,
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "البند": st.column_config.TextColumn("البند", required=True, help="مثال: إيجار، كهرباء، رواتب"),
        "المبلغ": st.column_config.NumberColumn("المبلغ (ر.س)", min_value=0, format="%.2f"),
    },
    key="monthly_editor"
)

if st.button("💾 حفظ التكاليف الشهرية", use_container_width=True, type="primary"):
    items_to_save = []
    for _, row in edited_df.iterrows():
        name = str(row.get("البند", "")).strip()
        try:
            amount = float(row.get("المبلغ", 0) or 0)
        except Exception:
            amount = 0.0
        if name:
            items_to_save.append({"cost_name": name, "amount": amount})
    save_monthly_costs(items_to_save, store_id)
    st.success("✅ تم حفظ التكاليف الشهرية بنجاح")
    st.rerun()

st.markdown('</div>', unsafe_allow_html=True)

# ─── Summary ─────────────────────────────────────────────
saved = get_monthly_costs(store_id)
if saved:
    total_monthly = sum(item["amount"] for item in saved)
    st.markdown("<br>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-icon">💰</div>
            <div class="stat-label">إجمالي التكاليف الشهرية</div>
            <div class="stat-value gold">{total_monthly:,.2f}</div>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-icon">📊</div>
            <div class="stat-label">عدد البنود</div>
            <div class="stat-value">{len(saved)}</div>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        avg = total_monthly / len(saved) if saved else 0
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-icon">📐</div>
            <div class="stat-label">متوسط البند</div>
            <div class="stat-value">{avg:,.2f}</div>
        </div>
        """, unsafe_allow_html=True)
