#!/bin/bash

# Boat Detection Script
# Automatically activates virtual environment and runs boat detection
# Now with improved accuracy and bounding box support!

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"

# Activate virtual environment
source "$SCRIPT_DIR/.venv/bin/activate"

# Set PYTHONPATH to include the project root for imports
export PYTHONPATH="$SCRIPT_DIR:$PYTHONPATH"

# Run the boat detection with all passed arguments
python "$SCRIPT_DIR/main.py" "$@"

echo ""
echo "Tip: Use --annotate output_dir/ to save images with bounding boxes around detected boats!"
echo "Example: ./detect_boats.sh --input photos/ --annotate annotated/ --verbose"
