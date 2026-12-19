import os
import sys

# Test importing the FastAPI app
try:
    from app.main import app
    print("Successfully imported FastAPI app from app.main!")
except Exception as e:
    import traceback
    print("Failed to import app:", e)
    traceback.print_exc()
