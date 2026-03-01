import streamlit as st
import requests
import os
from dotenv import load_dotenv

load_dotenv()

# Configure Streamlit page
st.set_page_config(
    page_title="MedAssist - Abiraterone Writer",
    page_icon="⚕️",
    layout="wide"
)

# Backend URL
BACKEND_URL = "http://127.0.0.1:8000"

st.title("⚕️ MedAssist: AI Medical Writing Assistant")
st.markdown("Draft your medical documents regarding **Abiraterone**. Get smart, verified completions backed by real literature.")

# Initialize session state for the editor
if "editor_text" not in st.session_state:
    st.session_state.editor_text = "Abiraterone acetate is a medication used in the treatment of prostate cancer. "

if "suggestions" not in st.session_state:
    st.session_state.suggestions = []

if "loading" not in st.session_state:
    st.session_state.loading = False

# Sidebar settings
with st.sidebar:
    st.header("⚙️ Settings")
    st.info("Ensure the FastAPI backend is running on `127.0.0.1:8000`.")
    num_suggestions = st.slider("Number of Suggestions", min_value=1, max_value=5, value=3)
    
    st.divider()
    
    st.subheader("Export Document")
    if st.button("Download as Word Document (.docx)", type="primary"):
        with st.spinner("Generating document..."):
            try:
                response = requests.post(
                    f"{BACKEND_URL}/export-document",
                    json={"text": st.session_state.editor_text}
                )
                if response.status_code == 200:
                    st.download_button(
                        label="Click to Save .docx",
                        data=response.content,
                        file_name="medassist_draft.docx",
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        key="download_docx_btn"
                    )
                else:
                    st.error("Failed to export document.")
            except requests.exceptions.ConnectionError:
                st.error("Cannot connect to backend server. Make sure FastAPI is running.")

# Main Editor Area
st.subheader("📝 Document Editor")
user_text = st.text_area(
    "Write your content here...", 
    value=st.session_state.editor_text, 
    height=300,
    key="text_area_input"
)

# Update session state when text area changes
if user_text != st.session_state.editor_text:
    st.session_state.editor_text = user_text

col1, col2 = st.columns([1, 5])
with col1:
    if st.button("🪄 Get AI Suggestions", type="primary", use_container_width=True):
        st.session_state.loading = True

# Fetch Suggestions Logic
if st.session_state.loading:
    with st.spinner("Analyzing text and searching literature..."):
        try:
            res = requests.post(
                f"{BACKEND_URL}/get-suggestions",
                json={
                    "text": st.session_state.editor_text,
                    "num_suggestions": num_suggestions
                }
            )
            if res.status_code == 200:
                st.session_state.suggestions = res.json().get("suggestions", [])
            else:
                st.error(f"Error fetching suggestions: {res.text}")
        except requests.exceptions.ConnectionError:
            st.error("Cannot connect to backend server. Is it running?")
        
    st.session_state.loading = False

# Display Suggestions UI
if st.session_state.suggestions:
    st.divider()
    st.subheader("💡 Suggested Completions")
    st.markdown("Select a suggestion to append it to your document.")
    
    for i, sugg in enumerate(st.session_state.suggestions):
        with st.expander(f"Suggestion {i+1}", expanded=True):
            st.write(sugg["text"])
            
            # Citation formatting
            citation = sugg["citation"]
            citation_text = f"[{citation['source']}: {citation['title']}]"
            short_url = citation['url'] if len(citation['url']) < 50 else citation['url'][:47] + "..."
            
            st.caption(f"📚 **Source:** {citation_text}")
            if citation['url']:
                st.caption(f"🔗 **URL:** [{short_url}]({citation['url']})")
                
            # Append Button
            if st.button(f"➕ Append Suggestion {i+1} to Document", key=f"append_btn_{i}"):
                appended_text = f"{st.session_state.editor_text} {sugg['text']} {citation_text}\n\n"
                st.session_state.editor_text = appended_text
                # Clear suggestions after applying one
                st.session_state.suggestions = []
                st.rerun()

