"""
Post-Processor for field validation, normalization, and fuzzy matching
"""

import re
from typing import Dict, List
from rapidfuzz import fuzz, process


class PostProcessor:
    """Post-processing for extracted fields"""
    
    def __init__(self):
        """Initialize post-processor with master data"""
        
        # Load or define master lists
        self.dealer_master = self._load_dealer_master()
        self.model_master = self._load_model_master()
    
    def _load_dealer_master(self) -> List[str]:
        """
        Load dealer master list
        In production, this would be loaded from a file/database
        """
        # Sample dealer names (would be comprehensive in production)
        return [
            "ABC Tractors Pvt Ltd",
            "Mahindra Showroom",
            "John Deere Authorized Dealer",
            "Swaraj Motors",
            "Tractor Junction",
            "Agri Equipment Center",
            "Farm Machinery Traders",
            "कृषि यंत्र केंद्र",  # Hindi
            "ટ્રેક્ટર શોરૂમ",  # Gujarati
        ]
    
    def _load_model_master(self) -> List[str]:
        """
        Load model master list
        In production, this would be loaded from a file/database
        """
        # Sample model names (would be comprehensive in production)
        return [
            "Mahindra 575 DI",
            "Mahindra 475 DI",
            "Mahindra 265 DI",
            "John Deere 5050D",
            "John Deere 5310",
            "Swaraj 744 FE",
            "Swaraj 855 FE",
            "Sonalika DI 745 III",
            "New Holland 3630",
            "Massey Ferguson 241 DI",
        ]
    
    def process(self, fields: Dict) -> Dict:
        """
        Process and validate extracted fields
        
        Args:
            fields: Raw extracted fields
            
        Returns:
            Validated and normalized fields
        """
        processed = {}
        
        # Process dealer name with fuzzy matching
        processed['dealer_name'] = self._process_dealer_name(
            fields.get('dealer_name', '')
        )
        
        # Process model name with exact matching
        processed['model_name'] = self._process_model_name(
            fields.get('model_name', '')
        )
        
        # Process horse power (validation and normalization)
        processed['horse_power'] = self._process_horse_power(
            fields.get('horse_power', 0)
        )
        
        # Process asset cost (validation and normalization)
        processed['asset_cost'] = self._process_asset_cost(
            fields.get('asset_cost', 0)
        )
        
        # Process signature and stamp (passthrough with validation)
        processed['signature'] = self._validate_detection(
            fields.get('signature', {'present': False, 'bbox': []})
        )
        processed['stamp'] = self._validate_detection(
            fields.get('stamp', {'present': False, 'bbox': []})
        )
        
        return processed
    
    def _process_dealer_name(self, dealer_name: str) -> str:
        """
        Process dealer name with fuzzy matching
        
        Args:
            dealer_name: Extracted dealer name
            
        Returns:
            Best matching dealer name from master (if >= 90% match)
        """
        if not dealer_name:
            return ""
        
        # Clean the dealer name
        cleaned = self._clean_text(dealer_name)
        
        if not cleaned:
            return dealer_name
        
        # Fuzzy match against master list
        match = process.extractOne(
            cleaned,
            self.dealer_master,
            scorer=fuzz.token_sort_ratio
        )
        
        if match and match[1] >= 90:  # 90% threshold
            return match[0]
        
        # If no good match, return cleaned original
        return cleaned
    
    def _process_model_name(self, model_name: str) -> str:
        """
        Process model name with exact matching preference
        
        Args:
            model_name: Extracted model name
            
        Returns:
            Best matching model name from master
        """
        if not model_name:
            return ""
        
        # Clean the model name
        cleaned = self._clean_text(model_name)
        
        if not cleaned:
            return model_name
        
        # First try exact match (case insensitive)
        for master_model in self.model_master:
            if cleaned.lower() == master_model.lower():
                return master_model
        
        # If no exact match, try fuzzy match with high threshold
        match = process.extractOne(
            cleaned,
            self.model_master,
            scorer=fuzz.token_sort_ratio
        )
        
        if match and match[1] >= 85:  # High threshold for models
            return match[0]
        
        # Return cleaned original if no good match
        return cleaned
    
    def _process_horse_power(self, horse_power) -> int:
        """
        Validate and normalize horse power
        
        Args:
            horse_power: Extracted HP value
            
        Returns:
            Validated HP value
        """
        try:
            hp = int(horse_power)
            
            # Validate reasonable range for tractors (15-150 HP typically)
            if 15 <= hp <= 150:
                return hp
            
            # If out of range but positive, still return it
            # (edge cases like very small or very large tractors)
            if hp > 0:
                return hp
                
        except (ValueError, TypeError):
            pass
        
        return 0
    
    def _process_asset_cost(self, asset_cost) -> int:
        """
        Validate and normalize asset cost
        
        Args:
            asset_cost: Extracted cost value
            
        Returns:
            Validated cost value
        """
        try:
            cost = int(asset_cost)
            
            # Validate reasonable range for tractors
            # Typically 2,00,000 to 20,00,000 INR
            if 100000 <= cost <= 5000000:
                return cost
            
            # If out of range but positive, still return it
            if cost > 0:
                return cost
                
        except (ValueError, TypeError):
            pass
        
        return 0
    
    def _validate_detection(self, detection: Dict) -> Dict:
        """
        Validate signature/stamp detection
        
        Args:
            detection: Detection result with bbox
            
        Returns:
            Validated detection
        """
        if not isinstance(detection, dict):
            return {'present': False, 'bbox': []}
        
        present = detection.get('present', False)
        bbox = detection.get('bbox', [])
        
        # Validate bbox format
        if present and isinstance(bbox, list) and len(bbox) == 4:
            # Ensure bbox coordinates are valid
            x1, y1, x2, y2 = bbox
            if x2 > x1 and y2 > y1:
                return {
                    'present': True,
                    'bbox': [int(x1), int(y1), int(x2), int(y2)]
                }
        
        return {'present': False, 'bbox': []}
    
    def _clean_text(self, text: str) -> str:
        """
        Clean and normalize text
        
        Args:
            text: Input text
            
        Returns:
            Cleaned text
        """
        if not text:
            return ""
        
        # Remove extra whitespace
        cleaned = ' '.join(text.split())
        
        # Remove special characters but keep vernacular text
        # Keep alphanumeric, spaces, and Unicode characters
        cleaned = re.sub(r'[^\w\s\u0900-\u097F\u0A80-\u0AFF-]', ' ', cleaned)
        
        # Remove extra spaces again
        cleaned = ' '.join(cleaned.split())
        
        return cleaned.strip()
    
    def validate_all_fields(self, fields: Dict) -> bool:
        """
        Check if all required fields are present
        
        Args:
            fields: Processed fields
            
        Returns:
            True if all fields have valid values
        """
        required_checks = [
            bool(fields.get('dealer_name')),
            bool(fields.get('model_name')),
            fields.get('horse_power', 0) > 0,
            fields.get('asset_cost', 0) > 0,
            # Signature and stamp are optional
        ]
        
        return all(required_checks)
