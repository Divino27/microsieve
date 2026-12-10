import os
import tempfile
import requests
import base64
from io import BytesIO
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from inference_sdk import InferenceHTTPClient, InferenceConfiguration


# Custom camera component: supports front/rear camera selection on tablets.
microsieve_camera = components.declare_component(
    "microsieve_camera",
    path=str(Path(__file__).parent / "camera_component")
)


# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="MICROSIEVE | Plastic Detection",
    page_icon="♻️",
    layout="wide",
    initial_sidebar_state="collapsed"
)


# =====================================================
# 2. CUSTOM CSS
# =====================================================

st.markdown("""
<style>
/* MICROSIEVE bright, high-contrast theme */
:root { color-scheme: light; }
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
    background: #f7faf8 !important;
    color: #172b22 !important;
}
[data-testid="stHeader"] { background: #f7faf8 !important; }
.block-container {
    max-width: 1120px;
    padding-top: 1.5rem;
    padding-bottom: 3rem;
}
/* Force readable text throughout Streamlit widgets */
html, body, [data-testid="stMarkdownContainer"],
p, label, li, small, [data-testid="stCaptionContainer"] {
    color: #172b22 !important;
}
h1, h2, h3, h4, h5 {
    color: #145c38 !important;
    font-weight: 800 !important;
}
.hero {
    background: linear-gradient(120deg, #176b43 0%, #2e9b63 100%);
    padding: 34px 24px;
    border-radius: 20px;
    text-align: center;
    margin-bottom: 28px;
    box-shadow: 0 8px 24px rgba(20, 80, 45, .12);
}
.hero h1 { color: #ffffff !important; font-size: 42px; margin: 0 0 8px 0; }
.hero p { color: #ffffff !important; font-size: 17px; margin: 5px 0; }
.section-heading {
    color: #145c38 !important;
    font-size: 25px;
    font-weight: 800;
    margin: 12px 0 8px;
}
.result-card {
    background: #ffffff !important;
    border: 1px solid #cfe4d5;
    border-radius: 16px;
    padding: 20px 12px;
    text-align: center;
    box-shadow: 0 3px 12px rgba(20, 80, 45, .06);
    min-height: 130px;
    overflow-wrap: anywhere;
}
.result-number {
    font-size: clamp(24px, 3vw, 36px);
    font-weight: 800;
    color: #087443 !important;
    margin-top: 8px;
}
.result-label { font-size: 14px; font-weight: 800; color: #355b45 !important; }
/* Camera and uploader panels */
[data-testid="stFileUploader"], [data-testid="stCameraInput"] {
    background: #ffffff !important;
    border: 1px solid #cfe4d5 !important;
    border-radius: 14px !important;
    padding: 12px !important;
}
[data-testid="stFileUploader"] section,
[data-testid="stFileUploaderDropzone"] {
    background: #ffffff !important;
    border-color: #80bd96 !important;
}
[data-testid="stFileUploader"] *, [data-testid="stCameraInput"] * {
    color: #172b22 !important;
}
[data-testid="stFileUploader"] button {
    background: #167647 !important;
    color: #ffffff !important;
    border: 0 !important;
    border-radius: 9px !important;
    font-weight: 700 !important;
}
[data-testid="stFileUploader"] button * { color: #ffffff !important; }
[data-testid="stFileUploaderFile"] {
    background: #edf7f0 !important;
    border: 1px solid #c5e2ce !important;
    border-radius: 10px !important;
}
[data-testid="stFileUploaderFile"] * { color: #174b30 !important; }
[data-testid="stRadio"] label, [data-testid="stRadio"] p {
    color: #172b22 !important;
    font-weight: 650 !important;
}
/* Buttons */
.stButton > button, [data-testid="stFormSubmitButton"] button {
    background: #167647 !important;
    color: #ffffff !important;
    border: 0 !important;
    border-radius: 10px !important;
    padding: 11px 20px !important;
    font-weight: 750 !important;
}
.stButton > button:hover, [data-testid="stFormSubmitButton"] button:hover {
    background: #105b35 !important;
    color: #ffffff !important;
}
.stButton > button p { color: #ffffff !important; }
/* Input text and select controls */
input, textarea, [data-baseweb="select"] > div {
    background: #ffffff !important;
    color: #172b22 !important;
}
[data-testid="stImage"] img { border-radius: 14px; }
.result-message {
    padding: 16px 18px;
    border-radius: 12px;
    font-size: 16px;
    font-weight: 700;
    line-height: 1.5;
    margin: 16px 0;
}
.message-success { background: #e1f5e8; color: #14532d !important; border: 1px solid #54a875; }
.message-warning { background: #fff6db; color: #754c00 !important; border: 1px solid #d9a52e; }
.message-info { background: #e8f2ff; color: #17447b !important; border: 1px solid #79a9df; }
.message-error { background: #ffebeb; color: #842323 !important; border: 1px solid #dc7777; }
.footer { text-align: center; color: #496b57 !important; padding: 24px 0 5px; font-size: 14px; }
#MainMenu, footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)


# =====================================================
# 3. ROBOFLOW CONFIGURATION
# =====================================================

try:
    API_KEY = st.secrets.get("ROBOFLOW_API_KEY", "")
except Exception:
    API_KEY = ""

API_KEY = API_KEY or os.getenv("ROBOFLOW_API_KEY", "")

WORKSPACE = "divyas-workspace-it8hv"
WORKFLOW_ID = "microsieve-photo-screening-1796553530628"


# =====================================================
# 3A. SUPABASE CONFIGURATION AND RESULT SENDER
# =====================================================

try:
    SUPABASE_URL = st.secrets.get("SUPABASE_URL", "").rstrip("/")
    SUPABASE_KEY = st.secrets.get("SUPABASE_ANON_KEY", "")
except Exception:
    SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
    SUPABASE_KEY = os.getenv("SUPABASE_ANON_KEY", "")


def send_result_to_supabase(plastic_count, sample_class):
    """Send one completed Roboflow result to the MICROSIEVE table."""
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise ValueError("Supabase URL or publishable/anon key is missing in Streamlit Secrets.")

    endpoint = f"{SUPABASE_URL}/rest/v1/microsieve_results"
    # Supabase Publishable keys (sb_publishable_...) are API keys,
    # not JWTs. Send them in the apikey header; do not use them as
    # an Authorization Bearer token.
    headers = {
        "apikey": SUPABASE_KEY,
        "Content-Type": "application/json",
        "Prefer": "return=minimal",
    }
    payload = {
        "plastic_count": int(plastic_count),
        "status": str(sample_class),
    }

    response = requests.post(
        endpoint, headers=headers, json=payload, timeout=15
    )
    if not response.ok:
        # Include Supabase's response body in the Streamlit error so the
        # exact cause (key, table, schema, or RLS policy) can be diagnosed.
        details = response.text[:1000]
        raise RuntimeError(
            f"Supabase returned HTTP {response.status_code}: {details}"
        )


# =====================================================
# 4. SESSION STATE
# =====================================================

if "analysed" not in st.session_state:
    st.session_state.analysed = False

if "result" not in st.session_state:
    st.session_state.result = None

if "sample_image" not in st.session_state:
    st.session_state.sample_image = None

if "analysis_error" not in st.session_state:
    st.session_state.analysis_error = None


def reset_app():
    st.session_state.analysed = False
    st.session_state.result = None
    st.session_state.sample_image = None
    st.session_state.analysis_error = None
    st.rerun()


# =====================================================
# 5. ROBOFLOW ANALYSIS FUNCTION
# =====================================================

def analyse_image(image_bytes):

    if not API_KEY:
        raise ValueError(
            "Roboflow API key is missing. "
            "Please configure ROBOFLOW_API_KEY in Streamlit secrets."
        )

    client = InferenceHTTPClient(
        api_url="https://serverless.roboflow.com",
        api_key=API_KEY
    ).configure(
        InferenceConfiguration(
            api_key_transport="header"
        )
    )

    with tempfile.NamedTemporaryFile(
        suffix=".jpg",
        delete=False
    ) as temp_file:
        temp_file.write(image_bytes)
        image_path = temp_file.name

    try:
        result = client.run_workflow(
            workspace_name=WORKSPACE,
            workflow_id=WORKFLOW_ID,
            images={
                "image": image_path
            },
            use_cache=False
        )

        return result

    finally:
        if os.path.exists(image_path):
            os.remove(image_path)


# =====================================================
# 6. EXTRACT WORKFLOW RESULT
# =====================================================

def extract_result(data):

    if isinstance(data, list):
        for entry in data:
            found = extract_result(entry)
            if found is not None:
                return found

    if isinstance(data, dict):

        if "sample_class" in data:
            return data

        for value in data.values():
            if isinstance(value, (dict, list)):
                found = extract_result(value)
                if found is not None:
                    return found

    return None


# =====================================================
# 7. HEADER
# =====================================================

st.markdown("""
<div class="hero">
    <h1>♻️ MICROSIEVE</h1>
    <p><b>Smart Soil Screening & Plastic Detection System</b></p>
    <p>AI-powered soil screening and plastic detection</p>
</div>
""", unsafe_allow_html=True)


# =====================================================
# 8. SAMPLE ANALYSIS
# =====================================================

st.markdown(
    '<div class="section-heading">📸 Sample Analysis</div>',
    unsafe_allow_html=True
)

st.write(
    "Place one sample in good lighting. Capture a photo or upload an image for AI analysis."
)


# =====================================================
# 9. IMAGE INPUT
# =====================================================

if not st.session_state.analysed:

    image_source = st.radio(
        "Choose your image source",
        ["📷 Camera", "📁 Upload Image"],
        horizontal=True
    )

    uploaded_image = None

    if image_source == "📷 Camera":

        st.caption("Allow camera access when your browser asks. The rear camera starts first.")
        camera_result = microsieve_camera(key="microsieve_camera")

        if isinstance(camera_result, dict) and camera_result.get("image"):
            try:
                data_url = camera_result["image"]
                encoded_image = data_url.split(",", 1)[1]
                camera_bytes = base64.b64decode(encoded_image)
                uploaded_image = BytesIO(camera_bytes)
            except Exception:
                st.error("The photo could not be read. Please capture it again.")

    else:

        uploaded_image = st.file_uploader(
            "Choose a sieve image",
            type=["jpg", "jpeg", "png"],
            help="Upload a clear photo of the material retained on your sieve."
        )

    if uploaded_image is not None:

        st.image(
            uploaded_image,
            caption="Selected sieve sample",
            width="stretch"
        )

        if st.button("🔍 Analyse Sample", type="primary"):

            try:
                image_bytes = uploaded_image.getvalue()

                with st.spinner(
                    "MICROSIEVE AI is analysing your sample..."
                ):
                    raw_result = analyse_image(image_bytes)

                item = extract_result(raw_result)

                if item is None:
                    raise ValueError(
                        "Could not find sample_class in the Roboflow response."
                    )

                sample_class = str(
                    item.get("sample_class", "RETAKE")
                ).upper()

                confidence = float(
                    item.get("confidence_percent", 0) or 0
                )

                workflow_count = int(
                    float(item.get("plastic_piece_count", 0) or 0)
                )

                plastic_count = (
                    workflow_count
                    if sample_class == "PLASTIC"
                    else 0
                )

                # Send this scan result to Supabase for the ESP32 to read.
                # RETAKE is also recorded with count 0, but the ESP32 should not
                # move the servo for RETAKE.
                supabase_sync_error = None
                try:
                    send_result_to_supabase(plastic_count, sample_class)
                except Exception as sync_error:
                    supabase_sync_error = str(sync_error)

                st.session_state.result = {
                    "sample_class": sample_class,
                    "confidence": confidence,
                    "plastic_count": plastic_count,
                    "supabase_sync_error": supabase_sync_error
                }

                st.session_state.sample_image = image_bytes
                st.session_state.analysed = True
                st.session_state.analysis_error = None

                st.rerun()

            except Exception as error:
                st.session_state.analysis_error = str(error)

    if st.session_state.analysis_error:
        st.markdown(
            f"""
            <div class="result-message message-error">
                Analysis failed: {st.session_state.analysis_error}
            </div>
            """,
            unsafe_allow_html=True
        )


# =====================================================
# 10. DISPLAY RESULTS
# =====================================================

if st.session_state.analysed:

    data = st.session_state.result

    sample_class = data["sample_class"]
    confidence = data["confidence"]
    plastic_count = data["plastic_count"]

    st.divider()

    st.markdown(
        '<div class="section-heading">📊 Analysis Results</div>',
        unsafe_allow_html=True
    )

    # Display analysed image
    st.image(
        st.session_state.sample_image,
        caption="Analysed sieve sample",
        width="stretch"
    )

    # Result cards
    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(f"""
        <div class="result-card">
            <div class="result-label">SAMPLE CLASS</div>
            <div class="result-number">{sample_class}</div>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div class="result-card">
            <div class="result-label">PLASTIC PIECES</div>
            <div class="result-number">{plastic_count}</div>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown(f"""
        <div class="result-card">
            <div class="result-label">CONFIDENCE</div>
            <div class="result-number">{confidence:.1f}%</div>
        </div>
        """, unsafe_allow_html=True)

    # Readable result message
    if sample_class == "PLASTIC":

        message = (
            f"Plastic material detected! "
            f"MICROSIEVE counted {plastic_count} pieces."
        )
        message_class = "message-success"

    elif sample_class == "EMPTY":

        message = "The sieve appears empty. No plastic pieces detected."
        message_class = "message-info"

    elif sample_class == "RETAKE":

        message = (
            "Please retake the photo. Ensure the sieve is clearly "
            "visible and has sufficient lighting."
        )
        message_class = "message-warning"

    elif sample_class == "NON-PLASTIC":

        message = "Non-plastic material detected."
        message_class = "message-info"

    else:

        message = "The sample could not be classified. Please try again."
        message_class = "message-warning"

    st.markdown(
        f"""
        <div class="result-message {message_class}">
            {message}
        </div>
        """,
        unsafe_allow_html=True
    )

    if data.get("supabase_sync_error"):
        st.warning(
            "AI analysis completed, but the result could not be sent to the ESP32 bridge. "
            f"Supabase error: {data['supabase_sync_error']}"
        )
    else:
        st.markdown(
            "<div class=\"result-message message-success\">"
            "Scan result sent to the MICROSIEVE display bridge."
            "</div>",
            unsafe_allow_html=True,
        )

    # Test another sample
    if st.button("🔄 Test Another Sample", type="primary"):
        reset_app()


# =====================================================
# 11. FOOTER
# =====================================================

st.markdown("""
<div class="footer">
    <b>MICROSIEVE</b><br>
    Smart Soil Screening & Plastic Detection System<br>
    Building a cleaner and greener tomorrow 🌱
</div>
""", unsafe_allow_html=True)
