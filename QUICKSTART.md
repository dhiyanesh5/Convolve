# Quick Start Guide

## 🚀 Get Started in 5 Minutes

### Step 1: Setup Environment

```bash
# Clone the repository (or extract the ZIP)
cd invoice_extraction_pipeline

# Run setup script
bash setup.sh

# Or manual setup:
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Step 2: Process Your First Invoice

```bash
# Activate environment
source venv/bin/activate

# Run extraction on a single invoice
python executable.py path/to/invoice.png

# Output will be saved as output.json
```

### Step 3: Check the Results

```bash
# View the output
cat output.json
```

Expected output:
```json
{
  "doc_id": "invoice_001",
  "fields": {
    "dealer_name": "ABC Tractors Pvt Ltd",
    "model_name": "Mahindra 575 DI",
    "horse_power": 50,
    "asset_cost": 525000,
    "signature": {"present": true, "bbox": [100, 200, 300, 250]},
    "stamp": {"present": true, "bbox": [400, 500, 500, 550]}
  },
  "confidence": 0.94,
  "processing_time_sec": 4.2,
  "cost_estimate_usd": 0.002
}
```

## 📊 Run EDA on Your Dataset

```bash
# Place your invoice images in data/invoices/
mkdir -p data/invoices
cp your_invoices/*.png data/invoices/

# Run EDA
python eda_template.py

# View generated visualizations
ls eda_*.png
```

## 🔧 Advanced Usage

### Batch Processing

```python
from executable import InvoiceExtractor
from pathlib import Path
import json

# Initialize once
extractor = InvoiceExtractor(use_gpu=True)

# Process multiple invoices
invoice_dir = Path('data/invoices')
results = []

for img_path in invoice_dir.glob('*.png'):
    result = extractor.extract_fields(str(img_path))
    results.append(result)
    
    # Save individual result
    output_path = f"outputs/{img_path.stem}.json"
    with open(output_path, 'w') as f:
        json.dump(result, f, indent=2)

# Save batch results
with open('outputs/batch_results.json', 'w') as f:
    json.dump(results, f, indent=2)
```

### Custom Configuration

```python
from executable import InvoiceExtractor

# CPU-only mode
extractor = InvoiceExtractor(use_gpu=False, verbose=True)

# Process with custom output path
result = extractor.extract_fields(
    'invoice.png'
)

# Access individual fields
dealer = result['fields']['dealer_name']
model = result['fields']['model_name']
confidence = result['confidence']

print(f"Dealer: {dealer}")
print(f"Model: {model}")
print(f"Confidence: {confidence:.2%}")
```

## 🎯 Tips for Best Results

### 1. Image Quality
- **Resolution**: Minimum 800x600, recommended 1200x1600
- **Format**: PNG or JPG (PNG preferred)
- **Orientation**: Ensure document is upright

### 2. Preprocessing (if needed)

```python
import cv2

# Enhance image before processing
img = cv2.imread('invoice.png')

# Increase contrast
enhanced = cv2.convertScaleAbs(img, alpha=1.2, beta=10)

# Save enhanced version
cv2.imwrite('invoice_enhanced.png', enhanced)

# Process enhanced version
result = extractor.extract_fields('invoice_enhanced.png')
```

### 3. Handling Low Confidence

```python
result = extractor.extract_fields('invoice.png')

if result['confidence'] < 0.85:
    print("⚠️ Low confidence, manual review recommended")
    print(f"Confidence: {result['confidence']:.2%}")
    
    # Flag for review
    result['needs_review'] = True
```

## 🐛 Troubleshooting

### Issue: CUDA Out of Memory

**Solution**:
```bash
# Use CPU mode
python executable.py invoice.png --no-gpu
```

### Issue: PaddleOCR errors

**Solution**:
```bash
# Reinstall PaddleOCR
pip uninstall paddleocr paddlepaddle-gpu
pip install paddleocr paddlepaddle-gpu --break-system-packages
```

### Issue: Low accuracy

**Solutions**:
1. Check image quality (brightness, contrast, resolution)
2. Ensure document is properly oriented
3. Try preprocessing the image
4. Verify language settings

### Issue: Model download failed

**Solution**:
```bash
# Download model manually
python -c "
from transformers import Qwen2VLForConditionalGeneration, AutoProcessor
model = Qwen2VLForConditionalGeneration.from_pretrained('Qwen/Qwen2-VL-2B-Instruct')
"
```

## 📈 Performance Optimization

### For Speed

```python
# Use smaller VLM model (if available)
# Or use rule-based extraction only

# Disable VLM for faster processing (lower accuracy)
from utils.vlm_extractor import VLMExtractor

vlm = VLMExtractor(use_gpu=True)
vlm.model_loaded = False  # Force fallback to rules
```

### For Accuracy

```python
# Use full pipeline with all components
# Ensure good image quality
# Fine-tune thresholds in post_processor.py

# Example: Adjust fuzzy match threshold
from utils.post_processor import PostProcessor

post_proc = PostProcessor()
# Modify _process_dealer_name to use higher threshold
```

### For Batch Processing

```python
# Process in parallel (requires more VRAM)
from concurrent.futures import ThreadPoolExecutor
from executable import InvoiceExtractor

def process_invoice(img_path):
    extractor = InvoiceExtractor(use_gpu=True)
    return extractor.extract_fields(str(img_path))

# Process 4 at a time (adjust based on VRAM)
with ThreadPoolExecutor(max_workers=4) as executor:
    results = list(executor.map(process_invoice, image_paths))
```

## 📝 Next Steps

1. **Annotate Ground Truth**: Create manual annotations for evaluation
2. **Fine-tune Models**: Train YOLO on your specific data
3. **Expand Master Lists**: Add more dealers and models
4. **Deploy**: Set up as API service or web app

## 🆘 Need Help?

- Check the full README.md for detailed documentation
- Review the code comments for implementation details
- Run tests: `python tests/test_pipeline.py`
- Check error logs in `logs/` directory

## 📧 Support

For issues or questions, please contact your team lead or check the main README.
