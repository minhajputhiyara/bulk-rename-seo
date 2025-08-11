import streamlit as st
from zipfile import ZipFile
import os
import tempfile

st.set_page_config(page_title="SEO Bulk Renamer", page_icon="📝")

st.title("🔁 SEO Bulk Rename Tool")

# Inputs
keyword = st.text_input("Enter your base keyword", "seo-keyword")
start_number = st.number_input("Starting number", min_value=1, value=1)
uploaded_files = st.file_uploader("Upload files to rename", type=None, accept_multiple_files=True)

if st.button("Rename Files") and uploaded_files:
    with tempfile.TemporaryDirectory() as temp_dir:
        renamed_dir = os.path.join(temp_dir, "renamed")
        os.makedirs(renamed_dir, exist_ok=True)

        for i, uploaded_file in enumerate(uploaded_files):
            ext = os.path.splitext(uploaded_file.name)[1]
            new_filename = f"{keyword}{start_number + i}{ext}"
            new_path = os.path.join(renamed_dir, new_filename)

            with open(new_path, "wb") as f:
                f.write(uploaded_file.read())

        # Zip the renamed folder
        zip_path = os.path.join(temp_dir, "renamed_files.zip")
        with ZipFile(zip_path, 'w') as zipf:
            for file_name in os.listdir(renamed_dir):
                file_path = os.path.join(renamed_dir, file_name)
                zipf.write(file_path, arcname=file_name)

        with open(zip_path, "rb") as f:
            st.download_button(
                label="⬇️ Download Renamed Files as ZIP",
                data=f,
                file_name="renamed_files.zip",
                mime="application/zip"
            )
else:
    st.info("Upload files and click 'Rename Files' to start.")

# --- Footer ---
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; font-size: 14px;'>
        Made with ❤️ by <b>Minhaj Puthiyara</b><br>
        <a href='https://linkedin.com/in/minhajputhiyara' target='_blank'>🔗 LinkedIn</a> |
        <a href='https://github.com/minhajputhiyara' target='_blank'>🐙 GitHub</a> |
        <a href='https://www.buymeacoffee.com/minhajputhiyara' target='_blank'> ☕️ Buy Me a Coffee</a>
    </div>
    """,
    unsafe_allow_html=True
)
