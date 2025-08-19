import os
import glob
import json
import logging
from datetime import datetime, timezone

def find_image_files(input_path, recursive=False):
    """
    Finds all image files in a given path.

    Args:
        input_path (str): A path to a file or a directory.
        recursive (bool): Whether to search directories recursively.

    Returns:
        list: A list of absolute paths to image files.
    """
    image_paths = []
    if os.path.isfile(input_path):
        image_paths.append(os.path.abspath(input_path))
    elif os.path.isdir(input_path):
        image_extensions = ["*.jpg", "*.jpeg", "*.png", "*.gif"]
        for ext in image_extensions:
            pattern = os.path.join(input_path, ext)
            if recursive:
                pattern = os.path.join(input_path, "**", ext)
            image_paths.extend(glob.glob(pattern, recursive=recursive))
    else:
        logging.error(f"The provided path is not a valid file or directory: {input_path}")
    
    return image_paths

def read_json_sidecar(image_path):
    """
    Reads the JSON sidecar file for a given image.

    Args:
        image_path (str): The path to the image file.

    Returns:
        dict: The data from the JSON sidecar, or an empty dict if it doesn't exist or is invalid.
    """
    json_sidecar_path = image_path + ".supplemental-metadata.json"
    data = {}
    if os.path.exists(json_sidecar_path):
        logging.debug(f"Found existing sidecar for {os.path.basename(image_path)}")
        with open(json_sidecar_path, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError:
                logging.warning(f"Could not decode JSON from {json_sidecar_path}. A new file will be created.")
                data = {}
    else:
        logging.debug(f"No sidecar found for {os.path.basename(image_path)}. A new one will be created.")
    return data

def write_json_sidecar(image_path, sidecar_data):
    """
    Writes data to the JSON sidecar file.

    Args:
        image_path (str): The path to the image file.
        sidecar_data (dict): The data to write to the sidecar.
    """
    base, ext = os.path.splitext(image_path)
    json_sidecar_path = f"{base}.supplemental-metadata{ext}"
    sidecar_data["date_analysis"] = datetime.now(timezone.utc).isoformat()
    
    try:
        with open(json_sidecar_path, "w", encoding="utf-8") as f:
            json.dump(sidecar_data, f, ensure_ascii=False, indent=2)
        logging.info(f"JSON sidecar saved for {os.path.basename(image_path)}")
    except IOError as e:
        logging.error(f"Could not write to JSON sidecar {json_sidecar_path}: {e}")
