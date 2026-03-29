import streamlit as st
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from database import (init_db, get_store, get_dashboard_stats,
                      create_store, create_user, get_user_by_email)
from auth import (RTL_CSS, hash_password, verify_password,
                  login_user, logout_user, is_logged_in,
                  get_current_user, get_current_store_id,
                  show_sidebar_user, page_header)

init_db()

st.set_page_config(
    page_title="متجري | نظام إدارة المتجر",
    page_icon="🏪",
    layout="wide",
    initial_sidebar_state="expanded"
)

EXTRA_CSS = """
<style>
/* ─── Login Screen ───────────────────────────── */
.login-bg {
    background: linear-gradient(160deg, #1e293b 0%, #0f172a 100%);
    min-height: 100vh;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 20px;
}
.login-card {
    background: white;
    border-radius: 24px;
    padding: 40px 36px;
    max-width: 440px;
    width: 100%;
    margin: 0 auto;
    box-shadow: 0 20px 60px rgba(0,0,0,0.3);
}
.app-logo {
    text-align: center;
    margin-bottom: 32px;
}
.app-logo .logo-icon {
    width: 80px; height: 80px;
    background: linear-gradient(135deg, #f59e0b, #d97706);
    border-radius: 20px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 2.5rem;
    margin-bottom: 12px;
    box-shadow: 0 8px 24px rgba(245,158,11,0.4);
}
.app-logo h1 {
    font-size: 1.8rem !important;
    font-weight: 800 !important;
    color: #1e293b !important;
    margin: 0 !important;
}
.app-logo p { color: #64748b !important; margin: 4px 0 0 !important; font-size: 0.9rem; }

/* ─── Dashboard ──────────────────────────────── */
.welcome-banner {
    background: linear-gradient(135deg, #1e293b 0%, #334155 100%);
    border-radius: 20px;
    padding: 24px 28px;
    margin-bottom: 20px;
    color: white;
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 12px;
}
.welcome-banner .store-name {
    font-size: 1.5rem;
    font-weight: 800;
    color: white;
}
.welcome-banner .welcome-sub {
    font-size: 0.9rem;
    color: #94a3b8;
    margin-top: 4px;
}
.welcome-banner .badge {
    background: rgba(245,158,11,0.15);
    border: 1px solid rgba(245,158,11,0.3);
    border-radius: 50px;
    padding: 6px 16px;
    font-size: 0.85rem;
    color: #fbbf24;
    font-weight: 600;
}

.nav-card {
    background: white;
    border-radius: 16px;
    padding: 20px 16px;
    text-align: center;
    border: 1px solid #e2e8f0;
    box-shadow: 0 2px 8px rgba(0,0,0,0.05);
    transition: all 0.25s;
    cursor: pointer;
    height: 100%;
}
.nav-card:hover {
    transform: translateY(-4px);
    box-shadow: 0 8px 24px rgba(0,0,0,0.12);
    border-color: #f59e0b;
}
.nav-card .nav-icon { font-size: 2.4rem; margin-bottom: 10px; }
.nav-card .nav-title { font-size: 1rem; font-weight: 700; color: #1e293b; margin-bottom: 4px; }
.nav-card .nav-desc { font-size: 0.78rem; color: #64748b; }

/* ─── Login page: constrain width ────────────── */
.block-container { max-width: 520px !important; margin: 0 auto !important; }
</style>
"""

LOGIN_PAGE_CSS = """
<style>
/* Override for login page only — tighter max-width */
.block-container { max-width: 520px !important; margin: 0 auto !important; }
</style>
"""


def login_page():
    st.markdown(RTL_CSS + EXTRA_CSS + LOGIN_PAGE_CSS, unsafe_allow_html=True)
    st.markdown("""
    <div class="app-logo">
        <div class="logo-icon">🏪</div>
        <h1>متجري</h1>
        <p>نظام إدارة المتجر المتكامل</p>
    </div>
    """, unsafe_allow_html=True)

    tabs = st.tabs(["🔑 تسجيل الدخول", "🆕 متجر جديد"])

    with tabs[0]:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        with st.form("login_form"):
            st.markdown("#### مرحباً بعودتك 👋")
            email = st.text_input("📧 البريد الإلكتروني", placeholder="example@gmail.com")
            password = st.text_input("🔒 كلمة المرور", type="password")
            submitted = st.form_submit_button("دخول ←", use_container_width=True, type="primary")
            if submitted:
                if not email or not password:
                    st.error("يرجى إدخال البريد الإلكتروني وكلمة المرور")
                else:
                    ok, err = login_user(email.strip(), password)
                    if ok:
                        st.success("✅ مرحباً بك! جاري التحميل...")
                        st.rerun()
                    else:
                        st.error(f"❌ {err}")
        st.markdown("</div>", unsafe_allow_html=True)
        st.markdown("""
        <div style="text-align:center; margin-top:12px; color:#64748b; font-size:0.85rem;">
            <strong>حساب تجريبي:</strong> admin@sweetstore.com / admin123
        </div>
        """, unsafe_allow_html=True)

    with tabs[1]:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        with st.form("register_form"):
            st.markdown("#### أنشئ متجرك الآن 🚀")
            st.info("كل متجر يحصل على بيانات منفصلة ومعزولة تماماً 🔒")
            store_name = st.text_input("🏪 اسم المتجر", placeholder="متجر الحلويات الذهبية")
            full_name = st.text_input("👤 الاسم الكامل", placeholder="محمد أحمد")
            reg_email = st.text_input("📧 البريد الإلكتروني", placeholder="example@gmail.com")
            col1, col2 = st.columns(2)
            with col1:
                reg_pass = st.text_input("🔒 كلمة المرور", type="password", help="6 أحرف على الأقل")
            with col2:
                reg_pass2 = st.text_input("🔒 تأكيد المرور", type="password")
            submitted2 = st.form_submit_button("إنشاء المتجر ←", use_container_width=True, type="primary")
            if submitted2:
                if not all([store_name, full_name, reg_email, reg_pass]):
                    st.error("يرجى تعبئة جميع الحقول")
                elif len(reg_pass) < 6:
                    st.error("كلمة المرور يجب أن تكون 6 أحرف على الأقل")
                elif reg_pass != reg_pass2:
                    st.error("كلمة المرور وتأكيدها غير متطابقتين")
                else:
                    from database import get_user_by_email as _check_email
                    if _check_email(reg_email.strip()):
                        st.error("❌ هذا البريد مسجّل مسبقاً. يرجى تسجيل الدخول.")
                    else:
                        new_store_id = create_store(store_name.strip(), reg_email.strip())
                        ph = hash_password(reg_pass)
                        ok, err = create_user(new_store_id, reg_email.strip(), ph, full_name)
                        if ok:
                            ok2, _ = login_user(reg_email.strip(), reg_pass)
                            if ok2:
                                st.success(f"✅ تم إنشاء متجر «{store_name}» بنجاح!")
                                st.rerun()
                        else:
                            st.error(f"❌ {err}")
        st.markdown("</div>", unsafe_allow_html=True)


def dashboard_page():
    st.markdown(RTL_CSS + EXTRA_CSS, unsafe_allow_html=True)
    show_sidebar_user()

    store_id = get_current_store_id()
    store = get_store(store_id)
    user = get_current_user()
    stats = get_dashboard_stats(store_id)

    logo_path = store.get("logo_path", "")
    store_name = store.get("name", "متجري")
    user_name = user.get("full_name", user.get("email", ""))

    col_logo, col_info = st.columns([1, 5])
    with col_logo:
        if logo_path and os.path.exists(logo_path):
            st.image(logo_path, width=70)
        else:
            st.markdown('<div style="font-size:3rem; text-align:center; background:#f59e0b; border-radius:14px; padding:6px; width:60px; height:60px; display:flex; align-items:center; justify-content:center;">🏪</div>', unsafe_allow_html=True)
    with col_info:
        st.markdown(f"""
        <div class="welcome-banner">
            <div>
                <div class="store-name">🏪 {store_name}</div>
                <div class="welcome-sub">مرحباً، {user_name} — لوحة التحكم الرئيسية</div>
            </div>
            <div class="badge">✅ متصل</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown('<div style="margin-bottom:8px;"></div>', unsafe_allow_html=True)
    c1, c2, c3, c4, c5 = st.columns(5)
    stats_data = [
        (c1, "💰", "إجمالي المبيعات", f"{stats['sales_total']:,.2f} ر.س", "green"),
        (c2, "🛒", "إجمالي المشتريات", f"{stats['purchases_total']:,.2f} ر.س", "blue"),
        (c3, "📈", "صافي الربح", f"{stats['profit']:,.2f} ر.س", "green" if stats['profit'] >= 0 else "red"),
        (c4, "📦", "أصناف المخزن", str(stats['inventory_count']), ""),
        (c5, "⚠️", "أصناف منخفضة", str(stats['low_stock']), "orange" if stats['low_stock'] > 0 else "green"),
    ]
    for col, icon, label, value, cls in stats_data:
        with col:
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-icon">{icon}</div>
                <div class="stat-label">{label}</div>
                <div class="stat-value {cls}">{value}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    st.markdown("### 🗂️ الأقسام الرئيسية")
    nav_pages = [
        ("🧮", "التكاليف الأولية", "احسب تكلفة مكونات منتجاتك", "pages/2_التكاليف_الأولية.py"),
        ("🛒", "المشتريات", "سجّل فواتير الموردين واربطها بالمخزن", "pages/7_المشتريات.py"),
        ("📦", "المخزن", "تتبع مستويات المخزون والحركات", "pages/8_المخزن.py"),
        ("💰", "المبيعات", "سجّل طلبات البيع وتتبع الإيرادات", "pages/9_المبيعات.py"),
        ("🧾", "الفواتير", "أدخل الفواتير يدوياً أو عبر الذكاء الاصطناعي", "pages/10_الفواتير.py"),
        ("⚙️", "إعدادات المتجر", "خصّص اسم متجرك وشعاره وبياناته", "pages/6_إعدادات_المتجر.py"),
    ]
    cols = st.columns(3)
    for i, (icon, title, desc, page_path) in enumerate(nav_pages):
        with cols[i % 3]:
            with st.container(border=True):
                st.markdown(f"""
                <div style="text-align:center; padding:8px 0 4px;">
                    <div style="font-size:2.2rem; margin-bottom:6px;">{icon}</div>
                    <div style="font-weight:700; color:#1e293b; font-size:1rem; margin-bottom:4px;">{title}</div>
                    <div style="font-size:0.78rem; color:#64748b; margin-bottom:10px;">{desc}</div>
                </div>
                """, unsafe_allow_html=True)
                st.page_link(page_path, label=f"فتح {title}", use_container_width=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("---")

    with st.expander("📐 المعادلات المستخدمة في حاسبة التكاليف"):
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("""
**تكلفة المكوّن:**
`(السعر ÷ الحجم بالجرام) × الكمية المستخدمة`

**إجمالي التكاليف الأولية:**
`مجموع المكوّنات + إهلاك المعدات (%) + تكاليف أخرى (%)`

**تكلفة الحبة الواحدة:**
`إجمالي التكاليف الأولية ÷ عدد القطع`
""")
        with col2:
            st.markdown("""
**تكلفة التغليف (لكل مادة):**
`(السعر ÷ الكمية الإجمالية) × الكمية المستخدمة`

**إجمالي تكاليف التسعير:**
`سعر التكلفة + الشحن + التغليف + التكاليف الشهرية`

**سعر البيع المقترح:**
`إجمالي التكاليف × (1 + نسبة الربح%)`
""")

    st.caption("© نظام إدارة المتجر — جميع البيانات محفوظة بأمان")


# ──── Define navigation based on auth state ──────────────
if not is_logged_in():
    pg = st.navigation(
        [st.Page(login_page, title="تسجيل الدخول")],
        position="hidden"
    )
else:
    pg = st.navigation(
        {
            "الرئيسية": [
                st.Page(dashboard_page, title="لوحة التحكم", icon="🏠"),
            ],
            "المنتجات والتكاليف": [
                st.Page("pages/1_المنتجات.py", title="المنتجات", icon="🛍️"),
                st.Page("pages/2_التكاليف_الأولية.py", title="التكاليف الأولية", icon="🧮"),
                st.Page("pages/3_التكاليف_الشهرية.py", title="التكاليف الشهرية", icon="📅"),
                st.Page("pages/4_تكاليف_التغليف.py", title="تكاليف التغليف", icon="📦"),
                st.Page("pages/5_التسعير.py", title="التسعير", icon="💲"),
            ],
            "العمليات": [
                st.Page("pages/7_المشتريات.py", title="المشتريات", icon="🛒"),
                st.Page("pages/8_المخزن.py", title="المخزن", icon="🏭"),
                st.Page("pages/9_المبيعات.py", title="المبيعات", icon="💰"),
                st.Page("pages/10_الفواتير.py", title="الفواتير", icon="🧾"),
            ],
            "الإعدادات": [
                st.Page("pages/6_إعدادات_المتجر.py", title="إعدادات المتجر", icon="⚙️"),
            ],
        }
    )

pg.run()
