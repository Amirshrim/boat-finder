"""
Boat Detection Module

This module uses multiple approaches to detect boats in images:
1. YOLO object detection for boat/ship detection
2. Color and texture analysis for water vs objects
3. Edge detection for structural elements
4. Conservative thresholding to avoid missing boats
"""

import torch
import torchvision.transforms as transforms
from torchvision.models import resnet18, ResNet18_Weights
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from typing import Tuple, List, Dict, Any, Optional
import os
import requests
from ultralytics import YOLO
import tempfile
from pathlib import Path


class BoatDetector:
    """
    Detects boats in images using multiple complementary approaches.
    Designed to be conservative - only flags images as "no boat" when very confident.
    """
    
    def __init__(self, confidence_threshold: float = 0.9, model: Optional[str] = None):
        """
        Initialize the boat detector.
        
        Args:
            confidence_threshold: Threshold for classifying as "no boat" (0-1)
                                Higher values = more conservative (fewer false negatives)
            model: YOLO model name or path. If None, will auto-pick the strongest available local weights.
        """
        self.confidence_threshold = confidence_threshold
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        # Load YOLO model for object detection
        try:
            print("Loading YOLO model for boat detection...")
            # If a model is provided, try to use it directly (path or known model name)
            if model:
                self.yolo_model = YOLO(model)
            else:
                # Prefer strongest available local weights to avoid network download
                root_dir = Path(__file__).resolve().parents[2]
                candidate_names = [
                    'yolov8x.pt', 'yolov8l.pt', 'yolov8m.pt', 'yolov8s.pt', 'yolov8n.pt'
                ]
                selected_path: Optional[str] = None
                for name in candidate_names:
                    p = root_dir / name
                    if p.exists():
                        selected_path = str(p)
                        break
                if selected_path is None:
                    # Fall back to a stronger default name; may download if not cached
                    selected_path = 'yolov8s.pt'
                self.yolo_model = YOLO(selected_path)
        except Exception as e:
            print(f"Warning: Could not load YOLO model: {e}")
            self.yolo_model = None
        

        # Image preprocessing for ResNet
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], 
                               std=[0.229, 0.224, 0.225])
        ])
        
        # Boat-related class IDs in COCO dataset (used by YOLO)
        self.boat_classes = {
            8: 'boat',
            # Note: YOLO might detect various water vessels under different classes
        }
        
    def detect_objects_yolo(self, image_path: str) -> Tuple[List[Dict], float]:
        """
        Use YOLO to detect objects in the image.
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Tuple of (detected_objects, boat_confidence)
        """
        if self.yolo_model is None:
            return [], 0.0
            
        try:
            # Run YOLO inference
            results = self.yolo_model(
                image_path,
                imgsz=1280,      # higher resolution to catch small sails
                conf=0.15,       # lower confidence threshold
                iou=0.5,
                agnostic_nms=True,
                verbose=False
            )
            
            detected_objects = []
            boat_confidence = 0.0
            
            for result in results:
                boxes = result.boxes
                if boxes is not None:
                    for box in boxes:
                        # Get class ID and confidence
                        class_id = int(box.cls.item())
                        confidence = float(box.conf.item())
                        
                        # Get class name
                        class_name = self.yolo_model.names[class_id] if class_id in self.yolo_model.names else f"class_{class_id}"
                        
                        obj_info = {
                            'class_id': class_id,
                            'class_name': class_name,
                            'confidence': confidence,
                            'bbox': box.xyxy.tolist()[0] if len(box.xyxy) > 0 else []
                        }
                        detected_objects.append(obj_info)
                        
                        # Check if this is a boat-related object
                        if self._is_boat_related(class_name, class_id):
                            boat_confidence = max(boat_confidence, confidence)
            
            return detected_objects, boat_confidence
            
        except Exception as e:
            print(f"Error in YOLO detection: {e}")
            return [], 0.0
    
    def _is_boat_related(self, class_name: str, class_id: int) -> bool:
        """
        Check if detected object is boat-related.
        
        Args:
            class_name: Name of the detected class
            class_id: ID of the detected class
            
        Returns:
            True if object is boat-related
        """
        # Direct boat class
        if class_id == 8:  # 'boat' in COCO
            return True
            
        # Check class name for boat-related terms
        boat_keywords = [
            'boat', 'ship', 'vessel', 'yacht', 'sailboat', 'motorboat',
            'catamaran', 'dinghy', 'ferry', 'cruise', 'naval',
            # Expanded to catch small sails and related gear
            'sail', 'mainsail', 'jib', 'spinnaker',
            'windsurf', 'windsurfer', 'sailboard',
            'kite', 'kitesurf', 'kiteboard', 'kiteboarder',
            'mast', 'boom'
        ]
        
        class_name_lower = class_name.lower()
        return any(keyword in class_name_lower for keyword in boat_keywords)
    
    def analyze_water_vs_objects(self, image: np.ndarray) -> float:
        """
        Analyze the ratio of water to potential objects in the image.
        
        Args:
            image: Input image as numpy array (BGR format)
            
        Returns:
            Score indicating presence of non-water objects (0-1, higher = more objects)
        """
        # Convert BGR to HSV for better color analysis
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        
        # Expand water color ranges to include more ocean/water variations
        # Blue water
        lower_blue = np.array([90, 20, 20])
        upper_blue = np.array([140, 255, 255])
        
        # Darker/deeper water
        lower_dark = np.array([80, 15, 15])
        upper_dark = np.array([150, 180, 180])
        
        # Greenish water
        lower_green = np.array([40, 20, 20])
        upper_green = np.array([90, 200, 200])
        
        # Create masks for different water types
        mask_blue = cv2.inRange(hsv, lower_blue, upper_blue)
        mask_dark = cv2.inRange(hsv, lower_dark, upper_dark)
        mask_green = cv2.inRange(hsv, lower_green, upper_green)
        
        # Combine all water masks
        water_mask = cv2.bitwise_or(mask_blue, cv2.bitwise_or(mask_dark, mask_green))
        
        # Also check for sky colors (which shouldn't count as "objects")
        # Light blue/white sky
        lower_sky = np.array([0, 0, 180])
        upper_sky = np.array([180, 80, 255])
        sky_mask = cv2.inRange(hsv, lower_sky, upper_sky)
        
        # Combine water and sky as "non-object" areas
        non_object_mask = cv2.bitwise_or(water_mask, sky_mask)
        
        # Calculate percentage of actual objects (not water or sky)
        object_percentage = 1.0 - (np.sum(non_object_mask > 0) / (image.shape[0] * image.shape[1]))
        
        return min(object_percentage, 1.0)
    
    def analyze_structural_elements(self, image: np.ndarray) -> float:
        """
        Detect structural elements that could indicate boats or other objects.
        
        Args:
            image: Input image as numpy array
            
        Returns:
            Score indicating presence of structural elements (0-1, higher = more structures)
        """
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Apply edge detection
        edges = cv2.Canny(gray, 50, 150)
        
        # Look for straight lines (common in boats/ships) - but be more selective
        lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=80, minLineLength=50, maxLineGap=15)
        
        line_score = 0.0
        if lines is not None:
            # Filter out likely horizon lines (horizontal lines across the image)
            filtered_lines = []
            height, width = gray.shape
            
            for line in lines:
                x1, y1, x2, y2 = line[0]
                # Calculate angle - filter out near-horizontal lines that could be horizon
                if abs(y2 - y1) > 10:  # Not a horizontal line
                    # Also filter out lines that span most of the width (likely horizon)
                    if abs(x2 - x1) < width * 0.8:  # Line doesn't span most of the width
                        filtered_lines.append(line)
            
            # Normalize filtered line count
            line_score = min(len(filtered_lines) / 15.0, 1.0)  # Normalize to 0-1
        
        # Look for contours (potential objects) - be more selective
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Filter contours more strictly
        significant_contours = []
        for c in contours:
            area = cv2.contourArea(c)
            # Must be reasonably sized but not huge (huge contours might be sky/water boundaries)
            if 200 < area < (gray.shape[0] * gray.shape[1] * 0.3):  # Between 200px and 30% of image
                # Check aspect ratio - very long thin contours might be horizons
                x, y, w, h = cv2.boundingRect(c)
                aspect_ratio = max(w, h) / min(w, h)
                if aspect_ratio < 10:  # Not extremely elongated
                    significant_contours.append(c)
        
        contour_score = min(len(significant_contours) / 8.0, 1.0)  # Normalize to 0-1
        
        # Combine scores - weight contours more heavily as they're more reliable
        structural_score = (line_score * 0.3 + contour_score * 0.7)
        
        return structural_score
    
    def analyze_texture_complexity(self, image: np.ndarray) -> float:
        """
        Analyze texture complexity - boats typically add texture to otherwise uniform water.
        
        Args:
            image: Input image as numpy array
            
        Returns:
            Score indicating texture complexity (0-1, higher = more complex)
        """
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Calculate local standard deviation
        kernel = np.ones((15, 15), np.float32) / 225
        local_mean = cv2.filter2D(gray.astype(np.float32), -1, kernel)
        local_variance = cv2.filter2D((gray.astype(np.float32) - local_mean) ** 2, -1, kernel)
        
        # Calculate average texture complexity
        avg_variance = np.mean(local_variance)
        
        # Normalize to 0-1 scale
        complexity_score = min(avg_variance / 2000.0, 1.0)
        
        return complexity_score
    
    def has_boat(self, image_path: str) -> Tuple[bool, float, Dict[str, Any]]:
        """
        Determine if an image contains a boat.
        Uses conservative approach - only says "no boat" when very confident.
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Tuple of (has_boat, confidence_score, detailed_info)
        """
        try:
            # Load image
            image = cv2.imread(image_path)
            if image is None:
                return True, 0.0, {"error": "Could not load image", "assumed_has_boat": True}
            
            # 1. YOLO object detection (most reliable)
            detected_objects, yolo_boat_confidence = self.detect_objects_yolo(image_path)
            
            # If YOLO confidently detects a boat, we're done
            if yolo_boat_confidence > 0.35:  # Slightly lower threshold to catch small sails/kites
                return True, yolo_boat_confidence, {
                    "yolo_boat_confidence": yolo_boat_confidence,
                    "detected_objects": detected_objects,
                    "method": "yolo_detection"
                }
            
            # 2. Analyze image characteristics
            water_vs_objects = self.analyze_water_vs_objects(image)
            structural_elements = self.analyze_structural_elements(image)
            texture_complexity = self.analyze_texture_complexity(image)
            
            # 3. Improved logic - if YOLO found no boats, be more willing to say "no boat"
            # But still require strong evidence of empty ocean
            
            # If YOLO found no boats at all, be much more willing to say "no boat"
            yolo_boost = 0.4 if yolo_boat_confidence == 0.0 else 0.0
            
            # Look for evidence of empty ocean (high water content, low structures, low texture)
            empty_ocean_score = (
                (1.0 - water_vs_objects) * 0.4 +      # High water/sky content
                (1.0 - structural_elements) * 0.4 +   # Few structural elements  
                (1.0 - texture_complexity) * 0.2      # Low texture complexity
            ) + yolo_boost  # Big boost if YOLO found nothing
            
            # Use a more reasonable threshold when YOLO found no boats
            effective_threshold = self.confidence_threshold
            if yolo_boat_confidence == 0.0:
                effective_threshold = max(0.7, self.confidence_threshold - 0.2)  # Lower threshold when YOLO finds nothing
            
            # Flag as "no boat" if we have evidence of empty ocean
            has_boat = empty_ocean_score < effective_threshold
            confidence = empty_ocean_score if not has_boat else max(water_vs_objects, structural_elements)
            
            detailed_info = {
                "yolo_boat_confidence": yolo_boat_confidence,
                "detected_objects": detected_objects,
                "water_vs_objects_score": round(water_vs_objects, 3),
                "structural_elements_score": round(structural_elements, 3),
                "texture_complexity_score": round(texture_complexity, 3),
                "empty_ocean_score": round(empty_ocean_score, 3),
                "yolo_boost": round(yolo_boost, 3),
                "effective_threshold": round(effective_threshold, 3),
                "final_confidence": round(confidence, 3),
                "method": "improved_analysis"
            }
            
            return has_boat, confidence, detailed_info
            
        except Exception as e:
            # On any error, assume image has boat to be safe
            return True, 0.0, {"error": str(e), "assumed_has_boat": True}
    
    def batch_analyze(self, image_paths: List[str]) -> List[Dict[str, Any]]:
        """
        Analyze multiple images for boat presence.
        
        Args:
            image_paths: List of image file paths
            
        Returns:
            List of analysis results
        """
        results = []
        
        for image_path in image_paths:
            has_boat, confidence, details = self.has_boat(image_path)
            
            result = {
                "image_path": image_path,
                "has_boat": has_boat,
                "confidence": round(confidence, 3),
                "details": details
            }
            
            results.append(result)
            
        return results
    
    def draw_bounding_boxes(self, image_path: str, output_path: str, detected_objects: List[Dict]) -> bool:
        """
        Draw bounding boxes on detected boats and save the annotated image.
        
        Args:
            image_path: Path to the original image
            output_path: Path to save the annotated image
            detected_objects: List of detected objects with bounding boxes
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Load image using PIL for better text rendering
            pil_image = Image.open(image_path)
            draw = ImageDraw.Draw(pil_image)
            
            # Try to load a font, fallback to default if not available
            try:
                font = ImageFont.truetype("/System/Library/Fonts/Arial.ttf", 20)
            except:
                try:
                    font = ImageFont.truetype("arial.ttf", 20)
                except:
                    font = ImageFont.load_default()
            
            boat_count = 0
            
            for obj in detected_objects:
                if self._is_boat_related(obj['class_name'], obj['class_id']):
                    boat_count += 1
                    bbox = obj['bbox']
                    confidence = obj['confidence']
                    class_name = obj['class_name']
                    
                    if len(bbox) == 4:
                        x1, y1, x2, y2 = bbox
                        
                        # Draw bounding box
                        draw.rectangle([x1, y1, x2, y2], outline='red', width=3)
                        
                        # Prepare label
                        label = f"{class_name}: {confidence:.2f}"
                        
                        # Get text bounding box for background
                        bbox_text = draw.textbbox((x1, y1-25), label, font=font)
                        
                        # Draw background for text
                        draw.rectangle(bbox_text, fill='red')
                        
                        # Draw text
                        draw.text((x1, y1-25), label, fill='white', font=font)
            
            # Add summary text at top
            if boat_count > 0:
                summary = f"Boats detected: {boat_count}"
                summary_bbox = draw.textbbox((10, 10), summary, font=font)
                draw.rectangle(summary_bbox, fill='blue')
                draw.text((10, 10), summary, fill='white', font=font)
            
            # Save annotated image
            pil_image.save(output_path)
            return True
            
        except Exception as e:
            print(f"Error drawing bounding boxes: {e}")
            return False
    
    def analyze_and_annotate(self, image_path: str, output_dir: Optional[str] = None) -> Tuple[bool, float, Dict[str, Any], Optional[str]]:
        """
        Analyze image for boats and create annotated version if boats are found.
        
        Args:
            image_path: Path to the image file
            output_dir: Directory to save annotated images (optional)
            
        Returns:
            Tuple of (has_boat, confidence, detailed_info, annotated_image_path)
        """
        # First, do the regular boat detection
        has_boat, confidence, details = self.has_boat(image_path)
        
        annotated_image_path = None
        
        # If we have boats and an output directory, create annotated image
        if has_boat and output_dir and 'detected_objects' in details:
            detected_objects = details['detected_objects']
            boat_objects = [obj for obj in detected_objects if self._is_boat_related(obj['class_name'], obj['class_id'])]
            
            if boat_objects:  # Only annotate if we actually have boat detections
                # Create output directory if it doesn't exist
                output_path = Path(output_dir)
                output_path.mkdir(parents=True, exist_ok=True)
                
                # Generate output filename
                input_path = Path(image_path)
                output_filename = f"annotated_{input_path.stem}{input_path.suffix}"
                annotated_image_path = str(output_path / output_filename)
                
                # Draw bounding boxes
                success = self.draw_bounding_boxes(image_path, annotated_image_path, detected_objects)
                if not success:
                    annotated_image_path = None
        
        return has_boat, confidence, details, annotated_image_path


def main():
    """Test the boat detector with a sample image."""
    detector = BoatDetector(confidence_threshold=0.9)  # Very conservative
    
    # Example usage
    test_image = "sample_image.jpg"
    if os.path.exists(test_image):
        has_boat, confidence, details = detector.has_boat(test_image)
        print(f"Image: {test_image}")
        print(f"Has boat: {has_boat}")
        print(f"Confidence: {confidence:.3f}")
        print(f"Details: {details}")
    else:
        print(f"Test image {test_image} not found. Please provide a sample image to test.")


if __name__ == "__main__":
    main()
