#!/usr/bin/env python3
"""
FastAPI Web Interface for Boat Detection

A modern web interface that allows users to upload images and see which ones contain boats,
with visual feedback including bounding boxes around detected boats.
"""

import os
import uuid
import asyncio
from pathlib import Path
from typing import List, Dict, Any, Optional
import shutil
import json

from fastapi import FastAPI, File, UploadFile, Request, HTTPException, Form
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from src.detection.boat_detector import BoatDetector


# Initialize FastAPI app
app = FastAPI(
    title="Boat Detection System",
    description="Upload images to detect boats using AI",
    version="1.0.0"
)

# Setup static files and templates
import os
current_dir = os.path.dirname(os.path.abspath(__file__))
app.mount("/static", StaticFiles(directory=os.path.join(current_dir, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(current_dir, "templates"))

# Initialize boat detector (will be loaded on first use)
boat_detector: Optional[BoatDetector] = None

# Configuration
UPLOAD_DIR = Path(current_dir) / "static" / "uploads"
ANNOTATED_DIR = Path(current_dir) / "static" / "annotated"
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif'}

# Ensure directories exist
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
ANNOTATED_DIR.mkdir(parents=True, exist_ok=True)


def get_detector() -> BoatDetector:
    """Get or initialize the boat detector."""
    global boat_detector
    if boat_detector is None:
        try:
            print("Initializing BoatDetector...")
            yolo_model = os.getenv('YOLO_MODEL')
            if yolo_model:
                print(f"Using YOLO model from YOLO_MODEL env: {yolo_model}")
            boat_detector = BoatDetector(confidence_threshold=0.9, model=yolo_model)
            print("BoatDetector initialized successfully")
        except Exception as e:
            print(f"Error initializing BoatDetector: {e}")
            import traceback
            traceback.print_exc()
            raise e
    return boat_detector


def is_allowed_file(filename: str) -> bool:
    """Check if file extension is allowed."""
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


async def save_upload_file(upload_file: UploadFile) -> Path:
    """Save uploaded file to disk."""
    if not is_allowed_file(upload_file.filename):
        raise HTTPException(status_code=400, detail="File type not allowed")
    
    # Generate unique filename
    file_extension = Path(upload_file.filename).suffix
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    file_path = UPLOAD_DIR / unique_filename
    
    # Check file size
    contents = await upload_file.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File too large")
    
    # Save file
    with open(file_path, "wb") as f:
        f.write(contents)
    
    return file_path


def cleanup_old_files():
    """Clean up old uploaded files (keep only recent ones)."""
    try:
        # Keep files from last 24 hours, remove older ones
        import time
        current_time = time.time()
        cutoff_time = current_time - (24 * 60 * 60)  # 24 hours ago
        
        for directory in [UPLOAD_DIR, ANNOTATED_DIR]:
            for file_path in directory.glob("*"):
                if file_path.is_file() and file_path.stat().st_mtime < cutoff_time:
                    file_path.unlink()
    except Exception as e:
        print(f"Error cleaning up files: {e}")


@app.on_event("startup")
async def startup_event():
    """Initialize the application."""
    print("Starting Boat Detection Web Interface...")
    cleanup_old_files()


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Main page with upload interface."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/upload")
async def upload_files(files: List[UploadFile] = File(...)):
    """Handle file uploads and process them for boat detection."""
    try:
        print(f"Upload request received with {len(files) if files else 0} files")
        
        if not files or files[0].filename == '':
            print("No files provided in upload request")
            raise HTTPException(status_code=400, detail="No files provided")
        
        results = []
        detector = get_detector()
        print(f"Detector initialized successfully")
        
        for i, upload_file in enumerate(files):
            try:
                print(f"Processing file {i+1}/{len(files)}: {upload_file.filename}")
                
                # Save uploaded file
                file_path = await save_upload_file(upload_file)
                print(f"File saved to: {file_path}")
                
                # Analyze for boats
                has_boat, confidence, details, annotated_path = detector.analyze_and_annotate(
                    str(file_path), 
                    str(ANNOTATED_DIR)
                )
                print(f"Analysis complete: has_boat={has_boat}, confidence={confidence}")
                
                # Prepare result - ensure all values are JSON serializable
                result = {
                    "filename": str(upload_file.filename),
                    "unique_id": str(file_path.stem),
                    "has_boat": bool(has_boat),
                    "confidence": float(round(confidence, 3)),
                    "original_url": f"/static/uploads/{file_path.name}",
                    "annotated_url": f"/static/annotated/{Path(annotated_path).name}" if annotated_path else None,
                    "details": {
                        "yolo_confidence": float(details.get("yolo_boat_confidence", 0)),
                        "method": str(details.get("method", "unknown")),
                        "detected_objects": int(len(details.get("detected_objects", [])))
                    }
                }
                
                results.append(result)
                
            except Exception as e:
                print(f"Error processing file {upload_file.filename}: {str(e)}")
                import traceback
                traceback.print_exc()
                
                results.append({
                    "filename": str(upload_file.filename),
                    "error": str(e),
                    "has_boat": None,
                    "confidence": 0.0
                })
        
        print(f"Upload processing complete. Returning {len(results)} results")
        return JSONResponse({"results": results})
        
    except Exception as e:
        print(f"Critical error in upload endpoint: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Upload processing failed: {str(e)}")


@app.post("/analyze-single")
async def analyze_single_file(file: UploadFile = File(...)):
    """Analyze a single file and return detailed results."""
    try:
        # Save uploaded file
        file_path = await save_upload_file(file)
        detector = get_detector()
        
        # Analyze for boats
        has_boat, confidence, details, annotated_path = detector.analyze_and_annotate(
            str(file_path), 
            str(ANNOTATED_DIR)
        )
        
        # Detailed result - ensure all values are JSON serializable
        result = {
            "filename": str(file.filename),
            "unique_id": str(file_path.stem),
            "has_boat": bool(has_boat),
            "confidence": float(round(confidence, 3)),
            "original_url": f"/static/uploads/{file_path.name}",
            "annotated_url": f"/static/annotated/{Path(annotated_path).name}" if annotated_path else None,
            "detailed_analysis": {
                "yolo_boat_confidence": float(details.get("yolo_boat_confidence", 0)),
                "water_vs_objects_score": float(details.get("water_vs_objects_score", 0)),
                "structural_elements_score": float(details.get("structural_elements_score", 0)),
                "texture_complexity_score": float(details.get("texture_complexity_score", 0)),
                "empty_ocean_score": float(details.get("empty_ocean_score", 0)),
                "method": str(details.get("method", "unknown")),
                "detected_objects": details.get("detected_objects", [])
            }
        }
        
        return JSONResponse(result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/results")
async def results_page(request: Request):
    """Results page template."""
    return templates.TemplateResponse("results.html", {"request": request})


@app.get("/api/stats")
async def get_stats():
    """Get system statistics."""
    try:
        upload_count = len(list(UPLOAD_DIR.glob("*")))
        annotated_count = len(list(ANNOTATED_DIR.glob("*")))
        
        return JSONResponse({
            "uploaded_files": upload_count,
            "annotated_files": annotated_count,
            "detector_loaded": boat_detector is not None,
            "allowed_extensions": list(ALLOWED_EXTENSIONS),
            "max_file_size_mb": MAX_FILE_SIZE // (1024 * 1024)
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/cleanup")
async def cleanup_files():
    """Clean up all uploaded files."""
    try:
        cleanup_old_files()
        return JSONResponse({"message": "Files cleaned up successfully"})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Entry point is now handled by run_web.py
