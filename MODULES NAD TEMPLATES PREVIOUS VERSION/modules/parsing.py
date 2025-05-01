# modules/parsing.py
import os
import google.generativeai as genai
import re # Import regex for cleaning
import html # Import html for escaping error messages

# Configure Gemini API
# Ensure GEMINI_API_KEY is set as an environment variable or replace the default value
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "AIzaSyAjuf5D9X-18VbYwDPHpt4qJ5s43w-WZsw") # Replace with your key if not using env var

# Add basic validation for the API key format (optional but good practice)
if not GEMINI_API_KEY or not re.match(r"^AIza[A-Za-z0-9_-]{35}$", GEMINI_API_KEY):
     print("[WARN] Gemini API Key appears invalid or is missing.")
     # Decide how to handle this - raise error, use a dummy, etc.
     # For now, we proceed, but Gemini calls will likely fail.

genai.configure(api_key=GEMINI_API_KEY)

generation_config = {
    "temperature": 0.6,
    "top_p": 0.95,
    "top_k": 40,
    "max_output_tokens": 8192, # Max allowed by gemini-1.5-flash
    "response_mime_type": "text/plain", # Gemini API expects text/plain
}

# Using gemini-1.5-flash, which is generally available and capable.
# Ensure this model is appropriate for your use case and API key access level.
model = genai.GenerativeModel(
    model_name="gemini-2.0-flash-exp", # Use a generally available and capable model
    generation_config=generation_config,
    # safety_settings=... # Consider adding safety settings
)

def parse_with_gemini(dom_chunks, parse_description):
    """
    Parse the combined DOM content chunks using Gemini AI.
    Attempts to get clean HTML output based on the provided prompt template.
    Returns either the cleaned HTML or an HTML-formatted error message.
    """
    # Combine chunks into a single string
    combined_content = "\n\n---\n\n".join(dom_chunks)

    # Strict prompt template demanding only HTML output
    template = (
        "You are an HTML generation assistant. Your *entire* response must be *only* the requested HTML element(s) "
        "based on the extraction prompt below. Do *not* include `<html>`, `<head>`, `<body>`, `<style>`, ` ```html`, ` ``` `, "
        "or any introductory/explanatory text whatsoever. Your response should start directly with the requested HTML tag (e.g., `<p>`, `<ul>`, `<table id='analysis-table'...>`). "
        "If the extraction prompt asks for an HTML table, the *only* thing in your response must be the complete `<table...>` element "
        "including the attribute `id='analysis-table'`. Ensure the table structure (`<thead>`, `<tbody>`, `<tr>`, `<th>`, `<td>`) is valid HTML. "
        "If the prompt asks for something else (like a list or paragraph), return *only* the relevant, valid HTML element (e.g., `<ul>...</ul>`, `<ol>...</ol>`, `<p>...</p>`).\n\n"
        "**Extraction Prompt:**\n{parse_description}\n\n"
        "**Website Content:**\n{combined_content}"
    )

    prompt = template.format(parse_description=parse_description, combined_content=combined_content)

    try:
        print("[DEBUG] Sending prompt to Gemini...")
        # Ensure prompt is not excessively long (check API limits if necessary)
        # print(f"[DEBUG] Prompt length: {len(prompt)}") # Uncomment if needed
        response = model.generate_content(prompt)
        print("[DEBUG] Received response from Gemini.")

        # --- Post-processing Gemini's response ---
        # Access the text part of the response
        # Handle potential scenarios where response might not have 'text' (e.g., blocked)
        if not hasattr(response, 'text'):
             print("[WARN] Gemini response object does not have 'text' attribute. Check for blocks or errors.")
             # You might want to inspect response.prompt_feedback here
             block_reason = response.prompt_feedback.block_reason if hasattr(response.prompt_feedback, 'block_reason') else 'Unknown'
             return f"<p class='text-danger'><strong>Error:</strong> AI response was blocked or incomplete. Reason: {html.escape(str(block_reason))}</p>"

        raw_text = response.text.strip()

        # Remove potential markdown code fences (```html ... ``` or ``` ... ```)
        cleaned_text = re.sub(r'^```(?:html)?\s*|\s*```$', '', raw_text, flags=re.MULTILINE | re.DOTALL).strip()

        # Check if the cleaned text *starts* with a valid HTML opening tag OR is empty (which is valid if nothing was extracted)
        if cleaned_text and not re.match(r'^\s*<[a-zA-Z][^>]*>', cleaned_text):
             print(f"[WARN] Gemini response did not start with an HTML tag after cleaning. Raw response prefix: {raw_text[:200]}...")
             # Return a specific error message wrapped in HTML
             # Include a snippet of the unexpected start for debugging
             snippet = html.escape(cleaned_text[:100])
             return f"<p class='text-danger'><strong>Error:</strong> AI response did not conform to the expected HTML-only format. It started with: '{snippet}...'</p>"

        print("[DEBUG] Gemini response cleaned and appears to start with HTML or is empty.")
        # Return the cleaned HTML (or empty string)
        return cleaned_text

    except Exception as e:
        # Catch various potential errors during the API call
        error_message = str(e)
        print(f"[ERROR] Gemini API call failed: {error_message}")
        # Check for common API errors if possible (e.g., API key issues, quota exceeded)
        if "API key not valid" in error_message:
            user_message = "Invalid API Key provided."
        elif "quota" in error_message.lower():
            user_message = "API Quota Exceeded."
        else:
            user_message = "Error interacting with AI model." # Generic message

        # Return a user-friendly error message wrapped in HTML
        return f"<p class='text-danger'><strong>{html.escape(user_message)}:</strong> {html.escape(error_message)}</p>"