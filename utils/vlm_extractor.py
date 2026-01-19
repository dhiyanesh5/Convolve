"""
VLM-based Field Extractor using Qwen2.5-VL
Provides semantic understanding for invoice field extraction
"""

import json
import re
from typing import Dict, List
from PIL import Image
import torch


class VLMExtractor:
    """Vision Language Model for semantic field extraction"""
    
    def __init__(self, use_gpu=True):
        """
        Initialize VLM model
        
        Args:
            use_gpu: Whether to use GPU acceleration
        """
        self.use_gpu = use_gpu and torch.cuda.is_available()
        self.device = 'cuda' if self.use_gpu else 'cpu'
        
        # Load Qwen2.5-VL-2B model (fits in 16GB VRAM)
        self._load_model()
    
    def _load_model(self):
        """Load Qwen2.5-VL model"""
        try:
            from transformers import Qwen2VLForConditionalGeneration, AutoProcessor
            
            model_name = "Qwen/Qwen2-VL-2B-Instruct"
            
            self.processor = AutoProcessor.from_pretrained(
                model_name,
                trust_remote_code=True
            )
            
            self.model = Qwen2VLForConditionalGeneration.from_pretrained(
                model_name,
                torch_dtype=torch.float16 if self.use_gpu else torch.float32,
                device_map="auto" if self.use_gpu else None,
                trust_remote_code=True
            )
            
            if not self.use_gpu:
                self.model = self.model.to('cpu')
            
            self.model.eval()
            self.model_loaded = True
            
        except Exception as e:
            print(f"Warning: Could not load Qwen2-VL model: {e}")
            print("Falling back to rule-based extraction")
            self.model_loaded = False
    
    def extract_fields(self, image_path: str, ocr_text: str = "", 
                      ocr_boxes: List = None) -> Dict:
        """
        Extract invoice fields using VLM
        
        Args:
            image_path: Path to invoice image
            ocr_text: OCR extracted text (optional, helps VLM)
            ocr_boxes: OCR bounding boxes (optional)
            
        Returns:
            Dictionary with extracted fields
        """
        if self.model_loaded:
            return self._extract_with_vlm(image_path, ocr_text, ocr_boxes)
        else:
            return self._extract_with_rules(ocr_text)
    
    def _extract_with_vlm(self, image_path: str, ocr_text: str, 
                         ocr_boxes: List) -> Dict:
        """Extract fields using VLM model"""
        
        # Create extraction prompt
        prompt = self._build_extraction_prompt(ocr_text)
        
        # Load image
        image = Image.open(image_path).convert('RGB')
        
        # Prepare inputs
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": image},
                    {"type": "text", "text": prompt}
                ]
            }
        ]
        
        # Prepare for inference
        text = self.processor.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        
        inputs = self.processor(
            text=[text],
            images=[image],
            padding=True,
            return_tensors="pt"
        )
        
        inputs = inputs.to(self.device)
        
        # Generate
        with torch.no_grad():
            output_ids = self.model.generate(
                **inputs,
                max_new_tokens=512,
                do_sample=False
            )
        
        # Decode output
        generated_text = self.processor.batch_decode(
            output_ids,
            skip_special_tokens=True,
            clean_up_tokenization_spaces=False
        )[0]
        
        # Parse JSON output
        fields = self._parse_vlm_output(generated_text)
        
        return fields
    
    def _build_extraction_prompt(self, ocr_text: str) -> str:
        """Build prompt for VLM extraction"""
        
        prompt = f"""You are analyzing a tractor invoice/quotation document. Extract the following fields accurately:

1. **Dealer Name**: The name of the dealer/showroom (may be in English, Hindi, or Gujarati)
2. **Model Name**: The exact tractor model name (e.g., "Mahindra 575 DI", "John Deere 5050D")
3. **Horse Power**: The tractor's horsepower as a number (extract just the numeric value)
4. **Asset Cost**: The total price/cost as a number (extract just digits, no currency symbols)

"""
        
        if ocr_text:
            prompt += f"""
OCR Text (for reference):
{ocr_text[:1000]}  

"""
        
        prompt += """
Return your answer ONLY as a JSON object with this exact format:
{
  "dealer_name": "extracted dealer name",
  "model_name": "extracted model name",
  "horse_power": numeric_value,
  "asset_cost": numeric_value
}

Important:
- If a field is not found, use empty string "" for text or 0 for numbers
- For horse power, extract only the number (e.g., "50 HP" → 50)
- For asset cost, extract only digits (e.g., "₹5,25,000" → 525000)
- Dealer name can be in vernacular languages - keep original script
- Be precise with model names - they must match exactly

JSON output:"""
        
        return prompt
    
    def _parse_vlm_output(self, output_text: str) -> Dict:
        """Parse VLM JSON output"""
        
        try:
            # Extract JSON from output
            json_match = re.search(r'\{[^}]+\}', output_text, re.DOTALL)
            
            if json_match:
                json_str = json_match.group(0)
                fields = json.loads(json_str)
                
                # Validate and clean fields
                return {
                    'dealer_name': str(fields.get('dealer_name', '')),
                    'model_name': str(fields.get('model_name', '')),
                    'horse_power': self._extract_number(fields.get('horse_power', 0)),
                    'asset_cost': self._extract_number(fields.get('asset_cost', 0))
                }
            else:
                return self._extract_with_rules(output_text)
                
        except Exception as e:
            print(f"Warning: Failed to parse VLM output: {e}")
            return self._extract_with_rules(output_text)
    
    def _extract_with_rules(self, text: str) -> Dict:
        """
        Fallback extraction using rule-based patterns
        """
        fields = {
            'dealer_name': '',
            'model_name': '',
            'horse_power': 0,
            'asset_cost': 0
        }
        
        if not text:
            return fields
        
        # Extract dealer name (look for common patterns)
        dealer_patterns = [
            r'(?:dealer|showroom|company|firm)[\s:]+([A-Za-z\s]+(?:pvt|ltd|limited|traders|motors)?)',
            r'([A-Z][a-z]+\s+(?:Tractors|Motors|Agencies|Traders|Showroom))',
        ]
        
        for pattern in dealer_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                fields['dealer_name'] = match.group(1).strip()
                break
        
        # Extract model name (common tractor brands and models)
        model_patterns = [
            r'(Mahindra\s+[A-Z0-9\s]+(?:DI|XP)?)',
            r'(John\s+Deere\s+[0-9]+[A-Z]*)',
            r'(Swaraj\s+[0-9]+)',
            r'(Sonalika\s+[A-Z0-9\s]+)',
            r'(New\s+Holland\s+[A-Z0-9\s]+)',
            r'(?:Model|model)[\s:]+([A-Za-z0-9\s]+)',
        ]
        
        for pattern in model_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                fields['model_name'] = match.group(1).strip()
                break
        
        # Extract horse power
        hp_patterns = [
            r'(\d+)\s*(?:HP|hp|horsepower|horse\s*power)',
            r'(?:HP|hp)[\s:]*(\d+)',
        ]
        
        for pattern in hp_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                fields['horse_power'] = int(match.group(1))
                break
        
        # Extract asset cost (look for largest number, likely the price)
        cost_patterns = [
            r'(?:total|price|cost|amount)[\s:]*[₹Rs.\s]*([0-9,]+)',
            r'[₹Rs.]\s*([0-9,]+)',
        ]
        
        for pattern in cost_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                cost_str = match.group(1).replace(',', '')
                try:
                    fields['asset_cost'] = int(cost_str)
                    break
                except:
                    pass
        
        # If no cost found, try to find the largest number
        if fields['asset_cost'] == 0:
            numbers = re.findall(r'\b([0-9,]+)\b', text)
            if numbers:
                max_num = 0
                for num_str in numbers:
                    try:
                        num = int(num_str.replace(',', ''))
                        if num > max_num and num > 10000:  # Likely a price
                            max_num = num
                    except:
                        pass
                fields['asset_cost'] = max_num
        
        return fields
    
    def _extract_number(self, value) -> int:
        """Extract numeric value from various formats"""
        if isinstance(value, (int, float)):
            return int(value)
        
        if isinstance(value, str):
            # Remove currency symbols and commas
            cleaned = re.sub(r'[₹Rs.,\s]', '', value)
            
            # Extract first number
            match = re.search(r'\d+', cleaned)
            if match:
                return int(match.group(0))
        
        return 0
