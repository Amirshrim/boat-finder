#!/bin/bash

# Start the Boat Detection Web Interface
# Automatically activates virtual environment and runs the FastAPI server

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"

# Activate virtual environment
source "$SCRIPT_DIR/.venv/bin/activate"

# Set PYTHONPATH to include the project root for imports
export PYTHONPATH="$SCRIPT_DIR:$PYTHONPATH"

echo "🚢 Starting Boat Detection Web Interface..."
echo "📡 Server will be available at: http://localhost:8000"
echo "🔄 The server will automatically reload when you make changes"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Start the FastAPI server with hot reload
python "$SCRIPT_DIR/run_web.py"
