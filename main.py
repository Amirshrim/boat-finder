#!/usr/bin/env python3
"""
Boat Empty Image Detector - Main Script

This script processes images to detect and flag empty ocean photos
that don't contain boats or other objects of interest.

Usage:
    python main.py --input /path/to/images --output results.json
    python main.py --input single_image.jpg
    python main.py --input /path/to/images --threshold 0.8 --move-empty /path/to/empty
"""

import argparse
import json
import os
import shutil
from pathlib import Path
from typing import List, Dict, Any
from tqdm import tqdm

from src.detection.boat_detector import BoatDetector


def get_image_files(input_path: str) -> List[str]:
    """
    Get list of image files from input path.
    
    Args:
        input_path: Path to image file or directory
        
    Returns:
        List of image file paths
    """
    supported_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif'}
    image_files = []
    
    input_path = Path(input_path)
    
    if input_path.is_file():
        if input_path.suffix.lower() in supported_extensions:
            image_files.append(str(input_path))
        else:
            print(f"Warning: {input_path} is not a supported image format")
    
    elif input_path.is_dir():
        for file_path in input_path.rglob('*'):
            if file_path.is_file() and file_path.suffix.lower() in supported_extensions:
                image_files.append(str(file_path))
    
    else:
        print(f"Error: {input_path} does not exist")
    
    return sorted(image_files)


def save_results(results: List[Dict[str, Any]], output_path: str) -> None:
    """
    Save analysis results to JSON file.
    
    Args:
        results: List of analysis results
        output_path: Path to output JSON file
    """
    try:
        with open(output_path, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"Results saved to: {output_path}")
    except Exception as e:
        print(f"Error saving results: {e}")


def move_no_boat_images(results: List[Dict[str, Any]], move_path: str) -> None:
    """
    Move images without boats to a separate directory.
    
    Args:
        results: List of analysis results
        move_path: Directory to move no-boat images to
    """
    move_dir = Path(move_path)
    move_dir.mkdir(parents=True, exist_ok=True)
    
    moved_count = 0
    
    for result in results:
        if not result['has_boat']:
            src_path = Path(result['image_path'])
            dst_path = move_dir / src_path.name
            
            # Handle filename conflicts
            counter = 1
            while dst_path.exists():
                stem = src_path.stem
                suffix = src_path.suffix
                dst_path = move_dir / f"{stem}_{counter}{suffix}"
                counter += 1
            
            try:
                shutil.move(str(src_path), str(dst_path))
                result['moved_to'] = str(dst_path)
                moved_count += 1
                print(f"Moved: {src_path.name} -> {dst_path}")
            except Exception as e:
                print(f"Error moving {src_path}: {e}")
    
    print(f"Moved {moved_count} images without boats to {move_path}")


def print_summary(results: List[Dict[str, Any]]) -> None:
    """
    Print summary of analysis results.
    
    Args:
        results: List of analysis results
    """
    total_images = len(results)
    no_boat_images = sum(1 for r in results if not r['has_boat'])
    boat_images = total_images - no_boat_images
    
    if total_images == 0:
        print("No images analyzed.")
        return
    
    no_boat_percentage = (no_boat_images / total_images) * 100
    
    print(f"\n{'='*50}")
    print(f"ANALYSIS SUMMARY")
    print(f"{'='*50}")
    print(f"Total images analyzed: {total_images}")
    print(f"Images with boats: {boat_images} ({100-no_boat_percentage:.1f}%)")
    print(f"Images without boats: {no_boat_images} ({no_boat_percentage:.1f}%)")
    
    # Show some examples of images without boats
    if no_boat_images > 0:
        print(f"\nImages without boats (showing first 5):")
        count = 0
        for result in results:
            if not result['has_boat'] and count < 5:
                image_name = Path(result['image_path']).name
                confidence = result['confidence']
                print(f"  - {image_name} (confidence: {confidence:.3f})")
                count += 1
    
    # Show some examples of images with boats
    if boat_images > 0:
        print(f"\nImages with boats (showing first 5):")
        count = 0
        for result in results:
            if result['has_boat'] and count < 5:
                image_name = Path(result['image_path']).name
                confidence = result['confidence']
                print(f"  - {image_name} (confidence: {confidence:.3f})")
                count += 1


def main():
    """Main function to run the empty ocean detector."""
    parser = argparse.ArgumentParser(
        description="Detect and flag images that do not contain boats",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --input /path/to/boat/photos
  python main.py --input single_photo.jpg --threshold 0.9
  python main.py --input photos/ --output results.json --move-no-boat no_boat_photos/
  python main.py --input photos/ --annotate annotated_images/ --verbose
        """
    )
    
    parser.add_argument(
        '--input', '-i',
        required=True,
        help='Path to image file or directory containing images'
    )
    
    parser.add_argument(
        '--output', '-o',
        help='Path to save JSON results file'
    )
    
    parser.add_argument(
        '--threshold', '-t',
        type=float,
        default=0.9,
        help='Confidence threshold for no-boat detection (0.0-1.0, default: 0.9, higher=more conservative)'
    )
    
    parser.add_argument(
        '--model',
        help='YOLO model name or path (e.g., yolov8x.pt or /path/to/weights.pt). If omitted, uses the strongest available local weights.'
    )
    
    parser.add_argument(
        '--move-no-boat',
        help='Directory to move images without boats to'
    )
    
    parser.add_argument(
        '--annotate',
        help='Directory to save annotated images with bounding boxes (only for images with boats)'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Show detailed analysis for each image'
    )
    
    args = parser.parse_args()
    
    # Validate threshold
    if not 0.0 <= args.threshold <= 1.0:
        print("Error: Threshold must be between 0.0 and 1.0")
        return
    
    # Get image files
    print(f"Scanning for images in: {args.input}")
    image_files = get_image_files(args.input)
    
    if not image_files:
        print("No supported image files found.")
        return
    
    print(f"Found {len(image_files)} image files")
    
    # Initialize detector
    print(f"Initializing boat detector (threshold: {args.threshold})...")
    detector = BoatDetector(confidence_threshold=args.threshold, model=args.model)
    
    # Analyze images
    print("Analyzing images...")
    results = []
    
    for image_path in tqdm(image_files, desc="Processing images"):
        if args.annotate:
            has_boat, confidence, details, annotated_path = detector.analyze_and_annotate(image_path, args.annotate)
        else:
            has_boat, confidence, details = detector.has_boat(image_path)
            annotated_path = None
        
        result = {
            "image_path": image_path,
            "has_boat": has_boat,
            "confidence": confidence,
            "details": details
        }
        
        if annotated_path:
            result["annotated_image"] = annotated_path
        
        results.append(result)
        
        if args.verbose:
            status = "HAS BOAT" if has_boat else "NO BOAT"
            annotation_info = f" (annotated: {Path(annotated_path).name})" if annotated_path else ""
            print(f"{Path(image_path).name}: {status} (confidence: {confidence:.3f}){annotation_info}")
    
    # Print summary
    print_summary(results)
    
    # Save results if requested
    if args.output:
        save_results(results, args.output)
    
    # Move no-boat images if requested
    if args.move_no_boat:
        move_no_boat_images(results, args.move_no_boat)


if __name__ == "__main__":
    main()
