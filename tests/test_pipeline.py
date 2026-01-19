#!/usr/bin/env python3
"""
Quick test script for invoice extraction pipeline
"""

import sys
import json
from pathlib import Path

def test_pipeline():
    """Test the extraction pipeline with mock data"""
    
    print("=" * 60)
    print("INVOICE EXTRACTION PIPELINE - TEST")
    print("=" * 60)
    
    # Test imports
    print("\n[1/5] Testing imports...")
    try:
        from utils.ocr_processor import OCRProcessor
        from utils.object_detector import SignatureStampDetector
        from utils.vlm_extractor import VLMExtractor
        from utils.post_processor import PostProcessor
        from utils.confidence_calculator import ConfidenceCalculator
        print("✓ All imports successful")
    except ImportError as e:
        print(f"✗ Import failed: {e}")
        return False
    
    # Test component initialization
    print("\n[2/5] Testing component initialization...")
    try:
        # Test without GPU for compatibility
        ocr = OCRProcessor(use_gpu=False)
        print("  ✓ OCR Processor initialized")
        
        detector = SignatureStampDetector(use_gpu=False)
        print("  ✓ Signature/Stamp Detector initialized")
        
        vlm = VLMExtractor(use_gpu=False)
        print("  ✓ VLM Extractor initialized")
        
        post_proc = PostProcessor()
        print("  ✓ Post-Processor initialized")
        
        conf_calc = ConfidenceCalculator()
        print("  ✓ Confidence Calculator initialized")
        
    except Exception as e:
        print(f"✗ Initialization failed: {e}")
        return False
    
    # Test post-processing with mock data
    print("\n[3/5] Testing post-processing...")
    try:
        mock_fields = {
            'dealer_name': 'ABC Tractors',
            'model_name': 'Mahindra 575',
            'horse_power': 50,
            'asset_cost': 525000,
            'signature': {'present': True, 'bbox': [100, 200, 300, 250]},
            'stamp': {'present': True, 'bbox': [400, 500, 500, 550]}
        }
        
        processed = post_proc.process(mock_fields)
        print("  ✓ Post-processing works")
        print(f"    Dealer: {processed['dealer_name']}")
        print(f"    Model: {processed['model_name']}")
        
    except Exception as e:
        print(f"✗ Post-processing failed: {e}")
        return False
    
    # Test confidence calculation
    print("\n[4/5] Testing confidence calculation...")
    try:
        mock_ocr = {
            'text': 'Sample invoice text',
            'confidences': [0.95, 0.92, 0.88]
        }
        
        mock_vlm = {
            'dealer_name': 'ABC Tractors',
            'model_name': 'Mahindra 575',
            'horse_power': 50,
            'asset_cost': 525000
        }
        
        mock_detections = {
            'signature': {'present': True, 'confidence': 0.85},
            'stamp': {'present': True, 'confidence': 0.90}
        }
        
        confidence = conf_calc.calculate(
            processed,
            mock_ocr,
            mock_vlm,
            mock_detections
        )
        
        print(f"  ✓ Confidence calculation works: {confidence:.2%}")
        
    except Exception as e:
        print(f"✗ Confidence calculation failed: {e}")
        return False
    
    # Test JSON output
    print("\n[5/5] Testing JSON output format...")
    try:
        output = {
            "doc_id": "test_001",
            "fields": processed,
            "confidence": confidence,
            "processing_time_sec": 1.5,
            "cost_estimate_usd": 0.001
        }
        
        json_str = json.dumps(output, indent=2, ensure_ascii=False)
        print("  ✓ JSON output format valid")
        
    except Exception as e:
        print(f"✗ JSON output failed: {e}")
        return False
    
    print("\n" + "=" * 60)
    print("ALL TESTS PASSED! ✓")
    print("=" * 60)
    print("\nPipeline is ready for use.")
    print("Run: python executable.py <input_image.png>")
    print("=" * 60)
    
    return True


if __name__ == "__main__":
    success = test_pipeline()
    sys.exit(0 if success else 1)
