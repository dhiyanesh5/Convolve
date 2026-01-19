# System Architecture

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         INPUT LAYER                                 │
│                                                                     │
│                    PNG/JPG Invoice Image                           │
│                   (Multilingual, Variable Quality)                 │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    PREPROCESSING LAYER                              │
│                                                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐            │
│  │  Denoising   │  │ Binarization │  │  Deskewing   │            │
│  └──────────────┘  └──────────────┘  └──────────────┘            │
└────────────────────────────┬────────────────────────────────────────┘
                             │
              ┌──────────────┴──────────────┐
              │                             │
              ▼                             ▼
┌─────────────────────────┐    ┌──────────────────────────┐
│   TEXT EXTRACTION       │    │   VISUAL DETECTION       │
│   (OCR Branch)          │    │   (Object Detection)     │
│                         │    │                          │
│  PaddleOCR Engine       │    │  Computer Vision         │
│  ├─ English Model       │    │  Heuristics              │
│  ├─ Hindi Model         │    │  (or YOLOv8)             │
│  └─ Layout Analysis     │    │                          │
│                         │    │  ├─ Signature Detection  │
│  Output:                │    │  └─ Stamp Detection      │
│  • Text with coords     │    │                          │
│  • Confidence scores    │    │  Output:                 │
│  • Language detection   │    │  • Bounding boxes        │
└────────┬────────────────┘    └──────────┬───────────────┘
         │                                │
         │                                │
         └────────────┬───────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────────┐
│                  SEMANTIC UNDERSTANDING LAYER                       │
│                                                                     │
│                   Qwen2.5-VL-2B Vision-Language Model              │
│                                                                     │
│  Input:                                                            │
│  ├─ Original Image                                                │
│  ├─ OCR Text                                                      │
│  └─ Detected Regions                                              │
│                                                                     │
│  Processing:                                                       │
│  ├─ Visual Understanding                                          │
│  ├─ Layout Context                                                │
│  ├─ Semantic Reasoning                                            │
│  └─ Field Mapping                                                 │
│                                                                     │
│  Output:                                                           │
│  ├─ Dealer Name (raw)                                             │
│  ├─ Model Name (raw)                                              │
│  ├─ Horse Power (raw)                                             │
│  └─ Asset Cost (raw)                                              │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    POST-PROCESSING LAYER                            │
│                                                                     │
│  ┌──────────────────┐  ┌──────────────────┐  ┌─────────────────┐ │
│  │ Fuzzy Matching   │  │  Validation      │  │  Normalization  │ │
│  │                  │  │                  │  │                 │ │
│  │ • Dealer vs      │  │ • Range checks   │  │ • Clean text    │ │
│  │   Master (90%)   │  │ • Format checks  │  │ • Format nums   │ │
│  │ • Model vs       │  │ • Bbox validity  │  │ • Standardize   │ │
│  │   Master (exact) │  │                  │  │                 │ │
│  └──────────────────┘  └──────────────────┘  └─────────────────┘ │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│                 CONFIDENCE CALCULATION LAYER                        │
│                                                                     │
│  Weighted Scoring:                                                 │
│  ├─ OCR Confidence (20%)                                           │
│  ├─ VLM Confidence (30%)                                           │
│  ├─ Detection Confidence (20%)                                     │
│  ├─ Field Completeness (15%)                                       │
│  └─ Validation Score (15%)                                         │
│                                                                     │
│  Output: Overall Confidence Score (0-1)                            │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│                       OUTPUT LAYER                                  │
│                                                                     │
│                      Structured JSON                                │
│  {                                                                 │
│    "doc_id": "invoice_001",                                        │
│    "fields": {                                                     │
│      "dealer_name": "ABC Tractors Pvt Ltd",                        │
│      "model_name": "Mahindra 575 DI",                              │
│      "horse_power": 50,                                            │
│      "asset_cost": 525000,                                         │
│      "signature": {"present": true, "bbox": [...]},                │
│      "stamp": {"present": true, "bbox": [...]}                     │
│    },                                                              │
│    "confidence": 0.94,                                             │
│    "processing_time_sec": 4.2,                                     │
│    "cost_estimate_usd": 0.002                                      │
│  }                                                                 │
└─────────────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. OCR Processor

**Technology**: PaddleOCR v2.7+

**Models Used**:
- English OCR model (primary)
- Hindi OCR model (vernacular support)
- Text angle classifier

**Processing Pipeline**:
1. Image enhancement (denoising, contrast adjustment)
2. Text detection (DB algorithm)
3. Text recognition (CRNN-based)
4. Post-processing (NMS, deduplication)

**Output**:
- Text strings with bounding boxes
- Confidence scores per detection
- Layout structure preservation

**VRAM**: ~500MB
**Latency**: ~1-2 seconds

---

### 2. Object Detector

**Technology**: Computer Vision Heuristics (YOLOv8 ready)

**Current Implementation**:
- Edge detection for signatures
- Morphological operations for stamps
- Contour analysis and filtering

**Future Enhancement**:
- YOLOv8-small model
- Fine-tuned on annotated data
- Classes: [signature, stamp]

**Output**:
- Detection presence (boolean)
- Bounding boxes [x1, y1, x2, y2]
- Confidence scores

**VRAM**: ~20MB (heuristics), ~200MB (YOLO)
**Latency**: ~0.5 seconds

---

### 3. VLM Extractor

**Technology**: Qwen2.5-VL-2B-Instruct

**Architecture**:
- Vision Transformer encoder
- Language model decoder
- Cross-modal attention

**Processing**:
1. Image encoding (visual features)
2. Text encoding (OCR text as context)
3. Cross-modal fusion
4. Structured field generation

**Prompt Engineering**:
- Task-specific instructions
- Few-shot examples (optional)
- JSON output format specification

**Output**:
- Dealer name (multilingual)
- Model name
- Horse power (numeric)
- Asset cost (numeric)

**VRAM**: ~4-6GB (FP16)
**Latency**: ~2-3 seconds

---

### 4. Post-Processor

**Technology**: RapidFuzz + Custom Validation

**Operations**:

**4.1 Fuzzy Matching**:
- Algorithm: Token Sort Ratio
- Threshold: 90% for dealer names
- Threshold: 85% for model names
- Master list lookup

**4.2 Validation**:
- Horse Power: 15-150 range check
- Asset Cost: 100K-5M range check
- BBox: Format and coordinate validation

**4.3 Normalization**:
- Text cleaning (whitespace, special chars)
- Number extraction
- Format standardization

**Output**:
- Validated and normalized fields
- Matched to master lists where applicable

**Latency**: ~0.1 seconds

---

### 5. Confidence Calculator

**Scoring Algorithm**:

```
Total_Confidence = Σ(Weight_i × Score_i)

where:
  Score_OCR = avg(OCR_confidences)
  Score_VLM = field_completeness(VLM_output)
  Score_Detection = avg(detection_confidences)
  Score_Completeness = num_fields_found / total_fields
  Score_Validation = validation_passed_percentage
```

**Weights**:
- OCR: 20%
- VLM: 30%
- Detection: 20%
- Completeness: 15%
- Validation: 15%

**Output**: Confidence score (0.0-1.0)

**Latency**: <0.1 seconds

---

## Data Flow

### Forward Pass (Extraction)

```
Image → Preprocessing → OCR + Detection → VLM → Post-processing → Confidence → JSON
  (PNG)   (Enhanced)    (Text+BBox)    (Fields)   (Validated)     (Score)    (Output)
```

### Timing Breakdown

| Component | Time (sec) | % Total |
|-----------|------------|---------|
| Preprocessing | 0.2 | 4% |
| OCR | 1.5 | 30% |
| Detection | 0.5 | 10% |
| VLM | 2.5 | 50% |
| Post-processing | 0.1 | 2% |
| Confidence | 0.1 | 2% |
| I/O | 0.1 | 2% |
| **Total** | **5.0** | **100%** |

---

## Resource Requirements

### GPU Memory (VRAM)

| Component | VRAM |
|-----------|------|
| PaddleOCR | 500 MB |
| YOLO (optional) | 200 MB |
| Qwen2.5-VL-2B | 4-6 GB |
| Workspace | 1-2 GB |
| **Total** | **6-8 GB** |

**Fits comfortably in 16GB VRAM constraint**

### CPU (if no GPU)

- RAM: 8-16 GB
- Cores: 4+ recommended
- Processing time: 15-25 seconds per doc

---

## Scalability

### Single GPU (16GB VRAM)

- **Sequential**: ~400-500 docs/hour
- **Batch (size=2)**: ~600-800 docs/hour

### Multi-GPU

- **Linear scaling**: N GPUs → N × throughput
- **4 GPUs**: ~2000-3000 docs/hour

### Cost Optimization

**Per Document**:
- GPU time: 5 seconds
- GPU cost: $0.50/hour → ~$0.002/doc
- Target: <$0.01 ✓

**Optimizations**:
- Use INT8 quantization: 40% faster
- Batch processing: 30% cost reduction
- CPU offloading for OCR: Save VRAM

---

## Failure Modes & Mitigation

| Failure Mode | Mitigation |
|--------------|------------|
| Poor handwriting | VLM fallback + manual review |
| Missing stamp/signature | Partial credit in scoring |
| Language mix | Dual OCR models |
| Low image quality | Preprocessing enhancement |
| Model not in master | Return cleaned extraction |

---

## Future Enhancements

### Short-term
- [ ] Fine-tune YOLO on annotated data
- [ ] Implement batch processing
- [ ] Add more vernacular languages

### Medium-term
- [ ] Deploy as REST API
- [ ] Build annotation tool
- [ ] Implement active learning

### Long-term
- [ ] Train custom LayoutLM
- [ ] Scale to 10K+ docs/day
- [ ] Multi-modal ensemble
