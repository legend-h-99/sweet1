import streamlit as st
import sys
import os
import datetime
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from auth import require_auth, show_sidebar_user, RTL_CSS, page_header
from database import (get_suppliers, add_supplier, get_purchases, add_purchase,
                      get_purchase_items, delete_purchase)

st.set_page_config(page_title="المشتريات", page_icon="🛒", layout="wide")
st.markdown(RTL_CSS, unsafe_allow_html=True)
store_id = require_auth()
show_sidebar_user()

page_header("🛒", "المشتريات", "سجّل فواتير الموردين واربطها بالمخزن تلقائياً")

purchases = get_purchases(store_id)
total_purchases = sum(p.get("total", 0) or 0 for p in purchases)

# ─── Summary Stats ────────────────────────────────────────
c1, c2, c3 = st.columns(3)
with c1:
    st.markdown(f"""<div class="stat-card">
        <div class="stat-icon">🧾</div>
        <div class="stat-label">عدد الفواتير</div>
        <div class="stat-value blue">{len(purchases)}</div>
    </div>""", unsafe_allow_html=True)
with c2:
    st.markdown(f"""<div class="stat-card">
        <div class="stat-icon">💰</div>
        <div class="stat-label">إجمالي المشتريات</div>
        <div class="stat-value gold">{total_purchases:,.2f}</div>
    </div>""", unsafe_allow_html=True)
with c3:
    avg = total_purchases / len(purchases) if purchases else 0
    st.markdown(f"""<div class="stat-card">
        <div class="stat-icon">📊</div>
        <div class="stat-label">متوسط الفاتورة</div>
        <div class="stat-value">{avg:,.2f}</div>
    </div>""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)
tab1, tab2, tab3 = st.tabs(["📋 قائمة المشتريات", "➕ إضافة فاتورة", "👥 الموردون"])

# ─── Tab 1: Purchases List ───────────────────────────────
with tab1:
    if not purchases:
        st.markdown("""
        <div style="text-align:center; padding:48px 20px; background:white; border-radius:16px; border:1px dashed #e2e8f0;">
            <div style="font-size:3rem;">🛒</div>
            <h3 style="color:#64748b;">لا توجد مشتريات بعد</h3>
            <p style="color:#94a3b8;">أضف فاتورة شراء من تبويب "إضافة فاتورة"</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        col_s, col_d1, col_d2 = st.columns([3, 2, 2])
        with col_s:
            search = st.text_input("🔍 بحث", placeholder="اسم المورد أو رقم الفاتورة")
        with col_d1:
            date_from = st.date_input("من تاريخ", value=None, key="pur_from")
        with col_d2:
            date_to = st.date_input("إلى تاريخ", value=None, key="pur_to")
        st.markdown('</div>', unsafe_allow_html=True)

        filtered = purchases
        if search:
            filtered = [p for p in filtered if search in (p.get("supplier_name", "") or "") or
                        search in (p.get("invoice_number", "") or "")]
        if date_from:
            filtered = [p for p in filtered if p.get("purchase_date", "") >= str(date_from)]
        if date_to:
            filtered = [p for p in filtered if p.get("purchase_date", "") <= str(date_to)]

        total_shown = sum(p.get("total", 0) or 0 for p in filtered)
        st.markdown(f"""
        <div style="background:#fef3c7; border-radius:10px; padding:10px 16px; margin-bottom:12px; border:1px solid #fbbf24;">
            <strong>{len(filtered)} فاتورة</strong> · إجمالي: <strong>{total_shown:,.2f} ر.س</strong>
        </div>
        """, unsafe_allow_html=True)

        for p in filtered:
            inv_label = p.get("invoice_number", "بدون رقم")
            sup_label = p.get("supplier_name", "—")
            date_label = p.get("purchase_date", "")
            total_label = f"{p.get('total', 0):,.2f} ر.س"
            with st.expander(f"🧾 {inv_label} | {sup_label} | {date_label} | {total_label}"):
                items = get_purchase_items(p["id"])
                if items:
                    df = pd.DataFrame(items)[["product_name", "category", "qty", "unit", "unit_price", "total"]]
                    df.columns = ["الصنف", "الفئة", "الكمية", "الوحدة", "سعر الوحدة", "الإجمالي"]
                    st.dataframe(df, use_container_width=True, hide_index=True)
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("المجموع الفرعي", f"{p.get('subtotal', 0):,.2f}")
                c2.metric("الخصم", f"{p.get('discount', 0):,.2f}")
                c3.metric("الضريبة %", f"{p.get('tax_pct', 0):.1f}%")
                c4.metric("الإجمالي", f"{p.get('total', 0):,.2f}")
                if p.get("notes"):
                    st.caption(f"📝 {p['notes']}")
                if st.button("🗑️ حذف الفاتورة", key=f"del_pur_{p['id']}", type="secondary"):
                    delete_purchase(p["id"], store_id)
                    st.success("تم الحذف وتحديث المخزن")
                    st.rerun()

# ─── Tab 2: Add Purchase ─────────────────────────────────
with tab2:
    suppliers = get_suppliers(store_id)
    supplier_names = ["-- اختر مورداً --"] + [s["name"] for s in suppliers]

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="card-title">📋 بيانات الفاتورة</div>', unsafe_allow_html=True)
    with st.form("add_purchase_form", clear_on_submit=False):
        col1, col2, col3 = st.columns(3)
        with col1:
            inv_no = st.text_input("رقم الفاتورة", placeholder="INV-001")
            sup_sel = st.selectbox("المورد", supplier_names)
        with col2:
            sup_manual = st.text_input("أو اكتب اسم المورد يدوياً")
            p_date = st.date_input("تاريخ الفاتورة", value=datetime.date.today())
        with col3:
            discount = st.number_input("الخصم (ر.س)", min_value=0.0, value=0.0, step=0.5)
            tax_pct = st.number_input("نسبة الضريبة %", min_value=0.0, max_value=100.0, value=15.0, step=0.5)

        st.markdown("---")
        st.markdown("#### 📦 بنود الفاتورة")
        n_items = st.number_input("عدد الأصناف", min_value=1, max_value=20, value=1, step=1)
        items = []

        cols_h = st.columns([3, 2, 2, 2, 2])
        for h, label in zip(cols_h, ["الصنف", "الفئة", "الكمية", "الوحدة", "سعر الوحدة"]):
            h.markdown(f"**{label}**")

        for i in range(int(n_items)):
            c = st.columns([3, 2, 2, 2, 2])
            with c[0]:
                pname = st.text_input(f"الصنف {i+1}", key=f"pi_name_{i}", placeholder="اسم الصنف", label_visibility="collapsed")
            with c[1]:
                cat = st.selectbox(f"الفئة {i+1}", ["مواد خام", "تغليف", "معدات", "أخرى"], key=f"pi_cat_{i}", label_visibility="collapsed")
            with c[2]:
                qty = st.number_input(f"الكمية {i+1}", min_value=0.0, value=1.0, step=0.1, key=f"pi_qty_{i}", label_visibility="collapsed")
            with c[3]:
                unit = st.selectbox(f"الوحدة {i+1}", ["كجم", "جرام", "لتر", "قطعة", "كرتون", "علبة", "رول"], key=f"pi_unit_{i}", label_visibility="collapsed")
            with c[4]:
                uprice = st.number_input(f"سعر الوحدة {i+1}", min_value=0.0, value=0.0, step=0.1, key=f"pi_price_{i}", label_visibility="collapsed")
            if pname and uprice > 0:
                items.append({"product_name": pname, "category": cat, "qty": qty, "unit": unit, "unit_price": uprice})

        if items:
            subtotal = sum(i["qty"] * i["unit_price"] for i in items)
            tax_amount = (subtotal - discount) * tax_pct / 100
            total_preview = subtotal - discount + tax_amount
            st.markdown(f"""
            <div style="background:#ecfdf5; border-radius:10px; padding:12px 16px; border:1px solid #6ee7b7; margin:8px 0;">
                📊 المجموع: <strong>{subtotal:,.2f}</strong> | خصم: <strong>{discount:,.2f}</strong> |
                ضريبة: <strong>{tax_amount:,.2f}</strong> | <strong>الإجمالي: {total_preview:,.2f} ر.س</strong>
            </div>
            """, unsafe_allow_html=True)

        notes = st.text_area("ملاحظات", height=60, placeholder="أي ملاحظات إضافية...")
        submitted = st.form_submit_button("💾 حفظ فاتورة الشراء", use_container_width=True, type="primary")
        if submitted:
            if not items:
                st.error("❌ أضف بنداً واحداً على الأقل مع اسم الصنف والسعر")
            else:
                final_supplier = sup_manual.strip() or (sup_sel if sup_sel != "-- اختر مورداً --" else "")
                supplier_id = None
                if sup_sel != "-- اختر مورداً --":
                    sup_obj = next((s for s in suppliers if s["name"] == sup_sel), None)
                    if sup_obj:
                        supplier_id = sup_obj["id"]
                add_purchase(store_id, inv_no, supplier_id, final_supplier,
                             str(p_date), notes, items, discount, tax_pct)
                subtotal = sum(i["qty"] * i["unit_price"] for i in items)
                tax_amount = (subtotal - discount) * tax_pct / 100
                total = subtotal - discount + tax_amount
                st.success(f"✅ تم حفظ الفاتورة! الإجمالي: {total:,.2f} ر.س — تم تحديث المخزن تلقائياً 📦")
                st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

# ─── Tab 3: Suppliers ─────────────────────────────────────
with tab3:
    suppliers = get_suppliers(store_id)
    if suppliers:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        df = pd.DataFrame(suppliers)[["name", "phone", "email", "address", "notes"]]
        df.columns = ["الاسم", "الهاتف", "البريد", "العنوان", "ملاحظات"]
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.info("لا يوجد موردون مسجّلون بعد.")

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="card-title">➕ إضافة مورد جديد</div>', unsafe_allow_html=True)
    with st.form("add_supplier_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            sup_name = st.text_input("اسم المورد *")
            sup_phone = st.text_input("الهاتف")
        with c2:
            sup_email = st.text_input("البريد الإلكتروني")
            sup_addr = st.text_input("العنوان")
        sup_notes = st.text_area("ملاحظات", height=60)
        if st.form_submit_button("➕ إضافة المورد", type="primary", use_container_width=True):
            if not sup_name:
                st.error("اسم المورد مطلوب")
            else:
                add_supplier(store_id, sup_name, sup_phone, sup_email, sup_addr, sup_notes)
                st.success(f"✅ تم إضافة المورد: {sup_name}")
                st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)
