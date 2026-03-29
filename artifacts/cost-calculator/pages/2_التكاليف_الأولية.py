import streamlit as st
import sys
import os
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from database import (
    init_db, get_products, get_initial_cost_items,
    save_initial_cost_items, get_initial_cost_meta, save_initial_cost_meta
)
from auth import require_auth, show_sidebar_user, RTL_CSS, page_header

init_db()
st.set_page_config(page_title="التكاليف الأولية", page_icon="🧾", layout="wide")
st.markdown(RTL_CSS, unsafe_allow_html=True)
store_id = require_auth()
show_sidebar_user()

page_header("🧾", "التكاليف الأولية", "مكوّنات المنتج وحساب التكلفة الفعلية")

products = get_products(store_id)
if not products:
    st.warning("⚠️ لا توجد منتجات. يرجى إضافة منتجات أولاً من صفحة المنتجات.")
    st.stop()

# ─── Product Selector ─────────────────────────────────────
st.markdown('<div class="card">', unsafe_allow_html=True)
product_names = [p["name"] for p in products]
selected_name = st.selectbox("🔸 اختر المنتج", product_names, key="ic_product")
selected = next(p for p in products if p["name"] == selected_name)
product_id = selected["id"]
pieces = selected["pieces_per_batch"]

col1, col2 = st.columns(2)
with col1:
    st.markdown(f"""
    <div style="background:#fef3c7; border-radius:10px; padding:12px 16px; border:1px solid #fbbf24;">
        <span style="color:#92400e; font-weight:600;">📦 عدد القطع في الدفعة:</span>
        <span style="color:#1e293b; font-weight:800; font-size:1.2rem;"> {pieces} قطعة</span>
    </div>
    """, unsafe_allow_html=True)
st.markdown('</div>', unsafe_allow_html=True)

# ─── Ingredients Table ────────────────────────────────────
existing_items = get_initial_cost_items(product_id)
meta = get_initial_cost_meta(product_id)

if existing_items:
    df_init = pd.DataFrame(existing_items)[["ingredient", "size_grams", "price", "qty_used"]]
    df_init.columns = ["المكوّن", "الحجم (جرام)", "السعر", "الكمية المستخدمة"]
else:
    df_init = pd.DataFrame(columns=["المكوّن", "الحجم (جرام)", "السعر", "الكمية المستخدمة"])

st.markdown('<div class="card">', unsafe_allow_html=True)
st.markdown('<div class="card-title">📝 جدول المكوّنات</div>', unsafe_allow_html=True)
st.caption("المعادلة: تكلفة المكوّن = (السعر ÷ الحجم بالجرام) × الكمية المستخدمة")

edited_df = st.data_editor(
    df_init,
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "المكوّن": st.column_config.TextColumn("المكوّن", required=True, help="مثال: دقيق، سكر، زبدة"),
        "الحجم (جرام)": st.column_config.NumberColumn("الحجم (جرام)", min_value=0.001, format="%.3f", help="حجم العبوة الكاملة"),
        "السعر": st.column_config.NumberColumn("السعر (ر.س)", min_value=0, format="%.3f"),
        "الكمية المستخدمة": st.column_config.NumberColumn("الكمية المستخدمة (جرام)", min_value=0, format="%.3f"),
    },
    key=f"ic_editor_{product_id}"
)

st.markdown("<br>", unsafe_allow_html=True)
col1, col2 = st.columns(2)
with col1:
    equip_pct = st.number_input("⚙️ إهلاك المعدات (%)", min_value=0.0, max_value=100.0,
                                 value=float(meta["equipment_depreciation_pct"]), step=0.5)
with col2:
    other_pct = st.number_input("📋 تكاليف أخرى (%)", min_value=0.0, max_value=100.0,
                                  value=float(meta["other_costs_pct"]), step=0.5)

if st.button("💾 حفظ التكاليف الأولية", use_container_width=True, type="primary"):
    items_to_save = []
    valid = True
    for _, row in edited_df.iterrows():
        ingredient = str(row.get("المكوّن", "")).strip()
        try:
            size_grams = float(row.get("الحجم (جرام)", 0) or 0)
            price = float(row.get("السعر", 0) or 0)
            qty_used = float(row.get("الكمية المستخدمة", 0) or 0)
        except Exception:
            valid = False
            break
        if ingredient and size_grams > 0:
            items_to_save.append({"ingredient": ingredient, "size_grams": size_grams, "price": price, "qty_used": qty_used})

    if not valid:
        st.error("❌ يوجد خطأ في البيانات. يرجى التحقق من الأرقام.")
    else:
        save_initial_cost_items(product_id, items_to_save)
        save_initial_cost_meta(product_id, equip_pct, other_pct)
        st.success("✅ تم حفظ التكاليف الأولية بنجاح")
        st.rerun()

st.markdown('</div>', unsafe_allow_html=True)

# ─── Summary ─────────────────────────────────────────────
saved_items = get_initial_cost_items(product_id)
if saved_items:
    st.markdown("---")
    st.markdown("### 📊 ملخص الحساب")

    total_ingredient_cost = 0.0
    result_rows = []
    for item in saved_items:
        if item["size_grams"] > 0:
            unit_cost = (item["price"] / item["size_grams"]) * item["qty_used"]
        else:
            unit_cost = 0.0
        total_ingredient_cost += unit_cost
        result_rows.append({
            "المكوّن": item["ingredient"],
            "الحجم (جرام)": item["size_grams"],
            "السعر": item["price"],
            "الكمية المستخدمة": item["qty_used"],
            "سعر التكلفة": round(unit_cost, 4)
        })

    saved_meta = get_initial_cost_meta(product_id)
    equip_cost = total_ingredient_cost * (saved_meta["equipment_depreciation_pct"] / 100)
    other_cost = total_ingredient_cost * (saved_meta["other_costs_pct"] / 100)
    total_costs = total_ingredient_cost + equip_cost + other_cost
    unit_cost_per_piece = total_costs / pieces if pieces > 0 else 0

    st.dataframe(pd.DataFrame(result_rows), use_container_width=True, hide_index=True)

    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(f"""<div class="stat-card">
            <div class="stat-icon">🧪</div>
            <div class="stat-label">تكلفة المكوّنات</div>
            <div class="stat-value blue">{total_ingredient_cost:.3f}</div>
        </div>""", unsafe_allow_html=True)
    with c2:
        st.markdown(f"""<div class="stat-card">
            <div class="stat-icon">⚙️</div>
            <div class="stat-label">إهلاك المعدات ({saved_meta['equipment_depreciation_pct']}%)</div>
            <div class="stat-value">{equip_cost:.3f}</div>
        </div>""", unsafe_allow_html=True)
    with c3:
        st.markdown(f"""<div class="stat-card">
            <div class="stat-icon">📋</div>
            <div class="stat-label">تكاليف أخرى ({saved_meta['other_costs_pct']}%)</div>
            <div class="stat-value">{other_cost:.3f}</div>
        </div>""", unsafe_allow_html=True)
    with c4:
        st.markdown(f"""<div class="stat-card">
            <div class="stat-icon">💰</div>
            <div class="stat-label">إجمالي التكاليف</div>
            <div class="stat-value gold">{total_costs:.3f}</div>
        </div>""", unsafe_allow_html=True)

    st.markdown(f"""
    <div style="background:linear-gradient(135deg,#fef3c7,#fffbeb); border-radius:16px; padding:20px;
                border:2px solid #f59e0b; text-align:center; margin-top:16px;">
        <div style="color:#92400e; font-size:0.9rem; margin-bottom:6px;">تكلفة الحبة الواحدة</div>
        <div style="font-size:2rem; font-weight:800; color:#b45309;">
            {total_costs:.3f} ÷ {pieces} = <span style="color:#d97706;">{unit_cost_per_piece:.3f} ر.س</span>
        </div>
    </div>
    """, unsafe_allow_html=True)
else:
    st.info("💡 أدخل المكوّنات وانقر 'حفظ' لرؤية ملخص الحساب.")
