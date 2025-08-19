import argparse
import logging
import json
from datetime import datetime
from tqdm import tqdm

from iptc_data import IptcData
import api_client
import image_processing
import file_handler

# --- Start of Logging Configuration ---

class TqdmLoggingHandler(logging.Handler):
    """Redirects logging output to tqdm.write()."""
    def emit(self, record):
        try:
            msg = self.format(record)
            tqdm.write(msg, end='\n')
        except (KeyboardInterrupt, SystemExit):
            raise
        except:
            self.handleError(record)

class JsonFormatter(logging.Formatter):
    """Formats logs as a JSON string."""
    def format(self, record):
        log_record = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
            "funcName": record.funcName,
            "lineno": record.lineno,
        }
        if record.exc_info:
            log_record['exc_info'] = self.formatException(record.exc_info)
        return json.dumps(log_record, ensure_ascii=False)

def setup_logging(args):
    """Sets up logging based on command-line arguments."""
    log_level = logging.INFO
    if args.debug:
        log_level = logging.DEBUG
    elif args.quiet:
        log_level = logging.ERROR

    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG)

    if logger.hasHandlers():
        logger.handlers.clear()

    if not args.quiet:
        console_handler = TqdmLoggingHandler()
        console_handler.setLevel(log_level)
        console_formatter = logging.Formatter('%(levelname)s: %(message)s')
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)

    if args.log:
        log_file = args.log
        if args.log_format == 'json':
            file_formatter = JsonFormatter()
        else:
            file_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(module)s - %(message)s')
        
        file_handler = logging.FileHandler(log_file, mode='a', encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)

# --- End of Logging Configuration ---

def populate_iptc_from_sidecar(iptc_data, sidecar_data):
    """Populates and merges data into the IptcData object from existing sidecar data.
    String fields are concatenated, list fields are merged, and other fields are populated if empty.
    """
    # Handle title (object_name)
    sidecar_title = sidecar_data.get('title')
    if sidecar_title and (iptc_data.object_name is None or not iptc_data.object_name.strip()):
            iptc_data.object_name = sidecar_title

    # Handle description (caption_abstract)
    sidecar_description = sidecar_data.get('description')
    if sidecar_description:
        if iptc_data.caption_abstract and sidecar_description not in iptc_data.caption_abstract:
            iptc_data.caption_abstract += f"\n{sidecar_description}"
        elif not iptc_data.caption_abstract:
            iptc_data.caption_abstract = sidecar_description

    # Handle keywords (merge lists)
    sidecar_keywords = sidecar_data.get('keywords')
    if sidecar_keywords and isinstance(sidecar_keywords, list):
        for keyword in sidecar_keywords:
            if keyword not in iptc_data.keywords:
                iptc_data.keywords.append(keyword)

    # Handle date/time (populate if empty, no concatenation)
    photo_taken_time = sidecar_data.get('photoTakenTime')
    if photo_taken_time and isinstance(photo_taken_time, dict):
        timestamp = photo_taken_time.get('timestamp')
        if timestamp and iptc_data.date_created is None:
            try:
                date_obj = datetime.fromtimestamp(int(timestamp))
                iptc_data.date_created = date_obj.strftime('%Y-%m-%d')
                iptc_data.time_created = date_obj.strftime('%H:%M:%S')
            except (ValueError, TypeError):
                logging.warning(f"Could not parse photoTakenTime timestamp: {timestamp}")
    return iptc_data

def process_single_image(image_path, prompt, args):
    """
    Orchestrates the processing for a single image.
    """
    logging.info(f"Processing: {image_path}")
    
    # 1. Handle JSON sidecar
    sidecar_data = file_handler.read_json_sidecar(image_path)
    if sidecar_data.get("date_analysis"):
        logging.info(f"{image_path} already analyzed, skipping.")
        return

    # 2. Initialize IptcData and populate first from iptc than from sidecar
    iptc_data = IptcData()
    iptc_data = image_processing.populate_from_original_file(iptc_data, image_path)
    iptc_data = populate_iptc_from_sidecar(iptc_data, sidecar_data)

    # 3. Preprocess image and get AI description
    img_bytes = image_processing.preprocess_image(image_path)
    if not img_bytes:
        return

    ai_response = api_client.generate_description(img_bytes, prompt)
    if not ai_response:
        return

    # 4. Parse AI response and update IPTC data
    title, description, keywords, category = api_client.parse_ai_response(ai_response)
    
    if title and (iptc_data.object_name is None or not iptc_data.object_name.strip()) :
        iptc_data.object_name = title
    
    if description:
        if iptc_data.caption_abstract is not None:
            if description not in iptc_data.caption_abstract:
                iptc_data.caption_abstract = (iptc_data.caption_abstract + "\n" + description).strip()
        else:
            iptc_data.caption_abstract = description

    if keywords:
        for keyword in keywords:
            if keyword not in iptc_data.keywords:
                iptc_data.keywords.append(keyword)
    
    if category and iptc_data.category is None:
        iptc_data.category = category

    # 5. Write metadata to files
    if not args.skip_json:
        sidecar_data['ai_full_response'] = ai_response
        
        if title and not sidecar_data.get('title', '').strip():
            sidecar_data['title'] = iptc_data.object_name
        
        if description:
            if not sidecar_data.get('description', '').strip():
                sidecar_data['description'] = description
            elif description not in sidecar_data.get('description', ''):
                sidecar_data['description'] = sidecar_data.get('description', '').strip() + "\n" + description

        if sidecar_data.get('keywords', []) == []:
            sidecar_data['keywords'] = iptc_data.keywords
        else:
            # Merge keywords, ensuring no duplicates
            for keyword in iptc_data.keywords:
                if keyword not in sidecar_data['keywords']:
                    sidecar_data['keywords'].append(keyword)

        file_handler.write_json_sidecar(image_path, sidecar_data)

    image_processing.write_iptc_to_image(image_path, iptc_data, args.replace_original)

def main():
    parser = argparse.ArgumentParser(description="Generates AI descriptions for local images and saves them in JSON and IPTC sidecar files.")
    parser.add_argument("input_path", help="Path to the image file or folder containing the images.")
    parser.add_argument("-r", "--recursive", action="store_true", help="Recursively search for images if a folder is provided.")
    
    verbosity_group = parser.add_mutually_exclusive_group()
    verbosity_group.add_argument("-q", "--quiet", action="store_true", help="Only show errors.")
    verbosity_group.add_argument("-v", "--verbose", action="store_true", default=True, help="Show detailed information (default).")
    verbosity_group.add_argument("--debug", action="store_true", help="Show debug information.")

    parser.add_argument("--log", nargs='?', const="pipeline.log", default=None, help="Enable logging (all levels) to a file. Optionally specify the path.")
    parser.add_argument("--log-format", choices=['txt', 'json'], default='txt', help="Set the log file format (txt or json).")
    parser.add_argument("--replace-original", action="store_true", help="Replace the original image with the modified version (with IPTC metadata).")
    parser.add_argument("--skip-json", action="store_true", help="Do not create or update the JSON sidecar file.")
    
    args = parser.parse_args()
    setup_logging(args)

    try:
        with open('system.prompt', 'r', encoding='utf-8') as f:
            prompt = f.read()
    except FileNotFoundError:
        logging.error("System prompt file not found: system.prompt")
        return
    except Exception as e:
        logging.error(f"Error reading system prompt file: {e}")
        return

    if not prompt:
        logging.error("The system prompt is empty.")
        return

    if not api_client.get_api_key():
        logging.error("The OPENROUTER_API_KEY environment variable is not set.")
        return

    image_paths = file_handler.find_image_files(args.input_path, args.recursive)

    if not image_paths:
        logging.warning("No images found to process.")
        return

    logging.info(f"Found {len(image_paths)} image(s) to process.")
    
    for image_path in tqdm(image_paths, desc="Processing Images", unit="image", disable=args.quiet):
        try:
            process_single_image(image_path, prompt, args)
        except Exception as e:
            logging.error(f"An unexpected error occurred while processing {image_path}: {e}", exc_info=True)

    logging.info("Processing complete.")

if __name__ == "__main__":
    main()
