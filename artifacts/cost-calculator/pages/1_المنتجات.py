import streamlit as st
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from database import init_db, get_products, add_product, update_product, delete_product
from auth import require_auth, show_sidebar_user, RTL_CSS, page_header

init_db()
st.set_page_config(page_title="المنتجات", page_icon="📦", layout="wide")
st.markdown(RTL_CSS, unsafe_allow_html=True)
store_id = require_auth()
show_sidebar_user()

page_header("📦", "إدارة المنتجات", "أضف وعدّل منتجات متجرك")

products = get_products(store_id)

# ─── Add Product ──────────────────────────────────────────
with st.container():
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="card-title">➕ إضافة منتج جديد</div>', unsafe_allow_html=True)
    col1, col2, col3 = st.columns([3, 2, 1])
    with col1:
        new_name = st.text_input("اسم المنتج", key="new_name", placeholder="مثال: كنافة بالجبن")
    with col2:
        new_pieces = st.number_input("عدد القطع في الدفعة", min_value=1, value=1, key="new_pieces")
    with col3:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("✅ إضافة", use_container_width=True, type="primary"):
            if new_name.strip():
                ok, err = add_product(new_name.strip(), new_pieces, store_id)
                if ok:
                    st.success(f"تم إضافة: {new_name}")
                    st.rerun()
                else:
                    st.error(err)
            else:
                st.warning("يرجى إدخال اسم المنتج")
    st.markdown('</div>', unsafe_allow_html=True)

st.markdown("---")

# ─── Products List ────────────────────────────────────────
if not products:
    st.markdown("""
    <div style="text-align:center; padding:48px 20px; background:white; border-radius:16px; border:1px dashed #e2e8f0;">
        <div style="font-size:3rem; margin-bottom:12px;">📦</div>
        <h3 style="color:#64748b;">لا توجد منتجات بعد</h3>
        <p style="color:#94a3b8;">أضف منتجك الأول من الحقول أعلاه للبدء</p>
    </div>
    """, unsafe_allow_html=True)
else:
    st.markdown(f'<div class="card-title">📋 قائمة المنتجات ({len(products)} منتج)</div>', unsafe_allow_html=True)
    for prod in products:
        with st.expander(f"🔹 {prod['name']}  —  {prod['pieces_per_batch']} قطعة/دفعة"):
            col1, col2, col3, col4 = st.columns([3, 2, 1, 1])
            with col1:
                edit_name = st.text_input("اسم المنتج", value=prod["name"], key=f"edit_name_{prod['id']}")
            with col2:
                edit_pieces = st.number_input("عدد القطع", min_value=1, value=prod["pieces_per_batch"], key=f"edit_pieces_{prod['id']}")
            with col3:
                st.markdown("<br>", unsafe_allow_html=True)
                if st.button("💾 حفظ", key=f"save_{prod['id']}", type="primary"):
                    ok, err = update_product(prod["id"], edit_name.strip(), edit_pieces)
                    if ok:
                        st.success("تم الحفظ")
                        st.rerun()
                    else:
                        st.error(err)
            with col4:
                st.markdown("<br>", unsafe_allow_html=True)
                if st.button("🗑️ حذف", key=f"del_{prod['id']}", type="secondary"):
                    delete_product(prod["id"])
                    st.warning(f"تم حذف: {prod['name']}")
                    st.rerun()
