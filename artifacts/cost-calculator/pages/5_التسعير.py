import streamlit as st
import sys
import os
import pandas as pd
import io
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from database import init_db, get_products, get_pricing, save_pricing, get_all_pricing_summary
from auth import require_auth, show_sidebar_user, RTL_CSS, page_header

init_db()
st.set_page_config(page_title="التسعير", page_icon="💵", layout="wide")
st.markdown(RTL_CSS, unsafe_allow_html=True)
store_id = require_auth()
show_sidebar_user()

page_header("💵", "التسعير وحساب الربح", "احسب سعر البيع المثالي لكل منتج")

products = get_products(store_id)
if not products:
    st.warning("⚠️ لا توجد منتجات. يرجى إضافة منتجات أولاً من صفحة المنتجات.")
    st.stop()

tabs = st.tabs(["📝 حساب تسعير منتج", "📊 ملخص كل المنتجات", "📤 تصدير"])

# ─── Tab 1: Product Pricing ───────────────────────────────
with tabs[0]:
    product_names = [p["name"] for p in products]
    selected_name = st.selectbox("🔸 اختر المنتج", product_names, key="pr_product")
    selected = next(p for p in products if p["name"] == selected_name)
    product_id = selected["id"]
    pr = get_pricing(product_id)

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="card-title">📥 مدخلات التسعير</div>', unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        cost_price = st.number_input("🧾 سعر التكلفة (ر.س)", min_value=0.0,
                                      value=float(pr["cost_price"]), format="%.3f",
                                      help="تكلفة الحبة الواحدة من صفحة التكاليف الأولية")
        packaging_cost = st.number_input("🎁 التغليف (ر.س)", min_value=0.0,
                                          value=float(pr["packaging_cost"]), format="%.3f",
                                          help="تكلفة التغليف من صفحة تكاليف التغليف")
    with col2:
        shipping = st.number_input("🚚 الشحن (ر.س)", min_value=0.0,
                                    value=float(pr["shipping"]), format="%.3f")
        monthly_cost = st.number_input("📅 التكاليف الشهرية (ر.س)", min_value=0.0,
                                        value=float(pr["monthly_cost"]), format="%.3f",
                                        help="حصة المنتج من التكاليف الشهرية الثابتة")

    profit_pct = st.slider("📈 نسبة الربح المطلوبة (%)", min_value=0.0, max_value=500.0,
                            value=float(pr["profit_pct"]), step=0.5, format="%.1f%%")
    st.markdown('</div>', unsafe_allow_html=True)

    # ─── Live Calculation ─────────────────────────────────
    total_costs = cost_price + shipping + packaging_cost + monthly_cost
    profit_value = total_costs * (profit_pct / 100)
    selling_price = total_costs + profit_value

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("### 📊 نتائج الحساب الفوري")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(f"""<div class="stat-card">
            <div class="stat-icon">💰</div>
            <div class="stat-label">إجمالي التكاليف</div>
            <div class="stat-value blue">{total_costs:.3f}</div>
        </div>""", unsafe_allow_html=True)
    with c2:
        st.markdown(f"""<div class="stat-card">
            <div class="stat-icon">📈</div>
            <div class="stat-label">نسبة الربح</div>
            <div class="stat-value orange">{profit_pct:.1f}%</div>
        </div>""", unsafe_allow_html=True)
    with c3:
        st.markdown(f"""<div class="stat-card">
            <div class="stat-icon">💎</div>
            <div class="stat-label">قيمة الربح</div>
            <div class="stat-value green">{profit_value:.3f}</div>
        </div>""", unsafe_allow_html=True)
    with c4:
        st.markdown(f"""<div class="stat-card" style="background:linear-gradient(135deg,#fef3c7,#fffbeb); border:2px solid #f59e0b;">
            <div class="stat-icon">🏷️</div>
            <div class="stat-label">سعر البيع المقترح</div>
            <div class="stat-value gold" style="font-size:1.8rem;">{selling_price:.3f}</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("💾 حفظ بيانات التسعير", use_container_width=True, type="primary"):
        save_pricing(product_id, cost_price, shipping, packaging_cost, monthly_cost, profit_pct)
        st.success(f"✅ تم حفظ بيانات تسعير «{selected_name}» — سعر البيع: {selling_price:.3f} ر.س")
        st.rerun()

# ─── Tab 2: Summary ───────────────────────────────────────
with tabs[1]:
    summary = get_all_pricing_summary(store_id)
    if not summary:
        st.info("💡 لا توجد بيانات تسعير بعد. أضف تسعيراً من التبويب الأول.")
    else:
        rows = []
        for item in summary:
            cp = item["cost_price"] or 0
            sh = item["shipping"] or 0
            pk = item["packaging_cost"] or 0
            mc = item["monthly_cost"] or 0
            pp = item["profit_pct"] or 0
            total = cp + sh + pk + mc
            profit_val = total * (pp / 100)
            sell = total + profit_val
            rows.append({
                "اسم المنتج": item["product_name"],
                "سعر التكلفة": round(cp, 3),
                "الشحن": round(sh, 3),
                "التغليف": round(pk, 3),
                "تكاليف شهرية": round(mc, 3),
                "إجمالي التكاليف": round(total, 3),
                "نسبة الربح (%)": round(pp, 1),
                "قيمة الربح": round(profit_val, 3),
                "سعر البيع": round(sell, 3),
            })

        df_summary = pd.DataFrame(rows)

        # Highlight best/worst margin
        best_margin = max(rows, key=lambda x: x["نسبة الربح (%)"])
        st.markdown(f"""
        <div style="background:#d1fae5; border-radius:10px; padding:10px 16px; margin-bottom:12px; border:1px solid #6ee7b7;">
            🏆 أعلى هامش ربح: <strong>{best_margin['اسم المنتج']}</strong> — {best_margin['نسبة الربح (%)']:.1f}%
            | سعر بيع: <strong>{best_margin['سعر البيع']:.3f} ر.س</strong>
        </div>
        """, unsafe_allow_html=True)

        st.dataframe(df_summary, use_container_width=True, hide_index=True)

# ─── Tab 3: Export ────────────────────────────────────────
with tabs[2]:
    summary = get_all_pricing_summary(store_id)
    if not summary:
        st.info("لا توجد بيانات لتصديرها.")
        st.stop()

    rows = []
    for item in summary:
        cp = item["cost_price"] or 0
        sh = item["shipping"] or 0
        pk = item["packaging_cost"] or 0
        mc = item["monthly_cost"] or 0
        pp = item["profit_pct"] or 0
        total = cp + sh + pk + mc
        profit_val = total * (pp / 100)
        sell = total + profit_val
        rows.append({
            "اسم المنتج": item["product_name"],
            "سعر التكلفة": round(cp, 3),
            "الشحن": round(sh, 3),
            "التغليف": round(pk, 3),
            "تكاليف شهرية": round(mc, 3),
            "إجمالي التكاليف": round(total, 3),
            "نسبة الربح (%)": round(pp, 1),
            "قيمة الربح": round(profit_val, 3),
            "سعر البيع": round(sell, 3),
        })

    df_export = pd.DataFrame(rows)
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="card-title">📤 تصدير نتائج التسعير</div>', unsafe_allow_html=True)
    st.dataframe(df_export, use_container_width=True, hide_index=True)

    col1, col2 = st.columns(2)
    with col1:
        csv_data = df_export.to_csv(index=False, encoding="utf-8-sig")
        st.download_button(
            label="⬇️ تنزيل ملف CSV",
            data=csv_data.encode("utf-8-sig"),
            file_name="نتائج_التسعير.csv",
            mime="text/csv",
            use_container_width=True,
            type="primary"
        )
    with col2:
        try:
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
            from reportlab.lib.pagesizes import A4, landscape
            from reportlab.lib import colors
            from reportlab.lib.styles import getSampleStyleSheet
            import arabic_reshaper
            from bidi.algorithm import get_display

            def reshape(text):
                try:
                    return get_display(arabic_reshaper.reshape(str(text)))
                except Exception:
                    return str(text)

            def build_pdf():
                buf = io.BytesIO()
                doc = SimpleDocTemplate(buf, pagesize=landscape(A4),
                                        rightMargin=20, leftMargin=20,
                                        topMargin=30, bottomMargin=20)
                styles = getSampleStyleSheet()
                elements = [Paragraph(reshape("نتائج التسعير"), styles["Title"]), Spacer(1, 12)]
                headers = [reshape(c) for c in df_export.columns.tolist()]
                data = [headers] + [[str(v) for v in row] for row in df_export.values.tolist()]
                col_widths = [120] + [60] * (len(headers) - 1)
                table = Table(data, colWidths=col_widths, repeatRows=1)
                table.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, 0), 9),
                    ("FONTSIZE", (0, 1), (-1, -1), 8),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#fef3c7")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("ROWHEIGHT", (0, 0), (-1, -1), 20),
                ]))
                elements.append(table)
                doc.build(elements)
                buf.seek(0)
                return buf.read()

            pdf_bytes = build_pdf()
            st.download_button(
                label="⬇️ تنزيل ملف PDF",
                data=pdf_bytes,
                file_name="نتائج_التسعير.pdf",
                mime="application/pdf",
                use_container_width=True
            )
        except ImportError:
            st.info("💡 تصدير PDF يتطلب مكتبات إضافية. تصدير CSV متاح.")
    st.markdown('</div>', unsafe_allow_html=True)
