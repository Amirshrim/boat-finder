#!/usr/bin/env python3
"""
Example usage of the Boat Empty Image Detector

This script demonstrates how to use the OceanDetector class programmatically.
"""

import os
from pathlib import Path
from src.detection.boat_detector import BoatDetector


def create_sample_test():
    """
    Example of how to use the detector programmatically.
    """
    # Initialize detector with custom threshold
    detector = BoatDetector(confidence_threshold=0.75)
    
    # Example: Test with a single image (if it exists)
    test_image = "sample.jpg"
    
    if os.path.exists(test_image):
        print(f"Testing with image: {test_image}")
        
        # Analyze the image
        has_boat, confidence, details = detector.has_boat(test_image)
        
        # Print results
        print(f"Has boat: {has_boat}")
        print(f"Confidence: {confidence:.3f}")
        print(f"Detailed scores:")
        for key, value in details.items():
            print(f"  {key}: {value}")
    
    else:
        print(f"Sample image '{test_image}' not found.")
        print("To test the detector:")
        print("1. Add a sample image named 'sample.jpg' to this directory")
        print("2. Or use the main.py script with your images:")
        print("   python main.py --input /path/to/your/images/")
    
    # Example: Batch processing
    image_dir = Path("test_images")
    if image_dir.exists():
        print(f"\nTesting batch processing with directory: {image_dir}")
        
        # Get all image files
        image_files = []
        for ext in ['*.jpg', '*.jpeg', '*.png']:
            image_files.extend(image_dir.glob(ext))
        
        if image_files:
            # Convert to string paths
            image_paths = [str(img) for img in image_files]
            
            # Batch analyze
            results = detector.batch_analyze(image_paths)
            
            # Print summary
            no_boat_count = sum(1 for r in results if not r['has_boat'])
            print(f"Analyzed {len(results)} images")
            print(f"Images without boats: {no_boat_count}")
            print(f"Images with boats: {len(results) - no_boat_count}")
            
            # Show first few results
            print("\nFirst few results:")
            for i, result in enumerate(results[:3]):
                filename = Path(result['image_path']).name
                status = "HAS BOAT" if result['has_boat'] else "NO BOAT"
                print(f"  {filename}: {status} (confidence: {result['confidence']:.3f})")
        else:
            print(f"No image files found in {image_dir}")
    
    else:
        print(f"\nTest directory '{image_dir}' not found.")
        print("Create a 'test_images' directory with some photos to test batch processing.")


def detection_tips():
    """
    Print tips for getting better detection results.
    """
    print("\n" + "="*60)
    print("TIPS FOR BETTER DETECTION")
    print("="*60)
    print("1. Threshold Settings:")
    print("   - 0.5-0.6: Catches most empty ocean, may have some false positives")
    print("   - 0.7: Default balanced setting")
    print("   - 0.8-0.9: More conservative, fewer false positives")
    print()
    print("2. Image Quality:")
    print("   - Works best with clear, well-lit images")
    print("   - May struggle with very dark or overexposed images")
    print("   - Images with heavy fog/haze may be challenging")
    print()
    print("3. What Gets Detected as Empty:")
    print("   - Large areas of uniform blue/teal water")
    print("   - Images with minimal texture variation")
    print("   - Photos with very few distinct edges/objects")
    print()
    print("4. What Gets Detected as Having Content:")
    print("   - Boats, ships, or other floating objects")
    print("   - Islands, coastlines, or structures")
    print("   - Waves with distinct patterns")
    print("   - People, birds, or other objects in the scene")


if __name__ == "__main__":
    print("Boat Empty Image Detector - Example Usage")
    print("="*50)
    
    create_sample_test()
    detection_tips()
    
    print("\n" + "="*60)
    print("For full functionality, use the main script:")
    print("python main.py --input /path/to/images/ --help")
    print("="*60)
