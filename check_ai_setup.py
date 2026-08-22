"""
Standalone diagnostic for the DISHA AI explanation feature.

Run this directly from your project folder:

    python check_ai_setup.py

It checks each requirement one at a time and tells you exactly which
step is failing, instead of you having to dig through the Flask
terminal log.
"""

import os
import sys

print("=" * 60)
print("DISHA AI SETUP CHECK")
print("=" * 60)

# ---------------------------------------------------------
# STEP 1: .env file loads
# ---------------------------------------------------------
print("\n[1/4] Loading .env file...")
try:
    from dotenv import load_dotenv
    loaded = load_dotenv()
    if loaded:
        print("    OK - .env file found and loaded.")
    else:
        print("    WARNING - python-dotenv ran but did not find a .env file")
        print("    in this folder. Make sure check_ai_setup.py is in the")
        print("    SAME folder as your .env file.")
except ImportError:
    print("    FAIL - python-dotenv is not installed.")
    print("    Run: pip install python-dotenv --break-system-packages")
    sys.exit(1)

# ---------------------------------------------------------
# STEP 2: GEMINI_API_KEY is set
# ---------------------------------------------------------
print("\n[2/4] Checking for GEMINI_API_KEY...")
api_key = os.environ.get("GEMINI_API_KEY")

if not api_key:
    print("    FAIL - GEMINI_API_KEY is not set.")
    print("    Open your .env file and confirm it has a line exactly like:")
    print("        GEMINI_API_KEY=your_actual_key_here")
    print("    (no quotes, no spaces around the =)")
    print("    Common mistake: it might currently say GEMINI_API_KEYS (with an S).")
    sys.exit(1)
else:
    masked = api_key[:4] + "..." + api_key[-4:] if len(api_key) > 8 else "(too short?)"
    print(f"    OK - Found a key: {masked}")

# ---------------------------------------------------------
# STEP 3: google-genai package is installed
# ---------------------------------------------------------
print("\n[3/4] Checking google-genai package...")
try:
    from google import genai
    print("    OK - google-genai is installed.")
except ImportError as e:
    print("    FAIL - Could not import google.genai")
    print(f"    Error: {e}")
    print("    Run: pip install google-genai --break-system-packages")
    sys.exit(1)

# ---------------------------------------------------------
# STEP 4: Actually call the Gemini API
# ---------------------------------------------------------
print("\n[4/4] Making a real test request to Gemini...")
try:
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents="Reply with exactly one word: OK",
    )
    print("    SUCCESS! Gemini responded:")
    print(f"    -> {response.text!r}")
    print("\nEverything works. If the app is still showing the fallback")
    print("message, restart 'python app.py' completely (Ctrl+C, then rerun)")
    print("so it picks up any .env changes.")
except Exception as e:
    print("    FAIL - The API call itself raised an error.")
    print(f"    Error type: {type(e).__name__}")
    print(f"    Error message: {e}")
    print()
    print("    Common causes:")
    print("    - Invalid/revoked key -> check https://aistudio.google.com/apikey")
    print("    - 429 / RESOURCE_EXHAUSTED -> you've hit a rate limit, wait and retry")
    print("    - PERMISSION_DENIED -> the key doesn't have Gemini API access enabled")
    sys.exit(1)