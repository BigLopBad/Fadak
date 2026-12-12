
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components


# ==========================================
# CONFIG
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = BASE_DIR / "models" / "best_baseline_model.joblib"
DATA_PATH = BASE_DIR / "data" / "processed" / "divar_clean_public.csv"

st.set_page_config(
    page_title="Fadack | Real Estate Intelligence",
    page_icon="🏙️",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# ==========================================
# LOAD DATA
# ==========================================

@st.cache_resource
def load_model():
    return joblib.load(MODEL_PATH)


@st.cache_data
def load_data():
    return pd.read_csv(DATA_PATH)


try:
    model = load_model()
    data = load_data()
except Exception as error:
    st.error(f"خطا در بارگذاری فایل‌ها: {error}")
    st.stop()


# ==========================================
# DESIGN SYSTEM
# ==========================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@300;400;500;600;700;800&display=swap');

:root {
    --bg: #0c120f;
    --surface: #141d18;
    --surface-light: #1b2820;
    --border: #2b3b30;
    --green: #9bbd91;
    --green-bright: #b7d4a7;
    --gold: #c6ad79;
    --text: #e9eee5;
    --muted: #9aa99a;
}

html, body, [class*="css"] {
    font-family: 'Vazirmatn', sans-serif;
}

.stApp {
    background-color: #070b12;
    background-image:
        radial-gradient(1px 1px at 8% 12%, rgba(255,255,255,.85) 50%, transparent 100%),
        radial-gradient(1px 1px at 24% 38%, rgba(190,210,190,.7) 50%, transparent 100%),
        radial-gradient(2px 2px at 42% 15%, rgba(255,255,255,.65) 50%, transparent 100%),
        radial-gradient(1px 1px at 63% 28%, rgba(255,255,255,.8) 50%, transparent 100%),
        radial-gradient(1px 1px at 82% 17%, rgba(190,210,190,.7) 50%, transparent 100%),
        radial-gradient(2px 2px at 92% 53%, rgba(255,255,255,.6) 50%, transparent 100%),
        radial-gradient(1px 1px at 15% 76%, rgba(255,255,255,.7) 50%, transparent 100%),
        radial-gradient(1px 1px at 55% 83%, rgba(190,210,190,.65) 50%, transparent 100%),
        radial-gradient(ellipse at 12% 18%, rgba(53,85,65,.22), transparent 42%),
        radial-gradient(ellipse at 85% 75%, rgba(47,72,59,.18), transparent 38%);
    background-size:
        240px 240px,
        310px 310px,
        370px 370px,
        290px 290px,
        330px 330px,
        410px 410px,
        350px 350px,
        280px 280px,
        auto,
        auto;
    color: var(--text);
}

.block-container {
    max-width: 1280px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

header[data-testid="stHeader"] {
    background: transparent;
}

#MainMenu, footer {
    visibility: hidden;
}

h1, h2, h3, p, label {
    font-family: 'Vazirmatn', sans-serif !important;
}

.stMarkdown, .stText {
    color: var(--text);
}

/* HEADER */

.hero {
    background:
        linear-gradient(
            115deg,
            rgba(31, 48, 37, 0.96),
            rgba(18, 29, 22, 0.97) 65%,
            rgba(37, 48, 34, 0.94)
        );
    border: 1px solid #354638;
    border-radius: 22px;
    padding: 30px 34px;
    position: relative;
    overflow: hidden;
    margin-bottom: 30px;
    box-shadow: 0 12px 40px rgba(0, 0, 0, 0.15);
}

.hero:after {
    content: "";
    position: absolute;
    width: 230px;
    height: 230px;
    border-radius: 50%;
    background: rgba(157, 190, 132, 0.07);
    left: -65px;
    top: -110px;
    pointer-events: none;
}

.hero-title {
    font-size: 36px;
    font-weight: 800;
    color: #f0f2e9;
    margin-bottom: 4px;
    letter-spacing: 2px;
}

.hero-title span {
    color: var(--green-bright);
}

.hero-subtitle {
    color: #b0bcae;
    font-size: 13px;
    line-height: 2;
}

.eyebrow {
    color: var(--green);
    font-size: 10px;
    letter-spacing: 3px;
    font-weight: 700;
    margin-bottom: 12px;
}

/* SECTION HEADINGS */

.section-title {
    font-size: 19px;
    font-weight: 700;
    color: var(--text);
    margin-bottom: 5px;
}

.section-desc {
    color: var(--muted);
    font-size: 12px;
    margin-bottom: 18px;
}

/* GARDEN */

.garden-heading {
    color: var(--green);
    font-size: 10px;
    letter-spacing: 3px;
    font-weight: 700;
    margin: 4px 0 10px 4px;
}

.garden-frame {
    background: #080e0b;
    border: 1px solid #344537;
    border-radius: 18px;
    padding: 8px;
    overflow: hidden;
    box-shadow: 0 12px 35px rgba(0, 0, 0, 0.22);
}

/* FORM PANEL */

.panel {
    background: linear-gradient(
        145deg,
        rgba(25, 37, 29, 0.96),
        rgba(18, 28, 22, 0.98)
    );
    border: 1px solid var(--border);
    border-radius: 20px;
    padding: 23px;
    margin-bottom: 18px;
}

/* INPUTS */

label {
    color: #c4d0c0 !important;
    font-size: 13px !important;
}

div[data-baseweb="input"] > div,
div[data-baseweb="select"] > div {
    background: #101a14;
    border: 1px solid #344537;
    border-radius: 10px;
}

div[data-baseweb="input"] input,
div[data-baseweb="select"] * {
    color: var(--text);
}

div[data-testid="stNumberInput"] button {
    background: #26392b;
    color: var(--green-bright);
    border-color: #3a5140;
}

/* BUTTON */

.stButton > button {
    background: linear-gradient(100deg, #718f68, #9bbd91);
    color: #10180f;
    border: 1px solid #a9c49b;
    border-radius: 12px;
    height: 50px;
    font-family: 'Vazirmatn', sans-serif;
    font-weight: 700;
    font-size: 14px;
    transition: all 0.2s ease;
}

.stButton > button:hover {
    background: linear-gradient(100deg, #89a97e, #b4d2a6);
    border-color: #c4d9b8;
    color: #10180f;
    box-shadow: 0 5px 22px rgba(143, 180, 128, 0.16);
}

/* PREDICTION RESULT */

.metric-card {
    background: linear-gradient(
        135deg,
        #1b3024,
        #17251c
    );
    border: 1px solid #526c4d;
    border-radius: 18px;
    padding: 24px;
    margin-top: 22px;
    text-align: center;
}

.metric-label {
    color: #b0c2aa;
    font-size: 13px;
}

.metric-value {
    color: #c0dba9;
    font-size: 34px;
    font-weight: 800;
    margin: 8px 0;
    direction: ltr;
}

.metric-unit {
    color: #aab8a3;
    font-size: 12px;
}

/* ALERTS AND TABLES */

div[data-testid="stAlert"] {
    border-radius: 12px;
}

div[data-testid="stDataFrame"] {
    border: 1px solid var(--border);
    border-radius: 12px;
    overflow: hidden;
}

hr {
    border-color: #2b3b30;
}

/* FOOTER */

.footer-text {
    color: #788879;
    font-size: 11px;
    text-align: center;
    line-height: 2;
    margin-top: 28px;
}

.result-heading {
    color: #b7d4a7;
    font-size: 15px;
    font-weight: 700;
    margin-top: 20px;
    margin-bottom: 10px;
}

div[data-testid="stMetric"] {
    background: linear-gradient(135deg, #1b3024, #17251c);
    border: 1px solid #526c4d;
    border-radius: 18px;
    padding: 22px;
}

div[data-testid="stMetricLabel"] {
    color: #b0c2aa;
}

div[data-testid="stMetricValue"] {
    color: #c0dba9;
    font-size: 28px;
    font-weight: 800;
}
</style>
""", unsafe_allow_html=True)


# ==========================================
# HEADER
# ==========================================

st.markdown("""
<div class="hero">
    <div class="eyebrow">REAL ESTATE INTELLIGENCE PLATFORM</div>
    <div class="hero-title">
        FADACK<span>.</span>
    </div>
    <div class="hero-subtitle">
        تحلیل داده و تخمین هوشمند قیمت آپارتمان
        <br>
        SHIRAZ · SHAHRAK MOFATTEH
    </div>
</div>
""", unsafe_allow_html=True)


# ==========================================
# MAIN LAYOUT
# ==========================================

left, right = st.columns([1.05, 1.4], gap="large")


# ==========================================
# LEFT: ASCII GARDEN
# ==========================================

with left:

    st.markdown("""
    <div class="garden-heading">
        ASCII GARDEN
    </div>
    """, unsafe_allow_html=True)

    garden_path = (
        BASE_DIR
        / "static"
        / "ascii-garden"
        / "index.html"
    )

    if garden_path.exists():

        st.markdown(
            '<div class="garden-frame">',
            unsafe_allow_html=True
        )

        components.iframe(
            "/app/static/ascii-garden/index.html?scene=6&t=0",
            height=420,
            scrolling=False,
        )

        st.markdown(
            '</div>',
            unsafe_allow_html=True
        )

    else:
        st.error(f"Garden file not found: {garden_path}")


# ==========================================
# RIGHT: INPUT FORM
# ==========================================

with right:

    st.markdown("""
    <div class="panel">
        <div class="eyebrow">PROPERTY CONFIGURATION</div>
        <div class="section-title">مشخصات ملک</div>
        <div class="section-desc">
            اطلاعات آپارتمان را وارد کنید تا قیمت تخمینی محاسبه شود.
        </div>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    with col1:

        area = st.number_input(
            "متراژ (متر مربع)",
            min_value=40,
            max_value=300,
            value=120,
            step=1,
        )

        year_built = st.number_input(
            "سال ساخت",
            min_value=1380,
            max_value=1405,
            value=1402,
            step=1,
        )

    with col2:

        rooms = st.selectbox(
            "تعداد اتاق خواب",
            [1, 2, 3, 4, 5],
            index=1,
        )

        floor_options = sorted(
            data["floor"].dropna().astype(str).unique().tolist()
        )

        floor = st.selectbox(
            "طبقه",
            floor_options,
        )

    location_options = sorted(
        data["location"].dropna().astype(str).unique().tolist()
    )

    location = st.selectbox(
        "موقعیت مکانی",
        location_options,
    )

    st.markdown("<br>", unsafe_allow_html=True)

    predict = st.button(
        "✦  محاسبه قیمت تخمینی",
        use_container_width=True,
    )


    # ======================================
    # PREDICTION
    # ======================================

    if predict:

        input_data = pd.DataFrame([{
            "area": area,
            "year_built": year_built,
            "rooms": rooms,
            "floor": floor,
            "location": location,
        }])

        try:

            predicted_price = float(
                model.predict(input_data)[0]
            )

            with st.container():
                st.markdown(
                    '<div class="result-heading">قیمت تخمینی آپارتمان</div>',
                    unsafe_allow_html=True
                )

                st.metric(
                    label="ارزش برآوردشده",
                    value=f"{predicted_price:,.2f} میلیارد تومان"
                )
                st.success("پیش‌بینی با موفقیت انجام شد.")

                with st.expander("مشخصات ملک بررسی‌شده"):

                    st.dataframe(
                        input_data,
                        use_container_width=True,
                        hide_index=True,
                    )

        except Exception as error:

            st.error(f"خطا در پیش‌بینی: {error}")

    st.markdown("""
    <div class="footer-text">
        خروجی مدل تخمینی است و جایگزین قیمت معامله یا نظر کارشناسی نیست.
    </div>
    """, unsafe_allow_html=True)


# ==========================================
# FOOTER
# ==========================================

st.markdown("""
<hr>

<div class="footer-text">
    FADACK · REAL ESTATE INTELLIGENCE
    <br>
    Experimental Prototype · 2026
</div>
""", unsafe_allow_html=True)
