import streamlit as st
import sys
import os
import json
import datetime
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from auth import require_auth, show_sidebar_user, RTL_CSS, page_header
from database import (get_invoices, add_invoice, delete_invoice,
                      add_purchase, add_sale, get_suppliers, get_customers, get_inventory)

st.set_page_config(page_title="الفواتير", page_icon="🧾", layout="wide")
st.markdown(RTL_CSS, unsafe_allow_html=True)
store_id = require_auth()
show_sidebar_user()

page_header("🧾", "الفواتير", "سجّل الفواتير يدوياً أو استخرجها من الصور بالذكاء الاصطناعي")

tab1, tab2, tab3 = st.tabs(["📋 سجل الفواتير", "✍️ إدخال يدوي", "🤖 تحليل صورة فاتورة"])

# ─── Tab 1: Invoice List ──────────────────────────────────
with tab1:
    invoices = get_invoices(store_id)
    if not invoices:
        st.markdown("""
        <div style="text-align:center; padding:48px 20px; background:white; border-radius:16px; border:1px dashed #e2e8f0;">
            <div style="font-size:3rem;">🧾</div>
            <h3 style="color:#64748b;">لا توجد فواتير مسجّلة</h3>
            <p style="color:#94a3b8;">أضف فاتورة يدوياً أو بتحليل صورة بالذكاء الاصطناعي</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        col_f, col_count = st.columns([2, 1])
        with col_f:
            type_filter = st.selectbox("نوع الفاتورة", ["الكل", "شراء", "بيع"])

        filtered = invoices
        if type_filter == "شراء":
            filtered = [i for i in invoices if i["invoice_type"] == "purchase"]
        elif type_filter == "بيع":
            filtered = [i for i in invoices if i["invoice_type"] == "sale"]

        total_shown = sum(i.get("total", 0) or 0 for i in filtered)
        st.markdown(f"""
        <div style="background:#ede9fe; border-radius:10px; padding:10px 16px; margin-bottom:12px; border:1px solid #a78bfa;">
            <strong>{len(filtered)} فاتورة</strong> · إجمالي: <strong>{total_shown:,.2f} ر.س</strong>
        </div>
        """, unsafe_allow_html=True)

        for inv in filtered:
            type_label = "🛒 شراء" if inv["invoice_type"] == "purchase" else "💰 بيع"
            with st.expander(f"{type_label} | {inv.get('invoice_number','—')} | {inv.get('party_name','—')} | {inv.get('invoice_date','')} | {inv.get('total',0):,.2f} ر.س"):
                try:
                    items = json.loads(inv.get("items_json", "[]") or "[]")
                    if items:
                        st.dataframe(pd.DataFrame(items), use_container_width=True, hide_index=True)
                except Exception:
                    pass
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("المجموع الفرعي", f"{inv.get('subtotal',0):,.2f}")
                c2.metric("الخصم", f"{inv.get('discount',0):,.2f}")
                c3.metric("الضريبة %", f"{inv.get('tax_pct',0):.1f}%")
                c4.metric("الإجمالي", f"{inv.get('total',0):,.2f}")
                if inv.get("image_path") and os.path.exists(inv["image_path"]):
                    with st.expander("🖼️ عرض صورة الفاتورة"):
                        st.image(inv["image_path"], use_container_width=True)
                if inv.get("notes"):
                    st.caption(f"📝 {inv['notes']}")
                if st.button("🗑️ حذف", key=f"del_inv_{inv['id']}", type="secondary"):
                    delete_invoice(inv["id"], store_id)
                    st.success("تم الحذف")
                    st.rerun()

# ─── Tab 2: Manual Entry ──────────────────────────────────
with tab2:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="card-title">✍️ إدخال فاتورة يدوياً</div>', unsafe_allow_html=True)

    inv_type = st.radio("نوع الفاتورة", ["شراء", "بيع"], horizontal=True)
    db_type = "purchase" if inv_type == "شراء" else "sale"

    with st.form("manual_invoice_form", clear_on_submit=True):
        col1, col2, col3 = st.columns(3)
        with col1:
            inv_no = st.text_input("رقم الفاتورة", placeholder="INV-001")
            party = st.text_input("اسم المورد/العميل")
        with col2:
            inv_date = st.date_input("التاريخ", value=datetime.date.today())
            discount = st.number_input("الخصم (ر.س)", min_value=0.0, value=0.0, step=0.5)
        with col3:
            tax_pct = st.number_input("نسبة الضريبة %", min_value=0.0, max_value=100.0, value=15.0, step=0.5)
            notes = st.text_input("ملاحظات")

        st.markdown("---")
        st.markdown("#### 📦 البنود")
        n_items = st.number_input("عدد الأصناف", min_value=1, max_value=20, value=1, step=1)
        items = []
        cols_h = st.columns([3, 2, 2, 2])
        for h, label in zip(cols_h, ["الصنف", "الكمية", "الوحدة", "سعر الوحدة"]):
            h.markdown(f"**{label}**")

        for i in range(int(n_items)):
            c = st.columns([3, 2, 2, 2])
            pname = c[0].text_input("الصنف", key=f"mi_n_{i}", placeholder="الصنف", label_visibility="collapsed")
            qty = c[1].number_input("الكمية", min_value=0.0, value=1.0, step=0.1, key=f"mi_q_{i}", label_visibility="collapsed")
            unit = c[2].text_input("الوحدة", key=f"mi_u_{i}", value="قطعة", label_visibility="collapsed")
            uprice = c[3].number_input("سعر الوحدة", min_value=0.0, value=0.0, step=0.1, key=f"mi_p_{i}", label_visibility="collapsed")
            if pname and uprice > 0:
                items.append({"الصنف": pname, "الكمية": qty, "الوحدة": unit, "سعر الوحدة": uprice, "الإجمالي": qty * uprice})

        if items:
            subtotal_p = sum(i["الإجمالي"] for i in items)
            tax_p = (subtotal_p - discount) * tax_pct / 100
            total_p = subtotal_p - discount + tax_p
            st.markdown(f"""
            <div style="background:#ecfdf5; border-radius:10px; padding:12px 16px; border:1px solid #6ee7b7; margin:8px 0;">
                📊 المجموع: <strong>{subtotal_p:,.2f}</strong> | خصم: <strong>{discount:,.2f}</strong> | الإجمالي: <strong>{total_p:,.2f} ر.س</strong>
            </div>
            """, unsafe_allow_html=True)

        also_link = st.checkbox("ربط بسجل المشتريات/المبيعات تلقائياً (يحدّث المخزن) ✅", value=True)
        submitted = st.form_submit_button("💾 حفظ الفاتورة", use_container_width=True, type="primary")
        if submitted:
            if not items:
                st.error("❌ أضف بنداً واحداً على الأقل مع اسم الصنف والسعر")
            else:
                subtotal = sum(i["الإجمالي"] for i in items)
                tax_amount = (subtotal - discount) * tax_pct / 100
                total = subtotal - discount + tax_amount
                linked_id = None
                if also_link and items:
                    raw_items = [{"product_name": i["الصنف"], "category": "عام",
                                  "qty": i["الكمية"], "unit": i["الوحدة"],
                                  "unit_price": i["سعر الوحدة"]} for i in items]
                    if db_type == "purchase":
                        linked_id = add_purchase(store_id, inv_no, None, party,
                                                  str(inv_date), notes, raw_items, discount, tax_pct)
                    else:
                        linked_id = add_sale(store_id, inv_no, None, party,
                                             str(inv_date), notes, raw_items, discount, tax_pct)
                add_invoice(store_id, inv_no, db_type, party, str(inv_date),
                            json.dumps(items, ensure_ascii=False), subtotal, discount, tax_pct, total,
                            None, notes,
                            linked_id if db_type == "purchase" else None,
                            linked_id if db_type == "sale" else None)
                st.success(f"✅ تم حفظ الفاتورة! الإجمالي: {total:,.2f} ر.س" +
                           (" — تم تحديث المخزن تلقائياً 📦" if also_link else ""))
                st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

# ─── Tab 3: OCR ───────────────────────────────────────────
with tab3:
    st.markdown("""
    <div style="background:linear-gradient(135deg,#1e293b,#334155); border-radius:20px; padding:28px;
                text-align:center; margin-bottom:20px; color:white;">
        <div style="font-size:3rem; margin-bottom:12px;">🤖 📷</div>
        <h3 style="color:white; margin:0 0 8px;">حوّل صورة الفاتورة إلى بيانات</h3>
        <p style="color:#94a3b8; margin:0;">ارفع صورة الفاتورة وسيستخرج الذكاء الاصطناعي كل البيانات تلقائياً</p>
    </div>
    """, unsafe_allow_html=True)

    ocr_type = st.radio("نوع الفاتورة", ["شراء", "بيع"], horizontal=True, key="ocr_type")
    uploaded_file = st.file_uploader(
        "📎 ارفع صورة الفاتورة",
        type=["jpg", "jpeg", "png", "webp", "bmp"],
        help="يدعم الفواتير العربية والإنجليزية"
    )

    if uploaded_file:
        col_img, col_result = st.columns([2, 3])
        with col_img:
            st.image(uploaded_file, caption="صورة الفاتورة", use_container_width=True)
        with col_result:
            st.markdown('<div class="card">', unsafe_allow_html=True)
            st.markdown("**الفاتورة جاهزة للتحليل**")
            st.caption(f"الملف: {uploaded_file.name} ({uploaded_file.size // 1024} KB)")
            if st.button("🔍 تحليل الفاتورة بالذكاء الاصطناعي", type="primary", use_container_width=True):
                with st.spinner("جاري تحليل الفاتورة... قد يستغرق بضع ثوانٍ ⏳"):
                    from ocr_utils import extract_invoice_from_image
                    img_bytes = uploaded_file.read()
                    result = extract_invoice_from_image(img_bytes, ocr_type)
                if result["success"]:
                    data = result["data"]
                    st.session_state["ocr_data"] = data
                    st.session_state["ocr_img_bytes"] = img_bytes
                    st.session_state["ocr_filename"] = uploaded_file.name
                    st.success("✅ تم تحليل الفاتورة بنجاح!")
                else:
                    st.error(f"❌ {result.get('error', 'خطأ غير معروف')}")
            st.markdown('</div>', unsafe_allow_html=True)

    if "ocr_data" in st.session_state:
        data = st.session_state["ocr_data"]
        st.markdown("---")
        st.markdown("### ✅ بيانات الفاتورة المستخرجة")
        st.success("راجع البيانات أدناه وعدّلها إذا لزم، ثم احفظ.")

        with st.form("ocr_confirm_form"):
            col1, col2, col3 = st.columns(3)
            with col1:
                inv_no = st.text_input("رقم الفاتورة", value=data.get("invoice_number", ""))
                party = st.text_input("اسم المورد/العميل", value=data.get("party_name", ""))
            with col2:
                try:
                    parsed_date = datetime.date.fromisoformat(data.get("date", str(datetime.date.today())))
                except Exception:
                    parsed_date = datetime.date.today()
                inv_date = st.date_input("التاريخ", value=parsed_date)
                discount = st.number_input("الخصم", value=float(data.get("discount", 0)), step=0.5)
            with col3:
                tax_pct = st.number_input("نسبة الضريبة %", value=float(data.get("tax_pct", 0)), step=0.5)
                notes = st.text_input("ملاحظات", value=data.get("notes", ""))

            st.markdown("#### 📦 بنود الفاتورة (قابلة للتعديل)")
            items_data = data.get("items", [])
            edited_items = []

            if items_data:
                df_items = pd.DataFrame(items_data)
                for col in ["product_name", "qty", "unit", "unit_price", "total"]:
                    if col not in df_items.columns:
                        df_items[col] = ""
                df_items = df_items[["product_name", "qty", "unit", "unit_price", "total"]]
                df_items.columns = ["الصنف", "الكمية", "الوحدة", "سعر الوحدة", "الإجمالي"]
                edited_df = st.data_editor(df_items, use_container_width=True, num_rows="dynamic")
                for _, row in edited_df.iterrows():
                    if row.get("الصنف"):
                        try:
                            q = float(row.get("الكمية", 1) or 1)
                            p = float(row.get("سعر الوحدة", 0) or 0)
                            edited_items.append({
                                "product_name": str(row["الصنف"]),
                                "category": "عام",
                                "qty": q,
                                "unit": str(row.get("الوحدة", "قطعة") or "قطعة"),
                                "unit_price": p,
                            })
                        except Exception:
                            pass
            else:
                st.warning("⚠️ لم يتم استخراج بنود من الفاتورة. يمكنك إضافتها يدوياً.")

            subtotal_calc = sum(i["qty"] * i["unit_price"] for i in edited_items)
            tax_calc = (subtotal_calc - discount) * tax_pct / 100
            total_calc = subtotal_calc - discount + tax_calc

            c1, c2, c3 = st.columns(3)
            c1.metric("المجموع الفرعي", f"{subtotal_calc:,.2f}")
            c2.metric("الخصم + الضريبة", f"{discount:,.2f} / {tax_calc:,.2f}")
            c3.metric("الإجمالي", f"{total_calc:,.2f}")

            also_link2 = st.checkbox("ربط بسجل المشتريات/المبيعات (يحدّث المخزن) ✅", value=True)
            save_col1, save_col2 = st.columns(2)
            with save_col1:
                if st.form_submit_button("💾 حفظ الفاتورة", use_container_width=True, type="primary"):
                    img_bytes = st.session_state.get("ocr_img_bytes", b"")
                    img_path = None
                    if img_bytes:
                        inv_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "invoice_images")
                        os.makedirs(inv_dir, exist_ok=True)
                        fname = st.session_state.get("ocr_filename", "invoice.jpg")
                        img_path = os.path.join(inv_dir, f"{store_id}_{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}_{fname}")
                        with open(img_path, "wb") as f:
                            f.write(img_bytes)
                    linked_id = None
                    db_type = "purchase" if ocr_type == "شراء" else "sale"
                    if also_link2 and edited_items:
                        if db_type == "purchase":
                            linked_id = add_purchase(store_id, inv_no, None, party,
                                                     str(inv_date), notes, edited_items, discount, tax_pct, img_path)
                        else:
                            linked_id = add_sale(store_id, inv_no, None, party,
                                                 str(inv_date), notes, edited_items, discount, tax_pct)
                    items_json = json.dumps([
                        {"الصنف": i["product_name"], "الكمية": i["qty"],
                         "الوحدة": i["unit"], "سعر الوحدة": i["unit_price"],
                         "الإجمالي": i["qty"] * i["unit_price"]}
                        for i in edited_items
                    ], ensure_ascii=False)
                    add_invoice(store_id, inv_no, db_type, party, str(inv_date),
                                items_json, subtotal_calc, discount, tax_pct, total_calc,
                                img_path, notes,
                                linked_id if db_type == "purchase" else None,
                                linked_id if db_type == "sale" else None)
                    del st.session_state["ocr_data"]
                    if "ocr_img_bytes" in st.session_state:
                        del st.session_state["ocr_img_bytes"]
                    st.success(f"✅ تم حفظ الفاتورة! الإجمالي: {total_calc:,.2f} ر.س" +
                               (" — تم تحديث المخزن تلقائياً 📦" if also_link2 else ""))
                    st.rerun()
            with save_col2:
                if st.form_submit_button("❌ إلغاء", use_container_width=True):
                    del st.session_state["ocr_data"]
                    if "ocr_img_bytes" in st.session_state:
                        del st.session_state["ocr_img_bytes"]
                    st.rerun()
