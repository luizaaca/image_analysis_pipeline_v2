import os
import base64
import logging
import re
import requests
from dotenv import load_dotenv

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_API_URL = os.getenv("OPENROUTER_API_URL", "https://openrouter.ai/api/v1/chat/completions")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL")

def get_api_key():
    """Returns the OpenRouter API key."""
    return OPENROUTER_API_KEY

def generate_description(image_bytes, prompt):
    """
    Generates a description for an image using the OpenRouter API.

    Args:
        image_bytes (bytes): The preprocessed image bytes.
        prompt (str): The system prompt to guide the AI.

    Returns:
        str: The AI-generated response, or None if an error occurs.
    """
    logging.debug("Generating description via OpenRouter.")
    if not OPENROUTER_API_KEY:
        logging.error("The OPENROUTER_API_KEY environment variable is not set.")
        return None

    image_b64 = base64.b64encode(image_bytes).decode("utf-8")
    data_uri = f"data:image/webp;base64,{image_b64}"

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost", 
        "X-Title": "Image Analysis Script"
    }
    
    payload = {
        "model": OPENROUTER_MODEL,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": data_uri}}
                ]
            }
        ]
    }

    try:
        response = requests.post(OPENROUTER_API_URL, headers=headers, json=payload, timeout=60)
        response.raise_for_status()  # Raise an exception for bad status codes (4xx or 5xx)

        data = response.json()
        if data.get("choices") and data["choices"][0].get("message") and data["choices"][0]["message"].get("content"):
            description = data["choices"][0]["message"]["content"]
            logging.debug(f"Generated description: {description[:50]}...")
            return description
        else:
            logging.error(f"API response format is unexpected: {data}")
            return None
    except requests.exceptions.RequestException as e:
        logging.error(f"OpenRouter API Error: {e}")
        return None

def parse_ai_response(ai_response):
    """
    Parses the AI response to extract description, keywords, and category.

    Args:
        ai_response (str): The full response from the AI.

    Returns:
        tuple: A tuple containing the description, keywords, and category.
    """
    title = ""
    description = ""
    keywords = []
    category = ""
    
    title_match = re.search(r"\[TITLE\](.*?)\[/TITLE\]", ai_response, re.DOTALL)
    if title_match:
        title = f"[AI Gen] {title_match.group(1).strip()}"

    desc_match = re.search(r"\[DESCRIPTION\](.*?)\[/DESCRIPTION\]", ai_response, re.DOTALL)
    if desc_match:
        description = f"[AI Gen] {desc_match.group(1).strip()}"

    cat_match = re.search(r"\[CATEGORY\](.*?)\[/CATEGORY\]", ai_response, re.DOTALL)
    if cat_match:
        category = f"[AI Gen] {cat_match.group(1).strip()}"
    
    keywords_match = re.search(r"\[KEYWORDS\](.*?)\[/KEYWORDS\]", ai_response, re.DOTALL)
    if keywords_match:
        keywords_str = keywords_match.group(1).strip()
        parsed_keywords = [k.strip() for k in keywords_str.split(';') if k.strip()]
        if parsed_keywords:
            keywords = [f"[AI Gen] {k}" for k in parsed_keywords]

    # Fallback if the exact format isn't followed
    if not description and not keywords:
        logging.warning("Could not parse structured data from AI response. Using full response as description.")
        description = ai_response
        
    return title, description, keywords, category
