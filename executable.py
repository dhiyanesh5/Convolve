#!/usr/bin/env python3
"""
Invoice Field Extraction Pipeline
Hybrid approach: PaddleOCR + YOLO + Qwen2.5-VL for robust extraction
"""

import sys
import json
import time
import argparse
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

from utils.ocr_processor import OCRProcessor
from utils.object_detector import SignatureStampDetector
from utils.vlm_extractor import VLMExtractor
from utils.post_processor import PostProcessor
from utils.confidence_calculator import ConfidenceCalculator


class InvoiceExtractor:
    """Main pipeline for invoice field extraction"""
    
    def __init__(self, use_gpu=True, verbose=False):
        """
        Initialize the extraction pipeline
        
        Args:
            use_gpu: Whether to use GPU for inference
            verbose: Print detailed logs
        """
        self.verbose = verbose
        self.use_gpu = use_gpu
        
        # Initialize components
        self.log("Initializing OCR processor...")
        self.ocr = OCRProcessor(use_gpu=use_gpu)
        
        self.log("Initializing signature/stamp detector...")
        self.detector = SignatureStampDetector(use_gpu=use_gpu)
        
        self.log("Initializing VLM extractor...")
        self.vlm = VLMExtractor(use_gpu=use_gpu)
        
        self.log("Initializing post-processor...")
        self.post_processor = PostProcessor()
        
        self.log("Initializing confidence calculator...")
        self.confidence_calc = ConfidenceCalculator()
        
        self.log("Pipeline ready!")
    
    def log(self, message):
        """Print log message if verbose mode is on"""
        if self.verbose:
            print(f"[INFO] {message}")
    
    def extract_fields(self, image_path):
        """
        Extract all fields from an invoice image
        
        Args:
            image_path: Path to input PNG image
            
        Returns:
            Dictionary with extracted fields and metadata
        """
        start_time = time.time()
        
        # Validate input
        if not Path(image_path).exists():
            raise FileNotFoundError(f"Image not found: {image_path}")
        
        self.log(f"Processing: {image_path}")
        
        # Step 1: OCR extraction (get text + layout)
        self.log("Running OCR...")
        ocr_result = self.ocr.extract_text(image_path)
        
        # Step 2: Signature and stamp detection
        self.log("Detecting signatures and stamps...")
        detections = self.detector.detect(image_path)
        
        # Step 3: VLM-based extraction (semantic understanding)
        self.log("Running VLM extraction...")
        vlm_result = self.vlm.extract_fields(
            image_path, 
            ocr_text=ocr_result['text'],
            ocr_boxes=ocr_result.get('boxes', [])
        )
        
        # Step 4: Merge results
        self.log("Merging results...")
        merged_fields = self._merge_results(vlm_result, detections, ocr_result)
        
        # Step 5: Post-processing (validation, fuzzy matching, normalization)
        self.log("Post-processing...")
        final_fields = self.post_processor.process(merged_fields)
        
        # Step 6: Calculate confidence
        self.log("Calculating confidence...")
        confidence = self.confidence_calc.calculate(
            final_fields, 
            ocr_result, 
            vlm_result, 
            detections
        )
        
        # Calculate processing time and cost
        processing_time = time.time() - start_time
        cost_estimate = self._estimate_cost(processing_time)
        
        # Build output
        doc_id = Path(image_path).stem
        result = {
            "doc_id": doc_id,
            "fields": {
                "dealer_name": final_fields.get("dealer_name", ""),
                "model_name": final_fields.get("model_name", ""),
                "horse_power": final_fields.get("horse_power", 0),
                "asset_cost": final_fields.get("asset_cost", 0),
                "signature": final_fields.get("signature", {"present": False, "bbox": []}),
                "stamp": final_fields.get("stamp", {"present": False, "bbox": []})
            },
            "confidence": round(confidence, 4),
            "processing_time_sec": round(processing_time, 2),
            "cost_estimate_usd": round(cost_estimate, 6)
        }
        
        self.log(f"Extraction complete! Confidence: {confidence:.2%}")
        return result
    
    def _merge_results(self, vlm_result, detections, ocr_result):
        """Merge results from different components"""
        merged = {}
        
        # Text fields from VLM
        merged['dealer_name'] = vlm_result.get('dealer_name', '')
        merged['model_name'] = vlm_result.get('model_name', '')
        merged['horse_power'] = vlm_result.get('horse_power', 0)
        merged['asset_cost'] = vlm_result.get('asset_cost', 0)
        
        # Visual detections (signature, stamp)
        merged['signature'] = detections.get('signature', {"present": False, "bbox": []})
        merged['stamp'] = detections.get('stamp', {"present": False, "bbox": []})
        
        # Store intermediate results for confidence calculation
        merged['_ocr_backup'] = ocr_result
        merged['_vlm_backup'] = vlm_result
        
        return merged
    
    def _estimate_cost(self, processing_time):
        """
        Estimate inference cost
        Assumptions:
        - GPU: RTX 3090 @ $0.50/hour
        - Components: OCR (free), YOLO (minimal), VLM (main cost)
        """
        # Cost per second of GPU time
        gpu_cost_per_sec = 0.50 / 3600  # $0.50/hour
        
        # Estimate based on processing time
        cost = processing_time * gpu_cost_per_sec * 0.8  # 80% GPU utilization
        
        return max(cost, 0.0001)  # Minimum cost tracking


def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description='Extract fields from invoice images'
    )
    parser.add_argument(
        'input_image',
        type=str,
        help='Path to input PNG image'
    )
    parser.add_argument(
        '-o', '--output',
        type=str,
        default='output.json',
        help='Output JSON file path (default: output.json)'
    )
    parser.add_argument(
        '--no-gpu',
        action='store_true',
        help='Disable GPU usage'
    )
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Verbose output'
    )
    
    args = parser.parse_args()
    
    try:
        # Initialize extractor
        extractor = InvoiceExtractor(
            use_gpu=not args.no_gpu,
            verbose=args.verbose
        )
        
        # Extract fields
        result = extractor.extract_fields(args.input_image)
        
        # Save output
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        
        print(f"✓ Extraction complete!")
        print(f"✓ Output saved to: {args.output}")
        print(f"✓ Confidence: {result['confidence']:.2%}")
        print(f"✓ Processing time: {result['processing_time_sec']:.2f}s")
        
    except Exception as e:
        print(f"✗ Error: {str(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
