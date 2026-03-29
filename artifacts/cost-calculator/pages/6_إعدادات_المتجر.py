import streamlit as st
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from auth import require_auth, show_sidebar_user, RTL_CSS, page_header
from database import get_store, save_store, save_store_logo

st.set_page_config(page_title="إعدادات المتجر", page_icon="⚙️", layout="wide")
st.markdown(RTL_CSS, unsafe_allow_html=True)
store_id = require_auth()
show_sidebar_user()

page_header("⚙️", "إعدادات المتجر", "بيانات المتجر والشعار والمعلومات")

store = get_store(store_id)

tab1, tab2 = st.tabs(["🏪 بيانات المتجر", "🖼️ شعار المتجر"])

with tab1:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="card-title">📋 المعلومات الأساسية</div>', unsafe_allow_html=True)
    with st.form("store_form"):
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("🏪 اسم المتجر *", value=store.get("name", ""))
            email = st.text_input("📧 البريد الإلكتروني", value=store.get("email", ""))
            phone = st.text_input("📞 رقم الهاتف", value=store.get("phone", ""))
        with col2:
            city = st.text_input("🏙️ المدينة", value=store.get("city", ""))
            address = st.text_area("📍 العنوان", value=store.get("address", ""), height=80)
            tax_number = st.text_input("🧾 الرقم الضريبي", value=store.get("tax_number", ""))

        if st.form_submit_button("💾 حفظ البيانات", use_container_width=True, type="primary"):
            if not name:
                st.error("اسم المتجر مطلوب")
            else:
                save_store(store_id, {
                    "name": name, "email": email, "phone": phone,
                    "address": address, "city": city, "tax_number": tax_number
                })
                st.success("✅ تم حفظ بيانات المتجر بنجاح!")
                st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("### 📊 ملخص بيانات المتجر")
    store = get_store(store_id)
    fields = [
        ("🏪", "اسم المتجر", store.get("name", "-")),
        ("📧", "البريد", store.get("email", "-")),
        ("📞", "الهاتف", store.get("phone", "-")),
        ("🏙️", "المدينة", store.get("city", "-")),
        ("📍", "العنوان", store.get("address", "-")),
        ("🧾", "الرقم الضريبي", store.get("tax_number", "-")),
    ]
    cols = st.columns(3)
    for i, (icon, label, val) in enumerate(fields):
        with cols[i % 3]:
            st.markdown(f"""
            <div style="background:#f8fafc; border-radius:12px; padding:16px; margin:6px 0; border:1px solid #e2e8f0;">
                <div style="color:#64748b; font-size:0.78rem; margin-bottom:4px;">{icon} {label}</div>
                <div style="font-weight:700; color:#1e293b; font-size:0.95rem;">{val or '—'}</div>
            </div>
            """, unsafe_allow_html=True)

with tab2:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="card-title">🖼️ شعار المتجر</div>', unsafe_allow_html=True)
    logo_path = store.get("logo_path", "")

    if logo_path and os.path.exists(logo_path):
        col_img, col_del = st.columns([2, 1])
        with col_img:
            st.image(logo_path, width=180, caption="الشعار الحالي")
        with col_del:
            st.markdown("<br><br><br>", unsafe_allow_html=True)
            if st.button("🗑️ حذف الشعار", type="secondary", use_container_width=True):
                save_store_logo(store_id, None)
                try:
                    os.remove(logo_path)
                except Exception:
                    pass
                st.success("تم حذف الشعار")
                st.rerun()
    else:
        st.markdown("""
        <div style="text-align:center; padding:32px; background:#f8fafc; border-radius:12px; border:2px dashed #e2e8f0; margin-bottom:16px;">
            <div style="font-size:3rem;">🖼️</div>
            <p style="color:#64748b; margin:8px 0 0;">لا يوجد شعار محدد حالياً</p>
        </div>
        """, unsafe_allow_html=True)

    uploaded = st.file_uploader(
        "رفع شعار المتجر",
        type=["png", "jpg", "jpeg", "webp"],
        help="الحجم الموصى به: 200×200 بكسل — PNG أو JPG"
    )
    if uploaded:
        logos_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logos")
        os.makedirs(logos_dir, exist_ok=True)
        ext = uploaded.name.rsplit(".", 1)[-1]
        save_path = os.path.join(logos_dir, f"store_{store_id}_logo.{ext}")
        with open(save_path, "wb") as f:
            f.write(uploaded.read())
        save_store_logo(store_id, save_path)
        st.success("✅ تم رفع الشعار بنجاح!")
        st.image(save_path, width=180)
        st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)
