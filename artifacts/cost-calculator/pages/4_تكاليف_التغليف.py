import streamlit as st
import sys
import os
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from database import init_db, get_products, get_packaging_items, save_packaging_items
from auth import require_auth, show_sidebar_user, RTL_CSS, page_header

init_db()
st.set_page_config(page_title="تكاليف التغليف", page_icon="🎁", layout="wide")
st.markdown(RTL_CSS, unsafe_allow_html=True)
store_id = require_auth()
show_sidebar_user()

page_header("🎁", "تكاليف التغليف والتعبئة", "احسب تكلفة مواد التغليف لكل منتج")

products = get_products(store_id)
if not products:
    st.warning("⚠️ لا توجد منتجات. يرجى إضافة منتجات أولاً من صفحة المنتجات.")
    st.stop()

# ─── Product Selector ─────────────────────────────────────
st.markdown('<div class="card">', unsafe_allow_html=True)
product_names = [p["name"] for p in products]
selected_name = st.selectbox("🔸 اختر المنتج", product_names, key="pkg_product")
selected = next(p for p in products if p["name"] == selected_name)
product_id = selected["id"]
st.markdown('</div>', unsafe_allow_html=True)

# ─── Packaging Table ──────────────────────────────────────
existing = get_packaging_items(product_id)

if existing:
    df_init = pd.DataFrame(existing)[["item_name", "total_qty", "price", "qty_used"]]
    df_init.columns = ["مادة التغليف", "الكمية الإجمالية", "السعر", "الكمية المستخدمة"]
else:
    df_init = pd.DataFrame(columns=["مادة التغليف", "الكمية الإجمالية", "السعر", "الكمية المستخدمة"])

st.markdown('<div class="card">', unsafe_allow_html=True)
st.markdown('<div class="card-title">📝 جدول مواد التغليف</div>', unsafe_allow_html=True)
st.caption("المعادلة: تكلفة التغليف = (السعر ÷ الكمية الإجمالية) × الكمية المستخدمة")

edited_df = st.data_editor(
    df_init,
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "مادة التغليف": st.column_config.TextColumn("مادة التغليف", required=True, help="مثال: صندوق، كيس، شريط لاصق"),
        "الكمية الإجمالية": st.column_config.NumberColumn("الكمية الإجمالية", min_value=0.001, format="%.3f", help="عدد القطع أو الوحدات في الكمية المشتراة"),
        "السعر": st.column_config.NumberColumn("السعر (ر.س)", min_value=0, format="%.3f"),
        "الكمية المستخدمة": st.column_config.NumberColumn("الكمية المستخدمة", min_value=0, format="%.3f"),
    },
    key=f"pkg_editor_{product_id}"
)

if st.button("💾 حفظ تكاليف التغليف", use_container_width=True, type="primary"):
    items_to_save = []
    for _, row in edited_df.iterrows():
        name = str(row.get("مادة التغليف", "")).strip()
        try:
            total_qty = float(row.get("الكمية الإجمالية", 0) or 0)
            price = float(row.get("السعر", 0) or 0)
            qty_used = float(row.get("الكمية المستخدمة", 0) or 0)
        except Exception:
            total_qty = price = qty_used = 0.0
        if name and total_qty > 0:
            items_to_save.append({"item_name": name, "total_qty": total_qty, "price": price, "qty_used": qty_used})
    save_packaging_items(product_id, items_to_save)
    st.success("✅ تم حفظ تكاليف التغليف بنجاح")
    st.rerun()

st.markdown('</div>', unsafe_allow_html=True)

# ─── Summary ─────────────────────────────────────────────
saved = get_packaging_items(product_id)
if saved:
    result_rows = []
    total_packaging = 0.0
    for item in saved:
        if item["total_qty"] > 0:
            item_cost = (item["price"] / item["total_qty"]) * item["qty_used"]
        else:
            item_cost = 0.0
        total_packaging += item_cost
        result_rows.append({
            "مادة التغليف": item["item_name"],
            "الكمية الإجمالية": item["total_qty"],
            "السعر": item["price"],
            "الكمية المستخدمة": item["qty_used"],
            "التكلفة (ر.س)": round(item_cost, 4)
        })

    st.markdown("---")
    st.markdown("### 📊 ملخص تكاليف التغليف")
    st.dataframe(pd.DataFrame(result_rows), use_container_width=True, hide_index=True)

    st.markdown(f"""
    <div style="background:linear-gradient(135deg,#fce7f3,#fff1f7); border-radius:16px; padding:20px;
                border:2px solid #f472b6; text-align:center; margin-top:16px;">
        <div style="color:#9d174d; font-size:0.9rem; margin-bottom:6px;">إجمالي تكلفة التغليف</div>
        <div style="font-size:2rem; font-weight:800; color:#be185d;">{total_packaging:.3f} ر.س</div>
    </div>
    """, unsafe_allow_html=True)
    st.caption("💡 انقل هذا الرقم إلى صفحة التسعير في خانة 'التغليف'.")
else:
    st.info("💡 أدخل مواد التغليف وانقر 'حفظ' لرؤية ملخص التكاليف.")
