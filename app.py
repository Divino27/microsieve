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
