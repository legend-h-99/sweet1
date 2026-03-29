import bcrypt
import streamlit as st
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from database import get_user_by_email, create_user, get_users_count, get_store, init_db

RTL_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@300;400;500;700;800&display=swap');

:root {
    --primary: #f59e0b;
    --primary-dark: #d97706;
    --primary-light: #fef3c7;
    --secondary: #1e293b;
    --accent: #10b981;
    --danger: #ef4444;
    --warning: #f97316;
    --info: #3b82f6;
    --bg: #f8fafc;
    --surface: #ffffff;
    --border: #e2e8f0;
    --text: #1e293b;
    --text-muted: #64748b;
    --shadow: 0 4px 20px rgba(0,0,0,0.08);
    --shadow-sm: 0 2px 8px rgba(0,0,0,0.06);
    --radius: 16px;
    --radius-sm: 10px;
}

/* Set Tajawal as base font via inheritance — do NOT list div/span explicitly
   so that Streamlit's own Material Icons CSS can override on icon elements */
html, body {
    font-family: 'Tajawal', 'Arial', sans-serif !important;
}
.stApp, .block-container,
h1, h2, h3, h4, h5, h6,
p, label, a, li, td, th, caption,
input, textarea, select,
button:not([data-testid*="Icon"]) {
    font-family: 'Tajawal', 'Arial', sans-serif !important;
}

/* ─── Fix Material Icons font (prevents icon names showing as text) ─── */
/* These elements use ligature-based icon fonts that must not be overridden */
[data-testid="stIconMaterial"],
[data-testid*="Icon"],
.material-symbols-rounded,
.material-symbols-outlined,
.material-symbols-sharp,
.material-symbols-filled,
.material-icons {
    font-family: "Material Symbols Rounded", "Material Icons" !important;
    font-style: normal !important;
    font-weight: normal !important;
    direction: ltr !important;
    text-transform: none !important;
    letter-spacing: normal !important;
    word-wrap: normal !important;
    white-space: nowrap !important;
}

/* Remove broken Material Icon text from layout entirely.
   keyboard_arrow_right/keyboard_double etc. render as literal text due to font issues.
   These icons are purely decorative — hiding them has no functional impact.
   Expanders and nav links remain fully clickable via their parent elements. */
[data-testid="stIconMaterial"] {
    display: none !important;
}

body, .stApp {
    direction: rtl;
    background: var(--bg) !important;
    color: var(--text);
}

.stApp > header { display: none; }

.block-container {
    padding: 1rem 1.5rem 5rem 1.5rem !important;
    max-width: 1200px !important;
    margin: 0 auto;
}

/* ─── Page Header ─────────────────────────────────── */
.page-header {
    background: linear-gradient(135deg, var(--secondary) 0%, #334155 100%);
    color: white;
    border-radius: var(--radius);
    padding: 20px 24px;
    margin-bottom: 20px;
    display: flex;
    align-items: center;
    gap: 12px;
}
.page-header .icon { font-size: 2rem; }
.page-header h1 {
    color: white !important;
    font-size: 1.5rem !important;
    margin: 0 !important;
    font-weight: 700;
}
.page-header p {
    color: #94a3b8 !important;
    margin: 2px 0 0 !important;
    font-size: 0.85rem;
    text-align: right !important;
}

/* ─── Cards ───────────────────────────────────────── */
.card {
    background: var(--surface);
    border-radius: var(--radius);
    padding: 20px;
    border: 1px solid var(--border);
    box-shadow: var(--shadow-sm);
    margin-bottom: 16px;
}
.card-title {
    font-size: 1rem;
    font-weight: 700;
    color: var(--secondary);
    margin-bottom: 16px;
    padding-bottom: 10px;
    border-bottom: 2px solid var(--primary-light);
}

/* ─── Stat Cards ──────────────────────────────────── */
.stat-card {
    background: var(--surface);
    border-radius: var(--radius-sm);
    padding: 16px;
    border: 1px solid var(--border);
    box-shadow: var(--shadow-sm);
    text-align: center;
    transition: transform 0.2s;
}
.stat-card:hover { transform: translateY(-2px); box-shadow: var(--shadow); }
.stat-card .stat-icon { font-size: 1.6rem; margin-bottom: 6px; }
.stat-card .stat-label { font-size: 0.78rem; color: var(--text-muted); margin-bottom: 4px; }
.stat-card .stat-value { font-size: 1.5rem; font-weight: 800; color: var(--secondary); }
.stat-card .stat-value.green { color: #10b981; }
.stat-card .stat-value.red { color: #ef4444; }
.stat-card .stat-value.orange { color: #f97316; }
.stat-card .stat-value.blue { color: #3b82f6; }
.stat-card .stat-value.gold { color: var(--primary-dark); }

/* ─── Buttons ─────────────────────────────────────── */
.stButton > button {
    border-radius: var(--radius-sm) !important;
    font-family: 'Tajawal', Arial !important;
    font-weight: 600 !important;
    transition: all 0.2s !important;
    border: none !important;
}
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, var(--primary) 0%, var(--primary-dark) 100%) !important;
    color: #1e293b !important;
    box-shadow: 0 4px 15px rgba(245,158,11,0.4) !important;
}
.stButton > button[kind="primary"]:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 20px rgba(245,158,11,0.5) !important;
}
.stButton > button[kind="secondary"] {
    background: #f1f5f9 !important;
    color: var(--secondary) !important;
    border: 1px solid var(--border) !important;
}
.stButton > button[kind="secondary"]:hover { background: #e2e8f0 !important; }

/* ─── Form Submit Button ──────────────────────────── */
.stFormSubmitButton > button {
    background: linear-gradient(135deg, var(--primary) 0%, var(--primary-dark) 100%) !important;
    color: #1e293b !important;
    border-radius: var(--radius-sm) !important;
    font-weight: 700 !important;
    font-size: 1rem !important;
    padding: 0.6rem 1.2rem !important;
    box-shadow: 0 4px 15px rgba(245,158,11,0.3) !important;
    border: none !important;
}
.stFormSubmitButton > button:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 20px rgba(245,158,11,0.4) !important;
}

/* ─── Inputs ──────────────────────────────────────── */
.stTextInput > label, .stNumberInput > label,
.stSelectbox > label, .stTextArea > label,
.stDateInput > label, .stFileUploader > label {
    font-weight: 600 !important;
    color: var(--text) !important;
    font-size: 0.9rem !important;
    text-align: right !important;
}
.stTextInput > div > div > input,
.stNumberInput > div > div > input,
.stTextArea textarea {
    border-radius: var(--radius-sm) !important;
    border: 1.5px solid var(--border) !important;
    background: #f8fafc !important;
    font-family: 'Tajawal', Arial !important;
    text-align: right !important;
    direction: rtl !important;
}
.stTextInput > div > div > input:focus,
.stNumberInput > div > div > input:focus,
.stTextArea textarea:focus {
    border-color: var(--primary) !important;
    box-shadow: 0 0 0 3px rgba(245,158,11,0.15) !important;
}

/* ─── Selectbox ───────────────────────────────────── */
.stSelectbox > div > div {
    border-radius: var(--radius-sm) !important;
    border: 1.5px solid var(--border) !important;
    background: #f8fafc !important;
    direction: rtl !important;
}
.stSelectbox > div > div:focus-within { border-color: var(--primary) !important; }

/* ─── Tabs ────────────────────────────────────────── */
.stTabs [data-baseweb="tab-list"] {
    background: #f1f5f9;
    border-radius: var(--radius-sm);
    padding: 4px;
    gap: 4px;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 8px !important;
    font-weight: 600 !important;
    font-family: 'Tajawal', Arial !important;
    color: var(--text-muted) !important;
    background: transparent !important;
    padding: 8px 16px !important;
}
.stTabs [aria-selected="true"] {
    background: var(--surface) !important;
    color: var(--primary-dark) !important;
    box-shadow: var(--shadow-sm) !important;
}

/* ─── Expander ────────────────────────────────────── */
.stExpander {
    border-radius: var(--radius-sm) !important;
    border: 1px solid var(--border) !important;
    margin-bottom: 8px !important;
    overflow: hidden;
}
.stExpander > details > summary {
    background: var(--surface) !important;
    padding: 12px 16px !important;
    font-weight: 600 !important;
    font-family: 'Tajawal', Arial !important;
}
.stExpander > details > summary:hover { background: #f8fafc !important; }

/* ─── Metrics ─────────────────────────────────────── */
[data-testid="metric-container"] {
    background: var(--surface);
    border-radius: var(--radius-sm);
    padding: 12px 16px;
    border: 1px solid var(--border);
    box-shadow: var(--shadow-sm);
}
[data-testid="metric-container"] label {
    font-size: 0.8rem !important;
    color: var(--text-muted) !important;
}
[data-testid="metric-container"] [data-testid="stMetricValue"] {
    font-size: 1.4rem !important;
    font-weight: 800 !important;
    color: var(--secondary) !important;
}

/* ─── Alerts ──────────────────────────────────────── */
.stAlert { border-radius: var(--radius-sm) !important; }
.stSuccess { background: #d1fae5 !important; border-right: 4px solid #10b981 !important; border-left: none !important; }
.stError { background: #fee2e2 !important; border-right: 4px solid #ef4444 !important; border-left: none !important; }
.stWarning { background: #fef3c7 !important; border-right: 4px solid #f59e0b !important; border-left: none !important; }
.stInfo { background: #dbeafe !important; border-right: 4px solid #3b82f6 !important; border-left: none !important; }

/* ─── Dataframe ───────────────────────────────────── */
.stDataFrame {
    border-radius: var(--radius-sm) !important;
    border: 1px solid var(--border) !important;
    overflow: hidden;
}
.stDataFrame table { direction: rtl; }

/* ─── Sidebar ─────────────────────────────────────── */
[data-testid="stSidebar"] {
    background: var(--secondary) !important;
    border-left: none !important;
}
[data-testid="stSidebar"] * { color: #e2e8f0 !important; }
[data-testid="stSidebar"] .stMarkdown h1,
[data-testid="stSidebar"] .stMarkdown h2,
[data-testid="stSidebar"] .stMarkdown h3 {
    color: white !important;
}
[data-testid="stSidebar"] hr { border-color: #334155 !important; }
[data-testid="stSidebar"] .stButton > button {
    background: #ef4444 !important;
    color: white !important;
    width: 100%;
}
[data-testid="stSidebarNav"] {
    direction: rtl !important;
}
[data-testid="stSidebarNav"] li a {
    border-radius: 8px !important;
    margin: 2px 0 !important;
    padding: 8px 12px !important;
    font-weight: 600 !important;
}
[data-testid="stSidebarNav"] li a:hover { background: rgba(255,255,255,0.1) !important; }
[data-testid="stSidebarNav"] li[aria-selected="true"] a {
    background: var(--primary) !important;
    color: #1e293b !important;
}

/* ─── Hide Streamlit branding ─────────────────────── */
#MainMenu, footer,
[data-testid="stDecoration"],
[data-testid="stToolbar"] { display: none !important; }

/* Hide full header on desktop only */
@media (min-width: 769px) {
    [data-testid="stHeader"] { display: none !important; }
}

/* On mobile: keep header but shrink it to just the hamburger, placed top-right */
@media (max-width: 768px) {
    [data-testid="stHeader"] {
        position: fixed !important;
        top: 8px !important;
        right: 8px !important;
        left: auto !important;
        width: auto !important;
        height: auto !important;
        background: transparent !important;
        border-bottom: none !important;
        box-shadow: none !important;
        z-index: 99999 !important;
        padding: 0 !important;
    }
    /* Hide everything in the header wrapper except the sidebar toggle button */
    [data-testid="stHeader"] > div { display: contents !important; }
    [data-testid="stHeader"] [data-testid="stToolbar"],
    [data-testid="stHeader"] [data-testid="stDecoration"],
    [data-testid="stHeader"] [data-testid="stStatusWidget"],
    [data-testid="stHeader"] [data-testid="stMainMenuButton"] { display: none !important; }
    /* Style the sidebar hamburger button prominently */
    [data-testid="stHeader"] button,
    [data-testid="stBaseButton-headerNoPadding"] {
        background: var(--primary) !important;
        border-radius: 12px !important;
        padding: 10px !important;
        width: 48px !important;
        height: 48px !important;
        box-shadow: 0 4px 16px rgba(245,158,11,0.55) !important;
        color: #1e293b !important;
        border: none !important;
        cursor: pointer !important;
    }
    [data-testid="stHeader"] button svg,
    [data-testid="stBaseButton-headerNoPadding"] svg {
        width: 24px !important;
        height: 24px !important;
        fill: #1e293b !important;
    }
}

/* ─── Divider ─────────────────────────────────────── */
hr { border-color: var(--border) !important; margin: 16px 0 !important; }

/* ─── Typography ──────────────────────────────────── */
h1, h2, h3 { text-align: right; color: var(--secondary); font-family: 'Tajawal', Arial !important; }
p, span, label { text-align: right; font-family: 'Tajawal', Arial !important; }

/* ─── File Uploader ───────────────────────────────── */
[data-testid="stFileUploader"] {
    border-radius: var(--radius-sm) !important;
    border: 2px dashed var(--border) !important;
    padding: 16px !important;
}

/* ─── Mobile Optimizations ────────────────────────── */
@media (max-width: 768px) {
    .block-container { padding: 0.5rem 0.5rem 5rem !important; }
    .page-header h1 { font-size: 1.2rem !important; }
    .stat-card .stat-value { font-size: 1.2rem; }

    /* ── RTL: نقل زر القائمة من اليسار إلى اليمين ── */
    [data-testid="stSidebarCollapsedControl"] {
        position: fixed !important;
        right: 12px !important;
        left: auto !important;
        top: 12px !important;
        z-index: 99999 !important;
        background: var(--primary) !important;
        border-radius: 14px !important;
        padding: 6px 10px !important;
        box-shadow: 0 4px 16px rgba(245,158,11,0.5) !important;
        min-width: 48px !important;
        min-height: 48px !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
    }
    [data-testid="stSidebarCollapsedControl"] button {
        background: transparent !important;
        border: none !important;
        width: 100% !important;
        height: 100% !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        cursor: pointer !important;
    }
    [data-testid="stSidebarCollapsedControl"] svg {
        fill: #1e293b !important;
        width: 26px !important;
        height: 26px !important;
    }

    /* ── RTL: الشريط الجانبي يفتح من اليمين ── */
    [data-testid="stSidebar"] {
        right: 0 !important;
        left: auto !important;
    }
    [data-testid="stSidebar"] > div:first-child {
        border-left: 1px solid #334155 !important;
        border-right: none !important;
    }
}
</style>
"""


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())


def is_logged_in() -> bool:
    return st.session_state.get("authenticated", False)


def get_current_user():
    return st.session_state.get("current_user", None)


def get_current_store_id() -> int:
    user = get_current_user()
    if user:
        return user.get("store_id", 1)
    return 1


def login_user(email: str, password: str):
    user = get_user_by_email(email)
    if not user:
        return False, "البريد الإلكتروني غير موجود"
    if not verify_password(password, user["password_hash"]):
        return False, "كلمة المرور غير صحيحة"
    st.session_state["authenticated"] = True
    st.session_state["current_user"] = dict(user)
    return True, None


def logout_user():
    for key in ["authenticated", "current_user"]:
        if key in st.session_state:
            del st.session_state[key]


def require_auth():
    """Call at top of each page. Returns store_id if authenticated, else stops."""
    init_db()
    if not is_logged_in():
        st.markdown(RTL_CSS, unsafe_allow_html=True)
        st.markdown("""
        <style>
        [data-testid="stSidebar"],
        [data-testid="stSidebarNav"],
        [data-testid="collapsedControl"],
        [data-testid="stExpandSidebarButton"],
        [data-testid="stSidebarCollapsedControl"],
        section[data-testid="stSidebar"] { display: none !important; }
        </style>
        """, unsafe_allow_html=True)
        st.markdown("""
        <div style="text-align:center; padding: 60px 20px;">
            <div style="font-size:4rem; margin-bottom:16px;">🔒</div>
            <h2 style="color:#1e293b;">يرجى تسجيل الدخول</h2>
            <p style="color:#64748b;">للوصول إلى هذه الصفحة، يجب تسجيل الدخول أولاً</p>
        </div>
        """, unsafe_allow_html=True)
        st.page_link("app.py", label="← تسجيل الدخول")
        st.stop()
    return get_current_store_id()


def page_header(icon: str, title: str, subtitle: str = ""):
    """Render a consistent page header."""
    sub_html = f'<p>{subtitle}</p>' if subtitle else ''
    st.markdown(f"""
    <div class="page-header">
        <div class="icon">{icon}</div>
        <div>
            <h1>{title}</h1>
            {sub_html}
        </div>
    </div>
    """, unsafe_allow_html=True)


def show_sidebar_user():
    """Show user info and logout in sidebar."""
    user = get_current_user()
    store_id = get_current_store_id()
    store = get_store(store_id)

    # زر عائم لفتح القائمة — يظهر فقط على الموبايل في الزاوية اليمنى
    st.markdown("""
    <div id="mob-menu-fab" onclick="
        var tries = [
            '[data-testid=stBaseButton-headerNoPadding]',
            '[data-testid=stSidebarCollapsedControl] button',
            'button[aria-label*=sidebar]',
            'button[aria-label*=Sidebar]',
            '[data-testid=stHeader] button'
        ];
        for(var i=0;i<tries.length;i++){
            var b=document.querySelector(tries[i]);
            if(b){b.click();break;}
        }
    ">
        <svg xmlns='http://www.w3.org/2000/svg' width='26' height='26' viewBox='0 0 24 24' fill='none'
             stroke='#1e293b' stroke-width='2.5' stroke-linecap='round' stroke-linejoin='round'>
          <line x1='3' y1='6' x2='21' y2='6'/><line x1='3' y1='12' x2='21' y2='12'/><line x1='3' y1='18' x2='21' y2='18'/>
        </svg>
    </div>
    <style>
    #mob-menu-fab {
        display: none;
        position: fixed;
        top: 12px;
        right: 12px;
        z-index: 999999;
        background: #f59e0b;
        border-radius: 14px;
        width: 50px;
        height: 50px;
        align-items: center;
        justify-content: center;
        box-shadow: 0 4px 18px rgba(245,158,11,0.55);
        cursor: pointer;
        user-select: none;
    }
    @media (max-width: 768px) {
        #mob-menu-fab { display: flex !important; }
        /* Push page content down so it doesn't sit under the FAB */
        .block-container { padding-top: 72px !important; }
    }
    </style>
    """, unsafe_allow_html=True)

    with st.sidebar:
        logo_path = store.get("logo_path", "")
        col1, col2 = st.columns([1, 3])
        with col1:
            if logo_path and os.path.exists(logo_path):
                st.image(logo_path, width=50)
            else:
                st.markdown('<div style="font-size:2.2rem; text-align:center;">🏪</div>', unsafe_allow_html=True)
        with col2:
            st.markdown(f"""
            <div>
                <div style="font-size:1rem; font-weight:700; color:white;">{store.get('name','متجري')}</div>
                <div style="font-size:0.78rem; color:#94a3b8;">{user.get('full_name', user.get('email',''))}</div>
            </div>
            """, unsafe_allow_html=True)
        st.markdown("---")
        if st.button("🚪 تسجيل الخروج", use_container_width=True, type="secondary"):
            logout_user()
            st.rerun()
