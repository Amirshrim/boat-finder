# Boat Detection System

A Python tool that uses advanced computer vision and AI to detect whether images contain boats. **Designed to be conservative** - it only flags images as "no boat" when very confident, ensuring you don't miss any boat photos.

This tool is perfect for boat photographers who need to filter through large collections of photos to identify images that definitely don't contain boats, while being extremely careful not to miss any that do.

## Key Features

- **Conservative Detection**: Only flags "no boat" when very confident (default 90% threshold)
- **Multi-Method Approach**: Combines YOLO object detection with computer vision analysis
- **YOLO Integration**: Uses YOLOv8 for state-of-the-art boat/ship detection
- **Batch Processing**: Process single images or entire directories efficiently
- **Flexible Output**: Console summaries, JSON results, automatic file organization
- **Local Processing**: All AI runs on your computer - no cloud services required

## Detection Strategy

The system uses a **conservative, multi-layered approach**:

### 1. Primary: YOLO Object Detection
- Uses YOLOv8 nano model for fast, accurate boat detection
- Trained on COCO dataset with boat/ship classes
- If YOLO detects a boat with >30% confidence → **HAS BOAT**

### 2. Secondary: Visual Analysis (when YOLO is uncertain)
- **Color Analysis**: Distinguishes water from objects
- **Structural Detection**: Finds lines and contours typical of boats
- **Texture Analysis**: Identifies complex patterns vs uniform water
- **Conservative Combination**: Requires very strong evidence to say "no boat"

### 3. Safety-First Philosophy
- **Default assumption**: Image has a boat unless proven otherwise
- **High threshold**: 90% confidence required to flag "no boat"
- **Error handling**: Any processing errors assume "has boat"

## Installation

### Prerequisites
- Python 3.8 or higher
- uv package manager (recommended) or pip

### Quick Setup

```bash
# Navigate to project directory
cd boat-empty-detector

# Install dependencies (uv automatically creates virtual environment)
uv sync

# Activate environment
source .venv/bin/activate  # macOS/Linux
# or
.venv\Scripts\activate     # Windows
```

### Alternative: Using pip
```bash
pip install -r requirements.txt
```

## Usage

### Basic Examples

```bash
# Test single image
python main.py --input boat_photo.jpg

# Process entire directory
python main.py --input /path/to/boat/photos/

# Conservative analysis with results saved
python main.py --input photos/ --output analysis.json

# Move non-boat images to separate folder
python main.py --input photos/ --move-no-boat no_boats/
```

### Advanced Usage

```bash
# Extra conservative (95% confidence required)
python main.py --input photos/ --threshold 0.95

# Detailed output for each image
python main.py --input photos/ --verbose

# Complete workflow: analyze, save, and organize
python main.py --input photos/ --output results.json --move-no-boat no_boats/ --threshold 0.9
```

### Command Options

- `--input, -i`: Image file or directory (required)
- `--output, -o`: Save detailed results to JSON file
- `--threshold, -t`: Confidence threshold (0.0-1.0, default: 0.9, higher = more conservative)
- `--move-no-boat`: Move non-boat images to specified directory
- `--verbose, -v`: Show detailed analysis for each image

## Understanding the Results

### Console Output Example

```
Initializing boat detector (threshold: 0.9)...
Loading YOLO model for boat detection...
Processing images: 100%|████████████| 50/50 [00:15<00:00,  3.2it/s]

==================================================
ANALYSIS SUMMARY
==================================================
Total images analyzed: 50
Images with boats: 42 (84.0%)
Images without boats: 8 (16.0%)

Images without boats (showing first 5):
  - ocean_view_001.jpg (confidence: 0.934)
  - empty_water.jpg (confidence: 0.912)
  - sky_reflection.jpg (confidence: 0.901)
```

### JSON Output Format

```json
[
  {
    "image_path": "/path/to/image.jpg",
    "has_boat": false,
    "confidence": 0.934,
    "details": {
      "yolo_boat_confidence": 0.0,
      "detected_objects": [],
      "water_vs_objects_score": 0.123,
      "structural_elements_score": 0.045,
      "texture_complexity_score": 0.089,
      "no_boat_score": 0.934,
      "method": "conservative_analysis"
    }
  }
]
```

## Confidence Threshold Guidelines

The `--threshold` parameter controls how conservative the detection is:

- **0.85**: Moderately conservative, good balance
- **0.9**: **Default** - very conservative, recommended for most users
- **0.95**: Extremely conservative, minimal false negatives
- **0.99**: Ultra-conservative, only flags completely obvious non-boat images

**Recommendation**: Start with 0.9. If you're still getting false positives (boat images flagged as no-boat), increase to 0.95.

## What Gets Detected

### Images Likely Flagged as "No Boat"
- Pure ocean/water scenes with no objects
- Sky reflections on calm water
- Underwater shots
- Close-up water texture photos
- Empty marina/dock shots (no boats visible)

### Images That Will Keep "Has Boat" Status
- Any visible boats, ships, or watercraft
- Distant boats (even small ones)
- Partially visible boats
- Boat parts (masts, sails, etc.)
- Docks with boats
- People on boats
- **Any uncertain/ambiguous images**

## Performance

- **Speed**: ~3-4 images per second
- **Memory**: ~500MB-1GB RAM (includes YOLO model)
- **Model Downloads**: 
  - YOLOv8n: ~6MB (first run only)
  - ResNet18: ~45MB (first run only)
- **Accuracy**: Optimized to minimize false negatives (missing boats)

## Technical Details

### AI Models Used
1. **YOLOv8 Nano**: Primary object detection for boats/ships
2. **ResNet18**: Feature extraction for scene analysis
3. **OpenCV**: Computer vision algorithms for structural analysis

### Detection Pipeline
1. **YOLO Detection**: Fast object detection scan
2. **Visual Analysis**: Color, structure, and texture analysis
3. **Conservative Fusion**: Combine results with safety bias
4. **Confidence Scoring**: Output final confidence level

## Troubleshooting

### Common Issues

**"No supported image files found"**
- Check file extensions: .jpg, .jpeg, .png, .bmp, .tiff, .tif
- Verify directory path is correct

**YOLO model loading errors**
- Ensure internet connection for first-time model download
- Check available disk space (~100MB needed)

**Memory issues**
- Reduce batch size by processing smaller directories
- Close other applications
- Consider using `--threshold 0.95` for faster processing

**Too many false positives** (boat images flagged as no-boat)
- Increase threshold: `--threshold 0.95` or `--threshold 0.99`
- Check image quality (very dark/blurry images may be problematic)

### Getting Help

1. Run with `--verbose` to see detailed analysis
2. Try with a few test images first
3. Adjust threshold based on your specific needs
4. Check that images are clear and well-lit

## Safety Features

- **Fail-Safe Design**: Errors assume "has boat"
- **Conservative Thresholds**: High confidence required for "no boat"
- **Multiple Validation**: YOLO + computer vision analysis
- **Detailed Logging**: Full analysis details available

## Example Workflow

```bash
# 1. Test with a few images first
python main.py --input test_photos/ --verbose

# 2. Process full collection with conservative settings
python main.py --input all_photos/ --threshold 0.95 --output analysis.json

# 3. Review results, then organize files
python main.py --input all_photos/ --move-no-boat definitely_no_boats/ --threshold 0.95

# 4. Manually review the "definitely_no_boats" folder to confirm
```

This ensures you can safely filter out images without boats while having confidence you haven't missed any boat photos.