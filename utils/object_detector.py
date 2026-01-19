"""
Signature and Stamp Detector using YOLOv8
Detects and localizes signatures and stamps in invoices
"""

import cv2
import numpy as np
from typing import Dict, List
import torch


class SignatureStampDetector:
    """Object detector for signatures and stamps"""
    
    def __init__(self, use_gpu=True):
        """
        Initialize YOLO detector
        
        Args:
            use_gpu: Whether to use GPU acceleration
        """
        self.use_gpu = use_gpu and torch.cuda.is_available()
        self.device = 'cuda' if self.use_gpu else 'cpu'
        
        # For now, we'll use a rule-based approach
        # In production, you'd fine-tune YOLOv8 on annotated data
        self.use_yolo = False  # Set to True when YOLO model is trained
        
        if self.use_yolo:
            self._load_yolo_model()
    
    def _load_yolo_model(self):
        """Load pre-trained YOLO model"""
        try:
            from ultralytics import YOLO
            # Load custom trained model
            self.model = YOLO('models/signature_stamp_detector.pt')
            self.model.to(self.device)
        except:
            print("Warning: YOLO model not found, using fallback detection")
            self.use_yolo = False
    
    def detect(self, image_path: str) -> Dict:
        """
        Detect signatures and stamps in image
        
        Args:
            image_path: Path to input image
            
        Returns:
            Dictionary with signature and stamp detections
        """
        if self.use_yolo:
            return self._detect_with_yolo(image_path)
        else:
            return self._detect_with_heuristics(image_path)
    
    def _detect_with_yolo(self, image_path: str) -> Dict:
        """Detection using trained YOLO model"""
        results = self.model(image_path)
        
        detections = {
            'signature': {'present': False, 'bbox': []},
            'stamp': {'present': False, 'bbox': []}
        }
        
        for result in results:
            boxes = result.boxes
            
            for box in boxes:
                cls = int(box.cls[0])
                conf = float(box.conf[0])
                
                if conf > 0.5:  # Confidence threshold
                    bbox = box.xyxy[0].cpu().numpy().astype(int).tolist()
                    
                    if cls == 0:  # Signature class
                        detections['signature'] = {
                            'present': True,
                            'bbox': bbox,
                            'confidence': conf
                        }
                    elif cls == 1:  # Stamp class
                        detections['stamp'] = {
                            'present': True,
                            'bbox': bbox,
                            'confidence': conf
                        }
        
        return detections
    
    def _detect_with_heuristics(self, image_path: str) -> Dict:
        """
        Fallback detection using computer vision heuristics
        Looks for common signature/stamp characteristics:
        - Signatures: Continuous curves, handwriting patterns
        - Stamps: Circular/rectangular shapes, uniform patterns
        """
        image = cv2.imread(image_path)
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Detect potential signature regions
        signature_bbox = self._detect_signature_heuristic(gray)
        
        # Detect potential stamp regions
        stamp_bbox = self._detect_stamp_heuristic(gray)
        
        detections = {
            'signature': {
                'present': signature_bbox is not None,
                'bbox': signature_bbox if signature_bbox else []
            },
            'stamp': {
                'present': stamp_bbox is not None,
                'bbox': stamp_bbox if stamp_bbox else []
            }
        }
        
        return detections
    
    def _detect_signature_heuristic(self, gray_image: np.ndarray) -> List[int]:
        """
        Detect signature using heuristics
        Looks for handwritten patterns in lower portion of document
        """
        h, w = gray_image.shape
        
        # Focus on bottom half where signatures typically appear
        bottom_half = gray_image[h//2:, :]
        
        # Apply edge detection
        edges = cv2.Canny(bottom_half, 50, 150)
        
        # Find contours
        contours, _ = cv2.findContours(
            edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        
        # Filter contours for signature-like patterns
        signature_candidates = []
        
        for contour in contours:
            area = cv2.contourArea(contour)
            
            # Signatures typically have medium area (not too small, not too large)
            if 500 < area < 20000:
                x, y, w_box, h_box = cv2.boundingRect(contour)
                
                # Aspect ratio check (signatures are usually wider than tall)
                aspect_ratio = w_box / h_box if h_box > 0 else 0
                
                if 1.5 < aspect_ratio < 8:
                    # Adjust coordinates to full image
                    signature_candidates.append({
                        'bbox': [x, y + h//2, x + w_box, y + h//2 + h_box],
                        'area': area,
                        'aspect_ratio': aspect_ratio
                    })
        
        # Return the most likely signature (largest qualifying area)
        if signature_candidates:
            best = max(signature_candidates, key=lambda x: x['area'])
            return best['bbox']
        
        return None
    
    def _detect_stamp_heuristic(self, gray_image: np.ndarray) -> List[int]:
        """
        Detect stamp using heuristics
        Looks for circular or rectangular uniform patterns
        """
        # Apply threshold
        _, binary = cv2.threshold(gray_image, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        
        # Morphological operations to find stamp-like regions
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        morph = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel, iterations=2)
        
        # Find contours
        contours, _ = cv2.findContours(
            morph, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        
        stamp_candidates = []
        
        for contour in contours:
            area = cv2.contourArea(contour)
            
            # Stamps typically have medium to large area
            if 1000 < area < 50000:
                x, y, w_box, h_box = cv2.boundingRect(contour)
                
                # Stamps are usually square-ish (aspect ratio close to 1)
                aspect_ratio = w_box / h_box if h_box > 0 else 0
                
                if 0.5 < aspect_ratio < 2.0:
                    # Check circularity for round stamps
                    perimeter = cv2.arcLength(contour, True)
                    circularity = 4 * np.pi * area / (perimeter ** 2) if perimeter > 0 else 0
                    
                    stamp_candidates.append({
                        'bbox': [x, y, x + w_box, y + h_box],
                        'area': area,
                        'circularity': circularity
                    })
        
        # Return the most circular/square stamp
        if stamp_candidates:
            best = max(stamp_candidates, key=lambda x: x['circularity'])
            return best['bbox']
        
        return None
    
    def refine_detection(self, image_path: str, initial_bbox: List[int], 
                        detection_type: str) -> List[int]:
        """
        Refine bounding box detection
        
        Args:
            image_path: Path to image
            initial_bbox: Initial bounding box [x1, y1, x2, y2]
            detection_type: 'signature' or 'stamp'
            
        Returns:
            Refined bounding box
        """
        image = cv2.imread(image_path)
        x1, y1, x2, y2 = initial_bbox
        
        # Add padding
        padding = 10
        x1 = max(0, x1 - padding)
        y1 = max(0, y1 - padding)
        x2 = min(image.shape[1], x2 + padding)
        y2 = min(image.shape[0], y2 + padding)
        
        return [x1, y1, x2, y2]
