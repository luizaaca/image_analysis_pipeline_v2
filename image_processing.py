import os
import logging
import shutil
import io
from PIL import Image, ImageOps
from iptcinfo3 import IPTCInfo
from iptc_data import IptcData

dataclass_to_iptc_map = {
            "caption_abstract": "caption/abstract",
            "object_name": "object name",
            "keywords": "keywords",
            "category": "category",
            "supplemental_category": "supplemental category",
            "special_instructions": "special instructions",
            "byline": "by-line",
            "byline_title": "by-line title",
            "credit": "credit",
            "source": "source",
            "copyright_notice": "copyright notice",
            "contact": "contact",
            "city": "city",
            "province_state": "province/state",
            "country_name": "country/primary location name",
            "date_created": "date created",
            "time_created": "time created",
        }

def preprocess_image(image_path, max_size=512, quality=40):
    """
    Converts image to grayscale, resizes, and compresses to WebP format.
    """
    try:
        with Image.open(image_path) as img:
            # Convert to grayscale
            img = img.convert("L")

            # Resize image maintaining aspect ratio
            img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)

            # Save to bytes in WebP format
            img_byte_arr = io.BytesIO()
            img.save(img_byte_arr, format="WEBP", quality=quality, lossless=False)
            img_byte_arr.seek(0)

            return img_byte_arr.getvalue()
    except Exception as e:
        logging.error(f"Error preprocessing image {image_path}: {e}")
        return None


def write_iptc_to_image(image_path, iptc_data, replace_original=False):
    """
    Writes IPTC metadata into an image file. If replace_original is False,
    it writes to a copy of the image.
    """

    if not os.path.exists(image_path):
        logging.error(f"Image file not found: {image_path}")
        return

    target_path = image_path
    
    if not replace_original:
        base, ext = os.path.splitext(image_path)
        target_path = f"{base}.augmented{ext}"
        shutil.copy2(image_path, target_path)

    try:
        info = IPTCInfo(target_path, force=True)       

        for field_name, iptc_key in dataclass_to_iptc_map.items():
            value = getattr(iptc_data, field_name)
            if value:
                # IPTCInfo expects bytes, so encode string values
                if isinstance(value, str):
                    info[iptc_key] = value.encode("utf-8")
                elif isinstance(value, list):
                    info[iptc_key] = [v.encode("utf-8") for v in value]
                else:
                    info[iptc_key] = value

        # Save the changes
        info.save()
        logging.info(
            f"IPTC data successfully written to {os.path.basename(target_path)}"
        )

    except Exception as e:
        logging.error(
            f"Failed to write IPTC data to {os.path.basename(target_path)}: {e}"
        )


def populate_from_original_file(iptc_data, image_path):
    """
    Reads existing IPTC metadata from the original image file and populates the IptcData object.
    """
    logging.debug(f"Reading existing IPTC data from {os.path.basename(image_path)}")
    try:
        info = IPTCInfo(os.path.join(os.getcwd(), image_path), force=True)

        for field_name, iptc_key in dataclass_to_iptc_map.items():
            value = info[iptc_key]
            if value:
                # Decode bytes to string if necessary
                if isinstance(value, bytes):
                    value = value.decode("utf-8", errors="ignore")
                elif isinstance(value, list):
                    value = [v.decode("utf-8", errors="ignore") if isinstance(v, bytes) else v for v in value]

                current_value = getattr(iptc_data, field_name)
                if isinstance(current_value, list):
                    keywords_to_add = value if isinstance(value, list) else [value]
                    for keyword in keywords_to_add:
                        if keyword not in current_value:
                            current_value.append(keyword)
                else:
                    setattr(iptc_data, field_name, value)

    except Exception as e:
        logging.debug(
            f"No existing IPTC data found or could not read from {os.path.basename(image_path)}: {e}"
        )

    logging.debug(f"Existing IPTC data: {iptc_data}")

    return iptc_data
