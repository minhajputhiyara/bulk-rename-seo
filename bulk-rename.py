import streamlit as st
from zipfile import ZipFile
import os, tempfile
from io import BytesIO
from PIL import Image, UnidentifiedImageError

# --- HEIC/HEIF support (must pip install pillow-heif) ---
try:
    import pillow_heif
    pillow_heif.register_heif_opener()
    HEIC_SUPPORTED = True
except Exception:
    HEIC_SUPPORTED = False

st.set_page_config(page_title="SEO Bulk Renamer", page_icon="📝")
st.title("🔁 SEO Bulk Rename Tool")

# Inputs
keyword = st.text_input("Enter your base keyword", "seo-keyword")
start_number = st.number_input("Starting number", min_value=1, value=1)
convert_to_webp = st.checkbox("Convert images to WebP (recommended)", value=True)
target_kb = st.number_input("Target max size per image (KB)", min_value=50, value=300, step=10)
uploaded_files = st.file_uploader(
    "Upload files to rename",
    type=None,  # keep any (we’ll auto-detect images)
    accept_multiple_files=True
)

# --- helpers ---
def _fit_within(w: int, h: int, max_dim: int):
    m = max(w, h)
    if m <= max_dim:
        return w, h
    k = max_dim / float(m)
    return max(1, int(round(w * k))), max(1, int(round(h * k)))

def _draw_resized(img: Image.Image, width: int, height: int) -> Image.Image:
    return img.resize((width, height), resample=Image.LANCZOS)

def _save_webp_bytes(img: Image.Image, q: int, method: int = 6) -> bytes:
    buf = BytesIO()
    img.save(buf, format="WEBP", quality=q, method=method)
    return buf.getvalue()

def compress_to_target_webp(
    img: Image.Image,
    max_kb: int = 300,
    max_dim: int = 2560,
    min_quality: int = 30,
    max_quality: int = 95,
    quality_steps: int = 8,
    min_scale: float = 0.25,
):
    # Normalize mode
    if img.mode not in ("RGB", "RGBA"):
        # Preserve alpha if present (HEIC can have none; JPEG usually RGB)
        img = img.convert("RGBA")

    # Respect EXIF orientation
    try:
        img = ImageOps.exif_transpose(img)  # type: ignore
    except Exception:
        pass

    dw, dh = _fit_within(img.width, img.height, max_dim)
    working = img if (dw == img.width and dh == img.height) else _draw_resized(img, dw, dh)

    max_bytes = max_kb * 1024
    scale = 1.0
    while scale >= min_scale:
        w = max(1, int(round(dw * scale)))
        h = max(1, int(round(dh * scale)))
        candidate = working if (w == working.width and h == working.height) else _draw_resized(working, w, h)

        # Binary search quality
        lo, hi = min_quality, max_quality
        best_bytes, best_q = None, None
        for _ in range(quality_steps):
            q = (lo + hi) // 2
            data = _save_webp_bytes(candidate, q)
            if len(data) <= max_bytes:
                best_bytes, best_q = data, q
                lo = q + 1
            else:
                hi = q - 1

        if best_bytes is None and hi >= min_quality:
            data = _save_webp_bytes(candidate, hi)
            if len(data) <= max_bytes:
                best_bytes, best_q = data, hi

        if best_bytes is not None:
            return best_bytes, w, h, best_q

        # Still large: estimate scale from low-quality size
        worst = _save_webp_bytes(candidate, min_quality)
        need = (max_bytes / max(1, len(worst))) ** 0.5
        scale *= min(0.90, max(0.55, need * 0.95))

    raise RuntimeError("Could not reach target without extreme degradation.")

def kb(n_bytes: int) -> float:
    return round(n_bytes / 1024.0, 1)

# --- UI action ---
if st.button("Rename Files") and uploaded_files:
    if convert_to_webp and not HEIC_SUPPORTED:
        st.warning("HEIC/HEIF reading requires `pillow-heif`. Run: `pip install pillow-heif`.")

    with tempfile.TemporaryDirectory() as temp_dir:
        renamed_dir = os.path.join(temp_dir, "renamed")
        os.makedirs(renamed_dir, exist_ok=True)

        report_rows = []

        for i, uploaded_file in enumerate(uploaded_files):
            # Read original bytes
            raw_bytes = uploaded_file.read()
            orig_size_kb = kb(len(raw_bytes))
            orig_ext = os.path.splitext(uploaded_file.name)[1]
            base_name = f"{keyword}{start_number + i}"

            converted = False
            note = "renamed only"

            if convert_to_webp:
                try:
                    # Try to open as image (HEIC supported if pillow-heif installed)
                    image = Image.open(BytesIO(raw_bytes))

                    try:
                        webp_bytes, w, h, q = compress_to_target_webp(
                            image,
                            max_kb=int(target_kb),
                            max_dim=2560,
                            min_quality=30,
                            max_quality=95,
                            quality_steps=8,
                        )
                        new_filename = f"{base_name}.webp"
                        new_path = os.path.join(renamed_dir, new_filename)
                        with open(new_path, "wb") as f:
                            f.write(webp_bytes)
                        converted = True
                        note = f"converted to WebP ≤ {target_kb}KB (q≈{q}, {w}×{h})"
                        final_size_kb = kb(len(webp_bytes))
                    except Exception as e:
                        # fallback: simple WebP at 80 quality
                        try:
                            if image.mode not in ("RGB", "RGBA"):
                                image = image.convert("RGBA")
                            simple = _save_webp_bytes(image, 80)
                            new_filename = f"{base_name}.webp"
                            new_path = os.path.join(renamed_dir, new_filename)
                            with open(new_path, "wb") as f:
                                f.write(simple)
                            converted = True
                            note = "converted to WebP (fallback q=80)"
                            final_size_kb = kb(len(simple))
                        except Exception:
                            converted = False
                            note = "image convert failed; wrote original"

                except UnidentifiedImageError:
                    converted = False
                    note = "not an image or HEIC unsupported; wrote original"
                except Exception as e:
                    converted = False
                    note = f"conversion error; wrote original ({type(e).__name__})"

            if not converted:
                # write original with new name + original extension
                new_filename = f"{base_name}{orig_ext}"
                new_path = os.path.join(renamed_dir, new_filename)
                with open(new_path, "wb") as f:
                    f.write(raw_bytes)
                final_size_kb = orig_size_kb

            report_rows.append({
                "original_name": uploaded_file.name,
                "new_name": os.path.basename(new_path),
                "original_size_kb": orig_size_kb,
                "final_size_kb": final_size_kb,
                "note": note
            })

        # Zip output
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

        # Show per-file report
        st.markdown("### Conversion Report")
        st.dataframe(report_rows, use_container_width=True)
else:
    st.info("Upload files and click 'Rename Files' to start.")
