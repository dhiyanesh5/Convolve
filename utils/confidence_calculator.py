"""
Confidence Score Calculator
Calculates overall confidence based on multiple signals
"""

from typing import Dict, List
import numpy as np


class ConfidenceCalculator:
    """Calculate extraction confidence scores"""
    
    def __init__(self):
        """Initialize confidence calculator"""
        
        # Weights for different confidence signals
        self.weights = {
            'ocr_confidence': 0.2,
            'vlm_confidence': 0.3,
            'detection_confidence': 0.2,
            'field_completeness': 0.15,
            'validation_passed': 0.15
        }
    
    def calculate(self, fields: Dict, ocr_result: Dict, 
                 vlm_result: Dict, detections: Dict) -> float:
        """
        Calculate overall confidence score
        
        Args:
            fields: Final extracted fields
            ocr_result: OCR results
            vlm_result: VLM extraction results
            detections: Signature/stamp detections
            
        Returns:
            Confidence score between 0 and 1
        """
        scores = {}
        
        # 1. OCR Confidence
        scores['ocr_confidence'] = self._calculate_ocr_confidence(ocr_result)
        
        # 2. VLM Confidence (if available)
        scores['vlm_confidence'] = self._calculate_vlm_confidence(vlm_result)
        
        # 3. Detection Confidence
        scores['detection_confidence'] = self._calculate_detection_confidence(detections)
        
        # 4. Field Completeness
        scores['field_completeness'] = self._calculate_field_completeness(fields)
        
        # 5. Validation Score
        scores['validation_passed'] = self._calculate_validation_score(fields)
        
        # Weighted average
        total_confidence = sum(
            scores[key] * self.weights[key] 
            for key in scores
        )
        
        return min(max(total_confidence, 0.0), 1.0)
    
    def _calculate_ocr_confidence(self, ocr_result: Dict) -> float:
        """
        Calculate confidence from OCR results
        
        Args:
            ocr_result: OCR output with confidence scores
            
        Returns:
            Average OCR confidence
        """
        confidences = ocr_result.get('confidences', [])
        
        if not confidences:
            return 0.5  # Neutral if no confidence scores
        
        # Average OCR confidence
        avg_confidence = np.mean(confidences)
        
        return float(avg_confidence)
    
    def _calculate_vlm_confidence(self, vlm_result: Dict) -> float:
        """
        Calculate confidence from VLM extraction
        
        Args:
            vlm_result: VLM extraction results
            
        Returns:
            VLM confidence score
        """
        # Check if VLM provided explicit confidence
        if 'confidence' in vlm_result:
            return float(vlm_result['confidence'])
        
        # Otherwise, infer based on field quality
        score = 0.0
        fields_found = 0
        
        if vlm_result.get('dealer_name'):
            fields_found += 1
            score += 0.25
        
        if vlm_result.get('model_name'):
            fields_found += 1
            score += 0.25
        
        if vlm_result.get('horse_power', 0) > 0:
            fields_found += 1
            score += 0.25
        
        if vlm_result.get('asset_cost', 0) > 0:
            fields_found += 1
            score += 0.25
        
        return score
    
    def _calculate_detection_confidence(self, detections: Dict) -> float:
        """
        Calculate confidence from object detection
        
        Args:
            detections: Signature and stamp detections
            
        Returns:
            Detection confidence score
        """
        score = 0.0
        
        signature = detections.get('signature', {})
        stamp = detections.get('stamp', {})
        
        # Signature confidence
        if signature.get('present', False):
            sig_conf = signature.get('confidence', 0.7)  # Default if not provided
            score += sig_conf * 0.5
        else:
            score += 0.3  # Partial credit if not found (not all docs have signatures)
        
        # Stamp confidence
        if stamp.get('present', False):
            stamp_conf = stamp.get('confidence', 0.7)  # Default if not provided
            score += stamp_conf * 0.5
        else:
            score += 0.3  # Partial credit if not found
        
        return min(score, 1.0)
    
    def _calculate_field_completeness(self, fields: Dict) -> float:
        """
        Calculate completeness of extracted fields
        
        Args:
            fields: Final extracted fields
            
        Returns:
            Completeness score (0-1)
        """
        score = 0.0
        
        # Each required field contributes to score
        if fields.get('dealer_name'):
            score += 0.25
        
        if fields.get('model_name'):
            score += 0.25
        
        if fields.get('horse_power', 0) > 0:
            score += 0.25
        
        if fields.get('asset_cost', 0) > 0:
            score += 0.25
        
        return score
    
    def _calculate_validation_score(self, fields: Dict) -> float:
        """
        Calculate validation score based on field reasonableness
        
        Args:
            fields: Final extracted fields
            
        Returns:
            Validation score (0-1)
        """
        score = 1.0
        
        # Check if fields are reasonable
        
        # Horse power should be in typical range
        hp = fields.get('horse_power', 0)
        if hp > 0:
            if not (10 <= hp <= 200):  # Outside typical tractor HP range
                score -= 0.2
        else:
            score -= 0.25
        
        # Asset cost should be in reasonable range
        cost = fields.get('asset_cost', 0)
        if cost > 0:
            if not (50000 <= cost <= 10000000):  # Outside typical tractor cost
                score -= 0.2
        else:
            score -= 0.25
        
        # Dealer name should have minimum length
        dealer = fields.get('dealer_name', '')
        if len(dealer) < 3:
            score -= 0.15
        
        # Model name should have minimum length
        model = fields.get('model_name', '')
        if len(model) < 3:
            score -= 0.15
        
        return max(score, 0.0)
    
    def get_field_confidences(self, fields: Dict, ocr_result: Dict,
                             vlm_result: Dict) -> Dict[str, float]:
        """
        Get individual confidence scores for each field
        
        Args:
            fields: Extracted fields
            ocr_result: OCR results
            vlm_result: VLM results
            
        Returns:
            Dictionary with per-field confidence scores
        """
        confidences = {}
        
        # Dealer name confidence
        dealer = fields.get('dealer_name', '')
        if dealer:
            # Higher confidence if found in both OCR and VLM
            in_ocr = dealer.lower() in ocr_result.get('text', '').lower()
            in_vlm = dealer == vlm_result.get('dealer_name', '')
            
            if in_ocr and in_vlm:
                confidences['dealer_name'] = 0.95
            elif in_ocr or in_vlm:
                confidences['dealer_name'] = 0.75
            else:
                confidences['dealer_name'] = 0.60
        else:
            confidences['dealer_name'] = 0.0
        
        # Model name confidence
        model = fields.get('model_name', '')
        if model:
            in_ocr = model.lower() in ocr_result.get('text', '').lower()
            in_vlm = model == vlm_result.get('model_name', '')
            
            if in_ocr and in_vlm:
                confidences['model_name'] = 0.95
            elif in_ocr or in_vlm:
                confidences['model_name'] = 0.75
            else:
                confidences['model_name'] = 0.60
        else:
            confidences['model_name'] = 0.0
        
        # Horse power confidence
        hp = fields.get('horse_power', 0)
        if hp > 0 and 15 <= hp <= 150:
            confidences['horse_power'] = 0.90
        elif hp > 0:
            confidences['horse_power'] = 0.70
        else:
            confidences['horse_power'] = 0.0
        
        # Asset cost confidence
        cost = fields.get('asset_cost', 0)
        if cost > 0 and 100000 <= cost <= 5000000:
            confidences['asset_cost'] = 0.90
        elif cost > 0:
            confidences['asset_cost'] = 0.70
        else:
            confidences['asset_cost'] = 0.0
        
        return confidences
