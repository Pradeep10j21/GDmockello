import sys
import os

# Add current directory to path so we can import app
sys.path.append(os.getcwd())

try:
    from app.main import app
    print("Backend imported successfully.")
except Exception as e:
    print(f"Error importing backend: {e}")
    sys.exit(1)
