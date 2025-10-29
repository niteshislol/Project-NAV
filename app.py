import streamlit as st
import easyocr
import numpy as np
from PIL import Image
import io
import time
from pdf2image import convert_from_bytes
from streamlit_option_menu import option_menu

# --- 1. CONFIGURATION & INITIALIZATION ---

# Set Streamlit page config
st.set_page_config(
    page_title="Hindi OCR Extractor",
    page_icon="📄",
    layout="wide",
)

# Initialize EasyOCR reader once
@st.cache_resource
def load_easyocr_reader():
    """Load the EasyOCR reader into memory."""
    return easyocr.Reader(['hi', 'en'])

reader = load_easyocr_reader()

# --- 2. HELPER FUNCTION ---

def process_and_display(image_data, source_name):
    """
    Takes image data (bytes), runs OCR, and displays the result.
    """
    st.image(image_data, caption=f"Scanned from {source_name}", use_column_width=True)
    
    with st.spinner("Extracting text, please wait..."):
        # Convert image bytes to a format easyocr can read (NumPy array)
        try:
            image = Image.open(io.BytesIO(image_data))
            image_np = np.array(image)
            
            # Perform OCR
            results = reader.readtext(image_np)

            # Extract and display only the text
            extracted_text = [text for (bbox, text, prob) in results]
            
            st.subheader("Extracted Text:")
            if extracted_text:
                st.text_area("Recognized Text", "\n".join(extracted_text), height=300)
            else:
                st.warning("No text found in the image.")

        except Exception as e:
            st.error(f"Error processing image: {e}")

# --- 3. MAIN APP UI ---

st.title("📄 Hindi OCR Document Extractor")
st.markdown("Digitize government documents. Built with EasyOCR, OpenCV, and Streamlit.")

# Create a navigation menu
selected = option_menu(
    menu_title=None,
    options=["Upload File", "Scan with Camera"],
    icons=["cloud-upload", "camera"],
    menu_icon="cast",
    default_index=0,
    orientation="horizontal",
)

# --- 4. NAVIGATION LOGIC ---

# === UPLOAD FILE TAB ===
if selected == "Upload File":
    st.subheader("Upload an Image or PDF")
    
    uploaded_file = st.file_uploader(
        "Choose a file...", 
        type=["jpg", "jpeg", "png", "pdf"]
    )
    
    if uploaded_file is not None:
        # Get file details
        file_bytes = uploaded_file.getvalue()
        file_type = uploaded_file.type
        
        # --- PDF Processing Logic ---
        if file_type == "application/pdf":
            st.info("PDF detected. Converting pages to images...")
            
            try:
                # Convert PDF bytes to a list of PIL Images
                images = convert_from_bytes(file_bytes)
                num_pages = len(images)
                st.success(f"PDF has {num_pages} pages. Starting OCR process...")
                
                start_total_time = time.time()
                all_extracted_text = []
                time_placeholder = st.empty()

                for i, page_image in enumerate(images):
                    st.markdown(f"---")
                    st.subheader(f"Processing Page {i + 1} of {num_pages}")
                    
                    # Convert PIL Image to NumPy array
                    page_array = np.array(page_image)
                    
                    # Display the page image
                    st.image(page_array, caption=f"Page {i + 1}", use_column_width=True)
                    
                    # Run OCR
                    page_start_time = time.time()
                    with st.spinner(f"Extracting text from page {i + 1}..."):
                        page_results = reader.readtext(page_array)
                    
                    page_text = "\n".join([text for (bbox, text, prob) in page_results])
                    all_extracted_text.append(page_text)
                    
                    # Display text for the current page
                    st.text_area(f"Text from Page {i + 1}", page_text, height=200, key=f"page_{i}")
                    
                    # --- Time Estimation Logic ---
                    if i == 0: # After processing the first page
                        time_page_1 = time.time() - page_start_time
                        est_remaining = time_page_1 * (num_pages - 1)
                        if est_remaining > 0:
                            time_placeholder.info(f"Estimated time remaining: {est_remaining:.0f} seconds")
                
                # Clear time estimate and show total
                time_placeholder.empty()
                total_time = time.time() - start_total_time
                st.success(f"✅ Successfully processed all {num_pages} pages in {total_time:.0f} seconds.")
                
                # Optionally show all text combined
                st.subheader("All Extracted Text (Combined)")
                st.text_area("Full Document Text", "\n\n--- Page Break ---\n\n".join(all_extracted_text), height=400)

            except Exception as e:
                st.error(f"Failed to process PDF. Is Poppler installed correctly?")
                st.error(f"Error: {e}")

        # --- Image Processing Logic ---
        else:
            process_and_display(file_bytes, "File Uploader")

# === SCAN WITH CAMERA TAB ===
if selected == "Scan with Camera":
    st.subheader("Scan Document with Your Camera")
    
    camera_image = st.camera_input("Point your camera at the document and take a photo")
    
    if camera_image is not None:
        # Get image bytes from the camera
        camera_bytes = camera_image.getvalue()
        
        # Process and display
        process_and_display(camera_bytes, "Webcam")