import streamlit as st
from zipfile import ZipFile
import os
import tempfile
from io import BytesIO
from PIL import Image, UnidentifiedImageError

st.set_page_config(page_title="SEO Bulk Renamer", page_icon="📝")

st.title("🔁 SEO Bulk Rename Tool")

# Inputs
keyword = st.text_input("Enter your base keyword", "seo-keyword")
start_number = st.number_input("Starting number", min_value=1, value=1)
convert_to_webp = st.checkbox("Convert images to WebP", value=True)
quality = st.slider("WebP quality (lower = smaller file)", min_value=1, max_value=100, value=80) if convert_to_webp else None
uploaded_files = st.file_uploader("Upload files to rename", type=None, accept_multiple_files=True)

if st.button("Rename Files") and uploaded_files:
    with tempfile.TemporaryDirectory() as temp_dir:
        renamed_dir = os.path.join(temp_dir, "renamed")
        os.makedirs(renamed_dir, exist_ok=True)

        for i, uploaded_file in enumerate(uploaded_files):
            ext = os.path.splitext(uploaded_file.name)[1]
            base_name = f"{keyword}{start_number + i}"
            raw_bytes = uploaded_file.read()

            if convert_to_webp:
                try:
                    image = Image.open(BytesIO(raw_bytes))
                    # Convert mode for better compatibility; keep alpha if present
                    if image.mode not in ("RGB", "RGBA"):
                        image = image.convert("RGBA")

                    new_filename = f"{base_name}.webp"
                    new_path = os.path.join(renamed_dir, new_filename)
                    image.save(new_path, format="WEBP", quality=quality)
                    continue
                except UnidentifiedImageError:
                    # Not an image; fall back to original write
                    pass
                except Exception as e:
                    # Any other conversion issue: fall back to original write
                    pass

            # Default behavior: write original bytes with original extension
            new_filename = f"{base_name}{ext}"
            new_path = os.path.join(renamed_dir, new_filename)
            with open(new_path, "wb") as f:
                f.write(raw_bytes)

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
