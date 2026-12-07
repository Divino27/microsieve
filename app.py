
import os
import tempfile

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

/* All text */
html, body, [class*="css"], p, label, span {
    color: #173d2b !important;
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
    color: white !important;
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

/* Cards */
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
    width: 100%;
}

.stButton > button:hover {
    background: #105b35 !important;
    color: white !important;
}

/* Image */
[data-testid="stImage"] img {
    border-radius: 14px;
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

API_KEY = (
    st.secrets.get("ROBOFLOW_API_KEY", "")
    if hasattr(st, "secrets")
    else ""
) or os.getenv("ROBOFLOW_API_KEY", "")

WORKSPACE = "divyas-workspace-it8hv"
WORKFLOW_ID = "microsieve-photo-screening-1796553530628"


# =====================================================
# 4. SESSION STATE
# =====================================================

if "analysed" not in st.session_state:
    st.session_state.analysed = False

if "result" not in st.session_state:
    st.session_state.result = None

if "sample_image" not in st.session_state:
    st.session_state.sample_image = None


def reset_app():
    st.session_state.analysed = False
    st.session_state.result = None
    st.session_state.sample_image = None
    st.rerun()


# =====================================================
# 5. ROBOFLOW ANALYSIS FUNCTION
# =====================================================

def analyse_image(image_bytes):

    if not API_KEY:
        raise ValueError(
            "Roboflow API key is missing. "
            "Set ROBOFLOW_API_KEY before running the app."
        )

    client = InferenceHTTPClient(
        api_url="https://serverless.roboflow.com",
        api_key=API_KEY
    ).configure(
        InferenceConfiguration(
            api_key_transport="header"
        )
    )

    # Save uploaded/captured image temporarily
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
            }
        )

        return result

    finally:
        if os.path.exists(image_path):
            os.remove(image_path)


# =====================================================
# 6. EXTRACT WORKFLOW RESULT
# =====================================================

def extract_result(data):

    # Handle workflow output list
    if isinstance(data, list):
        for entry in data:
            found = extract_result(entry)
            if found is not None:
                return found

    # Handle dictionary
    if isinstance(data, dict):

        if "sample_class" in data:
            return data

        # Search nested output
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
            use_container_width=True
        )

        if st.button("🔍 Analyse Sample", type="primary"):

            with st.spinner("MICROSIEVE is analysing your sample..."):

                try:
                    image_bytes = uploaded_image.getvalue()

                    raw_result = analyse_image(image_bytes)

                    item = extract_result(raw_result)

                    if item is None:
                        st.error(
                            "Could not find the expected sample_class "
                            "in the Roboflow response."
                        )
                        with st.expander("View raw workflow response"):
                            st.json(raw_result)

                    else:
                        st.session_state.result = item
                        st.session_state.sample_image = image_bytes
                        st.session_state.analysed = True
                        st.rerun()

                except Exception as error:
                    st.error(f"Analysis failed: {error}")


# =====================================================
# 10. DISPLAY RESULTS
# =====================================================

if st.session_state.analysed:

    item = st.session_state.result

    sample_class = str(
        item.get("sample_class", "UNKNOWN")
    ).upper()

    plastic_count = int(
        item.get("plastic_piece_count", 0) or 0
    )

    confidence = float(
        item.get("confidence_percent", 0) or 0
    )

    st.divider()

    st.markdown(
        '<div class="section-heading">📊 Analysis Results</div>',
        unsafe_allow_html=True
    )

    # Display analysed image
    st.image(
        st.session_state.sample_image,
        caption="Analysed sieve sample",
        use_container_width=True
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

    # Result message
    st.write("")

    if sample_class == "PLASTIC":

        st.success(
            f"Plastic material detected! "
            f"MICROSIEVE counted {plastic_count} pieces."
        )

    elif sample_class == "EMPTY":

        st.info(
            "The sieve appears empty. No plastic pieces detected."
        )

    elif sample_class == "RETAKE":

        st.warning(
            "Please retake the photo. Ensure the sieve is clearly visible "
            "and has sufficient lighting."
        )

    else:

        st.info(
            "No plastic pieces were identified in this sample."
        )

    st.write("")

    # Test another sample
    if st.button("🔄 Test Another Sample", type="primary"):
        reset_app()

    with st.expander("View workflow details"):
        st.json(item)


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
