from dotenv import load_dotenv
import os

found = load_dotenv()
print("Env file mili:", found)
print("Key mili:", os.getenv("GROQ_API_KEY") is not None)