import os
from google import genai
from dotenv import load_dotenv

def test_gemini():
    load_dotenv()
    api_key = os.getenv("GOOGLE_API_KEY")
    
    if not api_key or "your-key" in api_key:
        print("ERROR: GOOGLE_API_KEY not found in .env or is still the placeholder.")
        return

    print(f"Testing Gemini with key: {api_key[:10]}...")
    
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents="Say 'Connection Successful'"
        )
        print(f"SUCCESS! Response: {response.text}")
    except Exception as e:
        print(f"FAILED: {e}")
        print("\nPossible issues:")
        print("1. Invalid API Key (check at https://aistudio.google.com/)")
        print("2. Network/Firewall blocking google.com")
        print("3. Billing/Quota issues on your Google Cloud project")

if __name__ == "__main__":
    test_gemini()
