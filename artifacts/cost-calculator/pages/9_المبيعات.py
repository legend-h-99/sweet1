import streamlit as st
import sys
import os
import datetime
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from auth import require_auth, show_sidebar_user, RTL_CSS, page_header
from database import (get_customers, add_customer, get_sales, add_sale,
                      get_sale_items, delete_sale, get_inventory)

st.set_page_config(page_title="المبيعات", page_icon="💰", layout="wide")
st.markdown(RTL_CSS, unsafe_allow_html=True)
store_id = require_auth()
show_sidebar_user()

page_header("💰", "المبيعات", "سجّل فواتير البيع وتتبع الإيرادات")

sales = get_sales(store_id)
total_sales = sum(s.get("total", 0) or 0 for s in sales)
discount_total = sum(s.get("discount", 0) or 0 for s in sales)

# ─── Summary Stats ────────────────────────────────────────
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f"""<div class="stat-card">
        <div class="stat-icon">🧾</div>
        <div class="stat-label">عدد الفواتير</div>
        <div class="stat-value blue">{len(sales)}</div>
    </div>""", unsafe_allow_html=True)
with c2:
    st.markdown(f"""<div class="stat-card">
        <div class="stat-icon">💰</div>
        <div class="stat-label">إجمالي المبيعات</div>
        <div class="stat-value green">{total_sales:,.2f}</div>
    </div>""", unsafe_allow_html=True)
with c3:
    st.markdown(f"""<div class="stat-card">
        <div class="stat-icon">🎁</div>
        <div class="stat-label">إجمالي الخصومات</div>
        <div class="stat-value orange">{discount_total:,.2f}</div>
    </div>""", unsafe_allow_html=True)
with c4:
    avg = total_sales / len(sales) if sales else 0
    st.markdown(f"""<div class="stat-card">
        <div class="stat-icon">📊</div>
        <div class="stat-label">متوسط الفاتورة</div>
        <div class="stat-value gold">{avg:,.2f}</div>
    </div>""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)
tab1, tab2, tab3 = st.tabs(["📋 قائمة المبيعات", "➕ إضافة فاتورة بيع", "👥 العملاء"])

# ─── Tab 1: Sales List ────────────────────────────────────
with tab1:
    if not sales:
        st.markdown("""
        <div style="text-align:center; padding:48px 20px; background:white; border-radius:16px; border:1px dashed #e2e8f0;">
            <div style="font-size:3rem;">💰</div>
            <h3 style="color:#64748b;">لا توجد مبيعات بعد</h3>
            <p style="color:#94a3b8;">أضف أول فاتورة بيع من التبويب الثاني</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        col_s, col_d1, col_d2 = st.columns([3, 2, 2])
        with col_s:
            search = st.text_input("🔍 بحث", placeholder="اسم العميل أو رقم الفاتورة")
        with col_d1:
            date_from = st.date_input("من تاريخ", value=None, key="s_from")
        with col_d2:
            date_to = st.date_input("إلى تاريخ", value=None, key="s_to")
        st.markdown('</div>', unsafe_allow_html=True)

        filtered = sales
        if search:
            filtered = [s for s in filtered if search in (s.get("customer_name", "") or "") or
                        search in (s.get("invoice_number", "") or "")]
        if date_from:
            filtered = [s for s in filtered if s.get("sale_date", "") >= str(date_from)]
        if date_to:
            filtered = [s for s in filtered if s.get("sale_date", "") <= str(date_to)]

        total_shown = sum(s.get("total", 0) or 0 for s in filtered)
        st.markdown(f"""
        <div style="background:#d1fae5; border-radius:10px; padding:10px 16px; margin-bottom:12px; border:1px solid #6ee7b7;">
            <strong>{len(filtered)} فاتورة</strong> · إجمالي: <strong>{total_shown:,.2f} ر.س</strong>
        </div>
        """, unsafe_allow_html=True)

        for s in filtered:
            pay_icon = {"نقدي": "💵", "بطاقة": "💳", "تحويل بنكي": "🏦", "آجل": "📋"}.get(s.get("payment_method", ""), "💵")
            with st.expander(f"🧾 {s.get('invoice_number','—')} | {s.get('customer_name','—')} | {s.get('sale_date','')} | {s.get('total',0):,.2f} ر.س | {pay_icon} {s.get('payment_method','نقدي')}"):
                items = get_sale_items(s["id"])
                if items:
                    df = pd.DataFrame(items)[["product_name", "qty", "unit", "unit_price", "total"]]
                    df.columns = ["المنتج", "الكمية", "الوحدة", "سعر الوحدة", "الإجمالي"]
                    st.dataframe(df, use_container_width=True, hide_index=True)
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("المجموع الفرعي", f"{s.get('subtotal', 0):,.2f}")
                c2.metric("الخصم", f"{s.get('discount', 0):,.2f}")
                c3.metric("الضريبة %", f"{s.get('tax_pct', 0):.1f}%")
                c4.metric("الإجمالي", f"{s.get('total', 0):,.2f}")
                if s.get("notes"):
                    st.caption(f"📝 {s['notes']}")
                if st.button("🗑️ حذف الفاتورة", key=f"del_sale_{s['id']}", type="secondary"):
                    delete_sale(s["id"], store_id)
                    st.success("✅ تم الحذف وتحديث المخزن")
                    st.rerun()

# ─── Tab 2: Add Sale ─────────────────────────────────────
with tab2:
    customers = get_customers(store_id)
    inventory = get_inventory(store_id)
    inv_names = [i["product_name"] for i in inventory]
    customer_names = ["-- اختر عميلاً --"] + [c["name"] for c in customers]

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="card-title">📋 بيانات فاتورة البيع</div>', unsafe_allow_html=True)
    with st.form("add_sale_form", clear_on_submit=False):
        col1, col2, col3 = st.columns(3)
        with col1:
            inv_no = st.text_input("رقم الفاتورة", placeholder="SALE-001")
            cust_sel = st.selectbox("العميل", customer_names)
        with col2:
            cust_manual = st.text_input("أو اكتب اسم العميل يدوياً")
            s_date = st.date_input("تاريخ البيع", value=datetime.date.today())
        with col3:
            discount = st.number_input("الخصم (ر.س)", min_value=0.0, value=0.0, step=0.5)
            tax_pct = st.number_input("نسبة الضريبة %", min_value=0.0, max_value=100.0, value=15.0, step=0.5)
            payment = st.selectbox("طريقة الدفع", ["نقدي", "بطاقة", "تحويل بنكي", "آجل"])

        st.markdown("---")
        st.markdown("#### 🛍️ المنتجات المباعة")
        n_items = st.number_input("عدد الأصناف", min_value=1, max_value=20, value=1, step=1)
        items = []

        cols_h = st.columns([3, 2, 2, 2])
        for h, label in zip(cols_h, ["المنتج", "الكمية", "الوحدة", "سعر البيع"]):
            h.markdown(f"**{label}**")

        for i in range(int(n_items)):
            c = st.columns([3, 2, 2, 2])
            with c[0]:
                pname_options = ["-- أدخل يدوياً --"] + inv_names
                sel = st.selectbox(f"المنتج {i+1}", pname_options, key=f"si_sel_{i}", label_visibility="collapsed")
                if sel == "-- أدخل يدوياً --":
                    pname = st.text_input(f"اسم المنتج {i+1}", key=f"si_name_{i}", placeholder="اسم المنتج", label_visibility="collapsed")
                else:
                    pname = sel
            with c[1]:
                qty = st.number_input(f"الكمية {i+1}", min_value=0.0, value=1.0, step=0.1, key=f"si_qty_{i}", label_visibility="collapsed")
            with c[2]:
                unit = st.selectbox(f"الوحدة {i+1}", ["قطعة", "كجم", "جرام", "لتر", "كرتون", "علبة"], key=f"si_unit_{i}", label_visibility="collapsed")
            with c[3]:
                uprice = st.number_input(f"سعر الوحدة {i+1}", min_value=0.0, value=0.0, step=0.1, key=f"si_price_{i}", label_visibility="collapsed")
            if pname and uprice > 0:
                items.append({"product_name": pname, "qty": qty, "unit": unit, "unit_price": uprice})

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

        notes = st.text_area("ملاحظات", height=60)
        submitted = st.form_submit_button("💾 حفظ فاتورة البيع", use_container_width=True, type="primary")
        if submitted:
            if not items:
                st.error("❌ أضف منتجاً واحداً على الأقل مع السعر")
            else:
                final_customer = cust_manual.strip() or (cust_sel if cust_sel != "-- اختر عميلاً --" else "عميل نقدي")
                customer_id = None
                if cust_sel != "-- اختر عميلاً --":
                    cust_obj = next((c for c in customers if c["name"] == cust_sel), None)
                    if cust_obj:
                        customer_id = cust_obj["id"]
                add_sale(store_id, inv_no, customer_id, final_customer,
                         str(s_date), notes, items, discount, tax_pct, payment)
                subtotal = sum(i["qty"] * i["unit_price"] for i in items)
                total = subtotal - discount + (subtotal - discount) * tax_pct / 100
                st.success(f"✅ تم حفظ الفاتورة! الإجمالي: {total:,.2f} ر.س — تم تحديث المخزن تلقائياً 📦")
                st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

# ─── Tab 3: Customers ─────────────────────────────────────
with tab3:
    customers = get_customers(store_id)
    if customers:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        df = pd.DataFrame(customers)[["name", "phone", "email", "address", "notes"]]
        df.columns = ["الاسم", "الهاتف", "البريد", "العنوان", "ملاحظات"]
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.info("لا يوجد عملاء مسجّلون بعد.")

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="card-title">➕ إضافة عميل جديد</div>', unsafe_allow_html=True)
    with st.form("add_customer_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            cname = st.text_input("اسم العميل *")
            cphone = st.text_input("الهاتف")
        with c2:
            cemail = st.text_input("البريد الإلكتروني")
            caddr = st.text_input("العنوان")
        cnotes = st.text_area("ملاحظات", height=60)
        if st.form_submit_button("➕ إضافة العميل", type="primary", use_container_width=True):
            if not cname:
                st.error("اسم العميل مطلوب")
            else:
                add_customer(store_id, cname, cphone, cemail, caddr, cnotes)
                st.success(f"✅ تم إضافة العميل: {cname}")
                st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)
