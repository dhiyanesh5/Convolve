"""
OCR Processor using PaddleOCR
Handles multilingual text extraction (English, Hindi, Gujarati)
"""

import cv2
import numpy as np
from paddleocr import PaddleOCR
from typing import Dict, List, Tuple


class OCRProcessor:
    """Multilingual OCR processor using PaddleOCR"""
    
    def __init__(self, use_gpu=True):
        """
        Initialize PaddleOCR with multilingual support
        
        Args:
            use_gpu: Whether to use GPU acceleration
        """
        self.use_gpu = use_gpu
        
        # Initialize PaddleOCR with multilingual models
        # Supports English, Hindi, and other languages
        self.ocr = PaddleOCR(
            use_angle_cls=True,  # Enable text orientation detection
            lang='en',  # Primary language (will detect others too)
            use_gpu=use_gpu,
            show_log=False,
            det_db_thresh=0.3,  # Lower threshold for better detection
            det_db_box_thresh=0.5,
            rec_batch_num=6
        )
        
        # Also initialize Hindi OCR for better vernacular support
        self.ocr_hindi = PaddleOCR(
            use_angle_cls=True,
            lang='hi',  # Hindi
            use_gpu=use_gpu,
            show_log=False
        )
    
    def extract_text(self, image_path: str) -> Dict:
        """
        Extract text from image with layout preservation
        
        Args:
            image_path: Path to input image
            
        Returns:
            Dictionary with extracted text, boxes, and confidence scores
        """
        # Load and preprocess image
        image = cv2.imread(image_path)
        
        if image is None:
            raise ValueError(f"Failed to load image: {image_path}")
        
        # Enhance image quality
        enhanced = self._preprocess_image(image)
        
        # Run OCR with both English and Hindi models
        result_en = self.ocr.ocr(enhanced, cls=True)
        result_hi = self.ocr_hindi.ocr(enhanced, cls=True)
        
        # Merge and deduplicate results
        all_results = self._merge_ocr_results(result_en, result_hi)
        
        # Extract structured data
        text_data = self._parse_ocr_output(all_results)
        
        return {
            'text': text_data['full_text'],
            'lines': text_data['lines'],
            'boxes': text_data['boxes'],
            'confidences': text_data['confidences'],
            'raw_results': all_results
        }
    
    def _preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """
        Enhance image quality for better OCR
        
        Args:
            image: Input image array
            
        Returns:
            Enhanced image
        """
        # Convert to grayscale if needed
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image
        
        # Apply denoising
        denoised = cv2.fastNlMeansDenoising(gray)
        
        # Adaptive thresholding for better contrast
        binary = cv2.adaptiveThreshold(
            denoised, 255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            11, 2
        )
        
        # Convert back to BGR for PaddleOCR
        enhanced = cv2.cvtColor(binary, cv2.COLOR_GRAY2BGR)
        
        return enhanced
    
    def _merge_ocr_results(self, result_en, result_hi):
        """
        Merge results from English and Hindi OCR models
        Remove duplicates based on spatial overlap
        """
        all_boxes = []
        
        # Extract from English results
        if result_en and result_en[0]:
            for line in result_en[0]:
                all_boxes.append(line)
        
        # Extract from Hindi results
        if result_hi and result_hi[0]:
            for line in result_hi[0]:
                # Check if this box overlaps with existing ones
                if not self._is_duplicate_box(line[0], all_boxes):
                    all_boxes.append(line)
        
        return all_boxes
    
    def _is_duplicate_box(self, box, existing_boxes, iou_threshold=0.7):
        """Check if a box is a duplicate based on IoU"""
        for existing in existing_boxes:
            iou = self._calculate_iou(box, existing[0])
            if iou > iou_threshold:
                return True
        return False
    
    def _calculate_iou(self, box1, box2):
        """Calculate Intersection over Union for two boxes"""
        # Convert boxes to [x1, y1, x2, y2] format
        b1 = self._box_to_rect(box1)
        b2 = self._box_to_rect(box2)
        
        # Calculate intersection
        x1 = max(b1[0], b2[0])
        y1 = max(b1[1], b2[1])
        x2 = min(b1[2], b2[2])
        y2 = min(b1[3], b2[3])
        
        if x2 < x1 or y2 < y1:
            return 0.0
        
        intersection = (x2 - x1) * (y2 - y1)
        
        # Calculate union
        area1 = (b1[2] - b1[0]) * (b1[3] - b1[1])
        area2 = (b2[2] - b2[0]) * (b2[3] - b2[1])
        union = area1 + area2 - intersection
        
        return intersection / union if union > 0 else 0.0
    
    def _box_to_rect(self, box):
        """Convert PaddleOCR box format to [x1, y1, x2, y2]"""
        xs = [point[0] for point in box]
        ys = [point[1] for point in box]
        return [min(xs), min(ys), max(xs), max(ys)]
    
    def _parse_ocr_output(self, results):
        """Parse OCR output into structured format"""
        lines = []
        boxes = []
        confidences = []
        full_text = []
        
        # Sort results by vertical position (top to bottom)
        sorted_results = sorted(results, key=lambda x: min(p[1] for p in x[0]))
        
        for line in sorted_results:
            box = line[0]
            text_info = line[1]
            text = text_info[0]
            confidence = text_info[1]
            
            lines.append(text)
            boxes.append(box)
            confidences.append(confidence)
            full_text.append(text)
        
        return {
            'full_text': '\n'.join(full_text),
            'lines': lines,
            'boxes': boxes,
            'confidences': confidences
        }
    
    def get_text_at_region(self, image_path: str, bbox: List[int]) -> str:
        """
        Extract text from a specific region
        
        Args:
            image_path: Path to image
            bbox: Bounding box [x1, y1, x2, y2]
            
        Returns:
            Extracted text from the region
        """
        image = cv2.imread(image_path)
        x1, y1, x2, y2 = bbox
        
        # Crop region
        region = image[y1:y2, x1:x2]
        
        # Run OCR on region
        result = self.ocr.ocr(region, cls=True)
        
        # Extract text
        texts = []
        if result and result[0]:
            for line in result[0]:
                texts.append(line[1][0])
        
        return ' '.join(texts)
