import streamlit as st
import sys
import os
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from auth import require_auth, show_sidebar_user, RTL_CSS, page_header
from database import (get_inventory, add_inventory_item, update_inventory_item,
                      get_inventory_movements)

st.set_page_config(page_title="المخزن", page_icon="📦", layout="wide")
st.markdown(RTL_CSS, unsafe_allow_html=True)
store_id = require_auth()
show_sidebar_user()

page_header("📦", "إدارة المخزن", "تتبع الكميات والحركات وتنبيهات النفاد")

inventory = get_inventory(store_id)

total_items = len(inventory)
low_stock = [i for i in inventory if i["current_stock"] <= i["min_threshold"] and i["min_threshold"] > 0]
total_value = sum(i["current_stock"] * i["cost_per_unit"] for i in inventory)

# ─── Summary ──────────────────────────────────────────────
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f"""<div class="stat-card">
        <div class="stat-icon">📦</div>
        <div class="stat-label">إجمالي الأصناف</div>
        <div class="stat-value blue">{total_items}</div>
    </div>""", unsafe_allow_html=True)
with c2:
    st.markdown(f"""<div class="stat-card">
        <div class="stat-icon">⚠️</div>
        <div class="stat-label">أصناف منخفضة</div>
        <div class="stat-value {'orange' if low_stock else 'green'}">{len(low_stock)}</div>
    </div>""", unsafe_allow_html=True)
with c3:
    st.markdown(f"""<div class="stat-card">
        <div class="stat-icon">💰</div>
        <div class="stat-label">قيمة المخزن</div>
        <div class="stat-value gold">{total_value:,.2f}</div>
    </div>""", unsafe_allow_html=True)
with c4:
    ok_items = total_items - len(low_stock)
    st.markdown(f"""<div class="stat-card">
        <div class="stat-icon">✅</div>
        <div class="stat-label">أصناف كافية</div>
        <div class="stat-value green">{ok_items}</div>
    </div>""", unsafe_allow_html=True)

if low_stock:
    st.markdown("<br>", unsafe_allow_html=True)
    names = "، ".join(i["product_name"] for i in low_stock[:5])
    st.warning(f"⚠️ الأصناف التالية تحتاج إعادة طلب: **{names}**")

st.markdown("<br>", unsafe_allow_html=True)
tab1, tab2, tab3 = st.tabs(["📊 عرض المخزن", "➕ إضافة صنف", "📈 حركات المخزن"])

# ─── Tab 1: Inventory ─────────────────────────────────────
with tab1:
    if not inventory:
        st.markdown("""
        <div style="text-align:center; padding:48px 20px; background:white; border-radius:16px; border:1px dashed #e2e8f0;">
            <div style="font-size:3rem;">📦</div>
            <h3 style="color:#64748b;">المخزن فارغ</h3>
            <p style="color:#94a3b8;">يمكنك إضافة أصناف يدوياً أو عبر تسجيل مشتريات</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        all_cats = ["الكل"] + sorted(list({i["category"] for i in inventory}))
        cat_filter = st.selectbox("🔍 تصفية حسب الفئة", all_cats)
        filtered_inv = [i for i in inventory if cat_filter == "الكل" or i["category"] == cat_filter]

        for item in filtered_inv:
            is_low = item["current_stock"] <= item["min_threshold"] and item["min_threshold"] > 0
            status_emoji = "⚠️" if is_low else "✅"
            status_text = "منخفض" if is_low else "كافٍ"
            color = "#fee2e2" if is_low else "#f0fdf4"
            border = "#ef4444" if is_low else "#10b981"

            with st.expander(f"{status_emoji} {item['product_name']} — {item['current_stock']:.1f} {item['unit']} | {status_text}"):
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("الكمية الحالية", f"{item['current_stock']:.2f} {item['unit']}")
                c2.metric("الحد الأدنى", f"{item['min_threshold']:.2f} {item['unit']}")
                c3.metric("تكلفة الوحدة", f"{item['cost_per_unit']:,.3f}")
                c4.metric("القيمة الإجمالية", f"{item['current_stock']*item['cost_per_unit']:,.2f}")

                with st.form(f"edit_inv_{item['id']}"):
                    ec1, ec2, ec3, ec4 = st.columns(4)
                    with ec1:
                        new_name = st.text_input("اسم الصنف", value=item["product_name"])
                    with ec2:
                        new_cat = st.text_input("الفئة", value=item["category"])
                    with ec3:
                        new_stock = st.number_input("الكمية", value=float(item["current_stock"]), step=0.1)
                        new_unit = st.text_input("الوحدة", value=item["unit"])
                    with ec4:
                        new_min = st.number_input("الحد الأدنى", value=float(item["min_threshold"]), step=0.1)
                        new_cost = st.number_input("تكلفة الوحدة", value=float(item["cost_per_unit"]), step=0.01)
                    if st.form_submit_button("💾 حفظ التعديل", type="primary", use_container_width=True):
                        update_inventory_item(item["id"], new_name, new_cat, new_stock, new_unit, new_min, new_cost)
                        st.success("✅ تم الحفظ!")
                        st.rerun()

# ─── Tab 2: Add Item ──────────────────────────────────────
with tab2:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="card-title">➕ إضافة صنف جديد للمخزن</div>', unsafe_allow_html=True)
    with st.form("add_inv_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            p_name = st.text_input("اسم الصنف *", placeholder="مثال: دقيق")
            category = st.selectbox("الفئة", ["مواد خام", "تغليف", "منتجات", "معدات", "أخرى"])
            current_stock = st.number_input("الكمية الحالية", min_value=0.0, step=0.1)
        with c2:
            unit = st.selectbox("الوحدة", ["كجم", "جرام", "لتر", "قطعة", "كرتون", "علبة", "رول"])
            min_threshold = st.number_input("الحد الأدنى (للتنبيه)", min_value=0.0, step=0.1)
            cost_per_unit = st.number_input("تكلفة الوحدة (ر.س)", min_value=0.0, step=0.01)
        if st.form_submit_button("➕ إضافة الصنف", use_container_width=True, type="primary"):
            if not p_name:
                st.error("اسم الصنف مطلوب")
            else:
                ok, err = add_inventory_item(store_id, p_name, category, current_stock, unit, min_threshold, cost_per_unit)
                if ok:
                    st.success(f"✅ تم إضافة: {p_name}")
                    st.rerun()
                else:
                    st.error(f"❌ {err}")
    st.markdown('</div>', unsafe_allow_html=True)

# ─── Tab 3: Movements ─────────────────────────────────────
with tab3:
    movements = get_inventory_movements(store_id, limit=200)
    if not movements:
        st.info("لا توجد حركات مسجّلة بعد. ستظهر هنا تلقائياً عند تسجيل مشتريات أو مبيعات.")
    else:
        df = pd.DataFrame(movements)
        df["نوع الحركة"] = df["movement_type"].map({"in": "📥 وارد", "out": "📤 صادر"})
        show_df = df[["product_name", "نوع الحركة", "qty", "unit", "notes", "movement_date"]].copy()
        show_df.columns = ["الصنف", "النوع", "الكمية", "الوحدة", "السبب", "التاريخ"]
        st.dataframe(show_df, use_container_width=True, hide_index=True)

        st.markdown("<br>", unsafe_allow_html=True)
        col1, col2 = st.columns(2)
        with col1:
            in_total = df[df["movement_type"] == "in"]["qty"].sum()
            st.markdown(f"""<div class="stat-card">
                <div class="stat-icon">📥</div>
                <div class="stat-label">إجمالي الوارد</div>
                <div class="stat-value green">{in_total:,.2f}</div>
            </div>""", unsafe_allow_html=True)
        with col2:
            out_total = df[df["movement_type"] == "out"]["qty"].sum()
            st.markdown(f"""<div class="stat-card">
                <div class="stat-icon">📤</div>
                <div class="stat-label">إجمالي الصادر</div>
                <div class="stat-value orange">{out_total:,.2f}</div>
            </div>""", unsafe_allow_html=True)
