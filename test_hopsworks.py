import os
import hopsworks
from dotenv import load_dotenv

load_dotenv()

HOPSWORKS_API_KEY = os.getenv("HOPSWORKS_API_KEY")

print("=== Testing Hopsworks Connection ===")

if not HOPSWORKS_API_KEY:
    print("Error: HOPSWORKS_API_KEY not found in .env file!")
else:
    try:
        project = hopsworks.login(api_key_value=HOPSWORKS_API_KEY)
        fs = project.get_feature_store()
        print(f"Success! Connected to project: '{project.name}'")
        print(f"Feature Store ready: '{fs.name}'")
    except Exception as e:
        print(f"Connection failed: {e}")
