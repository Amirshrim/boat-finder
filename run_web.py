#!/usr/bin/env python3
"""
Entry point for the web application.
This script properly sets up the Python path and runs the web server.
"""

import sys
import os
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Now we can import and run the web app
from src.web.web_app import app
import uvicorn

if __name__ == "__main__":
    print("🚢 Starting Boat Detection Web Interface...")
    print("📡 Server will be available at: http://localhost:8000")
    print("🔄 The server will automatically reload when you make changes")
    print("")
    print("Press Ctrl+C to stop the server")
    print("")
    
    uvicorn.run(
        "src.web.web_app:app", 
        host="0.0.0.0", 
        port=8000, 
        reload=True,
        reload_dirs=[str(project_root)]
    )
