import streamlit as st
import google.generativeai as genai
from pypdf import PdfReader
from gtts import gTTS
import tempfile
import os

# --- Configuration ---
st.set_page_config(
    page_title="The Legion Doctor",
    page_icon="💻",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Custom CSS for Premium Look ---
st.markdown("""
    <style>
    .stApp {
        background-color: #0e1117;
        color: #fafafa;
    }
    .stButton>button {
        background-color: #0056b3; /* Legion Blue */
        color: white;
        border-radius: 20px;
        padding: 10px 24px;
        font-weight: bold;
        border: none;
    }
    .stButton>button:hover {
        background-color: #004494;
    }
    .reportview-container .markdown-text-container {
        font-family: 'Helvetica Neue', sans-serif;
    }
    </style>
    """, unsafe_allow_html=True)

# --- Helper Functions ---

def extract_text_from_pdf(uploaded_file):
    """Extracts text from a PDF file."""
    try:
        reader = PdfReader(uploaded_file)
        text = ""
        for page in reader.pages:
            text += page.extract_text()
        return text
    except Exception as e:
        st.error(f"Error reading PDF: {e}")
        return None

def get_gemini_response(api_key, image_data, manual_text):
    """Sends image and manual text to Gemini for diagnosis."""
    genai.configure(api_key=api_key)
    
    # Use Gemini 2.5 Flash Lite as requested
    model = genai.GenerativeModel('gemini-2.5-flash-lite')
    
    prompt = f"""
    You are an expert Lenovo Legion laptop technician.
    
    1. Analyze the provided image of the laptop. Identify the specific model (Legion 5/5P) if possible and look for physical damage, error screens (BSOD), or specific component issues (keyboard, hinge, ports).
    2. Search the provided HARDWARE MAINTENANCE MANUAL TEXT to find the specific removal/replacement procedure or troubleshooting step.
    3. Provide a clear, step-by-step solution to fix the issue.
    4. Cite the page number or section from the manual if possible.
    
    MANUAL TEXT:
    {manual_text[:50000]}  # Truncate to avoid token limits
    
    Format your response as:
    **Issue Identified:** [Description of visual error/damage]
    **Diagnosis:** [What needs to be done]
    **Solution:** [Step-by-step instructions from manual]
    **Source:** [Page/Section reference]
    """
    
    try:
        response = model.generate_content([prompt, image_data])
        return response.text
    except Exception as e:
        return f"Error communicating with Gemini: {e}"

def text_to_speech(text):
    """Converts text to speech using gTTS."""
    try:
        # Clean text for better speech (remove ** bolding etc)
        clean_text = text.replace('*', '')
        tts = gTTS(text=clean_text, lang='en')
        
        # Save to a temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as fp:
            tts.save(fp.name)
            return fp.name
    except Exception as e:
        st.error(f"TTS Error: {e}")
        return None

# --- UI Layout ---

# Sidebar
with st.sidebar:
    st.title("🔧 Settings")
    
    # API Key Management
    api_key = st.text_input("Gemini API Key", type="password", help="Get your key from aistudio.google.com")
    if not api_key:
        if "GEMINI_API_KEY" in os.environ:
            api_key = os.environ["GEMINI_API_KEY"]
            st.success("API Key found in environment!")
        else:
            st.warning("Please enter your Gemini API Key to proceed.")
            
    st.divider()
    
    st.header("📚 Knowledge Base")
    
    # Auto-load local manual if available
    manual_text = ""
    local_manual_path = "lenovo_legion_5_lenovo_legion_5p_hmm_v1.1.pdf"
    
    if os.path.exists(local_manual_path):
        st.info(f"Using local manual: {local_manual_path}")
        # We need to read it as a file object for PdfReader
        try:
            with open(local_manual_path, "rb") as f:
                # We read it into memory so PdfReader can use it like an uploaded file
                # actually PdfReader can take a path string too
                reader = PdfReader(local_manual_path)
                for page in reader.pages:
                    manual_text += page.extract_text()
            st.success(f"Manual Loaded! ({len(manual_text)} characters)")
        except Exception as e:
            st.error(f"Error loading local manual: {e}")
    
    # Allow override
    uploaded_manual = st.file_uploader("Upload Different Manual (PDF)", type=['pdf'])
    if uploaded_manual:
        with st.spinner("Processing Manual..."):
            manual_text = extract_text_from_pdf(uploaded_manual)
            st.success(f"Manual Loaded! ({len(manual_text)} characters)")

# Main Content
st.title("💻 The Legion Doctor")
st.markdown("### AI-Powered Laptop Repair Assistant")
st.info("Upload a photo of your Lenovo Legion (e.g., broken screen, keyboard, error code), and I'll guide you through the repair.")

col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("1. Capture Issue")
    # Allow both camera and file upload
    enable_camera = st.checkbox("Use Camera")
    image_file = None
    
    if enable_camera:
        image_file = st.camera_input("Take a picture of the laptop")
    else:
        image_file = st.file_uploader("Upload Image", type=['jpg', 'jpeg', 'png'])

    if image_file:
        st.image(image_file, caption="Uploaded Image", use_column_width=True)

with col2:
    st.subheader("2. Diagnosis")
    
    if st.button("Diagnose Issue", type="primary", disabled=(not image_file or not manual_text or not api_key)):
        if not manual_text:
            st.error("Please upload a manual first!")
        elif not image_file:
            st.error("Please upload an image!")
        else:
            with st.spinner("Analyzing image and manual..."):
                # Convert uploaded file to bytes for Gemini
                image_bytes =  {
                    "mime_type": image_file.type,
                    "data": image_file.getvalue()
                }
                
                # Get AI Response
                response_text = get_gemini_response(api_key, image_bytes, manual_text)
                
                st.markdown(response_text)
                
                # Generate Audio
                st.divider()
                st.subheader("🔊 Audio Guide")
                with st.spinner("Generating Audio..."):
                    audio_path = text_to_speech(response_text)
                    if audio_path:
                        st.audio(audio_path, format='audio/mp3')
                        # Clean up temp file
                        os.unlink(audio_path)

    elif not api_key:
        st.warning("Waiting for API Key...")
    elif not manual_text:
        st.warning("Waiting for Manual (PDF)...")
    elif not image_file:
        st.info("Waiting for Image...")

