
import os
import tempfile
import requests

import streamlit as st
from inference_sdk import InferenceHTTPClient, InferenceConfiguration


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

/* Main page */
.stApp {
    background-color: #f3f8f4;
    color: #173d2b;
}

/* Main content width */
.block-container {
    max-width: 1150px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* General text */
html, body, p, label, span {
    color: #173d2b;
}

/* Headings */
h1, h2, h3, h4 {
    color: #145c38 !important;
    font-weight: 800 !important;
}

/* Header */
.hero {
    background: linear-gradient(120deg, #105536, #21965c);
    padding: 38px 25px;
    border-radius: 22px;
    text-align: center;
    margin-bottom: 35px;
}

.hero h1 {
    color: white !important;
    font-size: 42px;
    margin-bottom: 8px;
}

.hero p {
    color: white !important;
    font-size: 18px;
}

/* Section heading */
.section-heading {
    color: #145c38 !important;
    font-size: 25px;
    font-weight: 800;
    margin-bottom: 8px;
}

/* Result cards */
.result-card {
    background: white;
    border: 1px solid #d8e9dc;
    border-radius: 16px;
    padding: 22px;
    text-align: center;
    box-shadow: 0 3px 12px rgba(20, 80, 45, 0.07);
    min-height: 135px;
}

.result-number {
    font-size: 38px;
    font-weight: 800;
    color: #13834b !important;
}

.result-label {
    font-size: 15px;
    font-weight: 700;
    color: #315c42 !important;
}

/* File uploader */
[data-testid="stFileUploader"] {
    background: white !important;
    border: 2px dashed #159653 !important;
    border-radius: 14px !important;
    padding: 15px !important;
}

[data-testid="stFileUploader"] section {
    background: #ffffff !important;
}

[data-testid="stFileUploader"] button {
    background: #16834b !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 9px !important;
    font-weight: 700 !important;
}

[data-testid="stFileUploader"] button * {
    color: #ffffff !important;
}

/* Uploaded file card */
[data-testid="stFileUploaderFile"] {
    background: #eaf5ed !important;
    border: 1px solid #b7dcc2 !important;
    border-radius: 10px !important;
}

[data-testid="stFileUploaderFile"] * {
    color: #145a32 !important;
}

/* Camera and radio options */
[data-testid="stRadio"] label {
    color: #173d2b !important;
    font-weight: 600 !important;
}

/* Buttons */
.stButton > button {
    background: #16834b !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    padding: 12px 22px !important;
    font-weight: 700 !important;
}

.stButton > button:hover {
    background: #105b35 !important;
    color: white !important;
}

/* Images */
[data-testid="stImage"] img {
    border-radius: 14px;
}

/* Result messages */
.result-message {
    padding: 18px 20px;
    border-radius: 12px;
    font-size: 17px;
    font-weight: 700;
    line-height: 1.5;
    margin: 18px 0;
}

.message-success {
    background-color: #d1fae5;
    color: #064e3b !important;
    border: 1px solid #16a34a;
}

.message-warning {
    background-color: #fef3c7;
    color: #78350f !important;
    border: 1px solid #d97706;
}

.message-info {
    background-color: #dbeafe;
    color: #1e40af !important;
    border: 1px solid #3b82f6;
}

.message-error {
    background-color: #fee2e2;
    color: #7f1d1d !important;
    border: 1px solid #dc2626;
}

/* Footer */
.footer {
    text-align: center;
    color: #557563 !important;
    padding: 25px 0 5px;
    font-size: 14px;
}

/* Hide Streamlit branding */
#MainMenu {
    visibility: hidden;
}

footer {
    visibility: hidden;
}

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
    <p>Detect. Identify. Count. Protect our environment.</p>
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
    "Place the material retained on your sieve under good lighting. "
    "Capture a photo or upload an existing image."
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

        uploaded_image = st.camera_input(
            "Capture your sieve sample"
        )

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
        st.success("Scan result sent to the MICROSIEVE display bridge.")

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
