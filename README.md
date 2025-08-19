# AI-Powered Image Description Generator

This project provides a command-line tool to generate **automatic descriptions for local images** using the OpenRouter API. It saves the generated metadata into JSON and IPTC sidecar files, making it a flexible tool for any image collection.

The script is designed to be **compatible with the Google Photos Takeout sidecar format**, allowing you to enrich your exported photos or manage any other image library.

## ✨ Features
- **AI-Powered Descriptions**: Utilizes the OpenRouter API to generate rich, detailed descriptions for your images.
- **Smart Sidecar Handling & Data Merging**:
    - If an image already has a JSON sidecar, the script reads its existing metadata (title, description, keywords).
    - New AI-generated descriptions and keywords are **appended** to the existing data, not replaced. Text fields are concatenated with a newline, and keyword lists are merged.
    - If a sidecar file **does not exist**, the script **creates one automatically**.
    - Skips images that have already been processed (by checking for an analysis date in the JSON).
- **Embedded IPTC Metadata**: Writes metadata directly into a copy of the original image (e.g., `photo.augmented.jpg`), preserving the original file. The original can be replaced by using the `--replace-original` flag.
- **Image Preprocessing**: Optimizes images for analysis by converting to grayscale, resizing, and compressing to WebP format.

## 📂 Folder Structure
```
.
├── main.py                  # Main script
├── image_processing.py      # Image preprocessing and IPTC metadata handling
├── iptc_data.py             # IPTC data model (dataclass)
├── requirements.txt         # Dependencies
├── README.md                # Documentation
└── .gitignore               # Ignore sensitive and environment files
```

## 🚀 How to Use
1. Create and activate a Python virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   venv\Scripts\activate   # Windows
   ```

2. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Create a `.env` file in the project root and add your API key:
   ```bash
   # Contents of the .env file
   OPENROUTER_API_KEY="YOUR_API_KEY_HERE"
   OPENROUTER_MODEL="YOUR_MODEL_HERE"
   ```
   
   Or set environment variables:
   ```bash
   export OPENROUTER_API_KEY="YOUR_API_KEY_HERE"
   export OPENROUTER_MODEL="YOUR_MODEL_HERE"
   ```


4. Run the pipeline, specifying the path to your image(s):
   ```bash
   python main.py <path_to_file_or_folder>
   ```

### Command-Line Options

-   `input_path`: (Required) The path to a single image file or a folder containing images.
-   `-r`, `--recursive`: If the path is a folder, recursively search for images in subfolders.
-   `-q`, `--quiet`: Only show error messages in the console.
-   `-v`, `--verbose`: Show detailed informational messages in the console (default behavior).
-   `--debug`: Enable debug message output for detailed diagnostics.
-   `--log [file_path]`: Enable logging to a file. If no path is provided, it defaults to `pipeline.log`.
-   `--log-format <format>`: Set the log file format. Options: `txt` (default) or `json`.
-   `--replace-original`: Replace the original image with the modified version (with IPTC metadata).
-   `--skip-json`: Do not create or update the JSON sidecar file.

### Usage Examples

**Processing a single file:**
```bash
python main.py "/path/to/your/photo.jpg"
```

**Processing all images in the current folder, replacing the originals:**
```bash
python main.py . --replace-original
```

**Recursive execution on a folder with JSON log format, keeping the originals:**
```bash
python main.py "/path/to/your/photos" -r --log --log-format json
```

## 📝 Notes
- The JSON sidecar (`<image-name>.<ext>.supplemental-metadata.json`) is created or updated by default. Use `--skip-json` to disable this.
- A copy of the original image with embedded IPTC data (`<image-name>.augmented.<ext>`) is created for each processed image. Use `--replace-original` to overwrite the original file instead.
