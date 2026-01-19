"""
Exploratory Data Analysis (EDA) Template for Invoice Dataset

This script provides comprehensive EDA for the invoice dataset.
Convert to Jupyter notebook for interactive analysis.

To use:
1. Place your invoice dataset in data/ folder
2. Run: python eda_template.py
3. Or convert to notebook: jupytext --to notebook eda_template.py
"""

import os
import cv2
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from collections import Counter
import json

# Set style
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")


class InvoiceDatasetEDA:
    """Comprehensive EDA for invoice dataset"""
    
    def __init__(self, data_dir='data/invoices'):
        """
        Initialize EDA
        
        Args:
            data_dir: Directory containing invoice images
        """
        self.data_dir = Path(data_dir)
        self.images = list(self.data_dir.glob('*.png')) + \
                     list(self.data_dir.glob('*.jpg'))
        
        print(f"Found {len(self.images)} invoice images")
    
    def analyze_image_properties(self):
        """Analyze basic image properties"""
        
        print("\n" + "="*60)
        print("IMAGE PROPERTIES ANALYSIS")
        print("="*60)
        
        widths = []
        heights = []
        sizes = []
        aspects = []
        channels = []
        
        for img_path in self.images:
            img = cv2.imread(str(img_path))
            if img is not None:
                h, w = img.shape[:2]
                c = img.shape[2] if len(img.shape) == 3 else 1
                
                widths.append(w)
                heights.append(h)
                sizes.append(os.path.getsize(img_path) / 1024)  # KB
                aspects.append(w / h)
                channels.append(c)
        
        # Create DataFrame
        df = pd.DataFrame({
            'width': widths,
            'height': heights,
            'size_kb': sizes,
            'aspect_ratio': aspects,
            'channels': channels
        })
        
        print("\nBasic Statistics:")
        print(df.describe())
        
        # Visualizations
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        
        # Width distribution
        axes[0, 0].hist(widths, bins=30, edgecolor='black')
        axes[0, 0].set_title('Image Width Distribution')
        axes[0, 0].set_xlabel('Width (pixels)')
        axes[0, 0].set_ylabel('Frequency')
        
        # Height distribution
        axes[0, 1].hist(heights, bins=30, edgecolor='black', color='orange')
        axes[0, 1].set_title('Image Height Distribution')
        axes[0, 1].set_xlabel('Height (pixels)')
        axes[0, 1].set_ylabel('Frequency')
        
        # Aspect ratio
        axes[1, 0].hist(aspects, bins=30, edgecolor='black', color='green')
        axes[1, 0].set_title('Aspect Ratio Distribution')
        axes[1, 0].set_xlabel('Aspect Ratio (W/H)')
        axes[1, 0].set_ylabel('Frequency')
        
        # File size
        axes[1, 1].hist(sizes, bins=30, edgecolor='black', color='red')
        axes[1, 1].set_title('File Size Distribution')
        axes[1, 1].set_xlabel('Size (KB)')
        axes[1, 1].set_ylabel('Frequency')
        
        plt.tight_layout()
        plt.savefig('eda_image_properties.png', dpi=300)
        print("\n✓ Saved: eda_image_properties.png")
        
        return df
    
    def analyze_image_quality(self, sample_size=50):
        """Analyze image quality metrics"""
        
        print("\n" + "="*60)
        print("IMAGE QUALITY ANALYSIS")
        print("="*60)
        
        # Sample images
        sample_images = np.random.choice(
            self.images, 
            min(sample_size, len(self.images)),
            replace=False
        )
        
        brightness = []
        contrast = []
        sharpness = []
        
        for img_path in sample_images:
            img = cv2.imread(str(img_path))
            if img is not None:
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                
                # Brightness (mean intensity)
                brightness.append(np.mean(gray))
                
                # Contrast (standard deviation)
                contrast.append(np.std(gray))
                
                # Sharpness (Laplacian variance)
                laplacian = cv2.Laplacian(gray, cv2.CV_64F)
                sharpness.append(laplacian.var())
        
        # Visualizations
        fig, axes = plt.subplots(1, 3, figsize=(18, 5))
        
        axes[0].hist(brightness, bins=20, edgecolor='black')
        axes[0].set_title('Brightness Distribution')
        axes[0].set_xlabel('Mean Intensity')
        
        axes[1].hist(contrast, bins=20, edgecolor='black', color='orange')
        axes[1].set_title('Contrast Distribution')
        axes[1].set_xlabel('Standard Deviation')
        
        axes[2].hist(sharpness, bins=20, edgecolor='black', color='green')
        axes[2].set_title('Sharpness Distribution')
        axes[2].set_xlabel('Laplacian Variance')
        
        plt.tight_layout()
        plt.savefig('eda_image_quality.png', dpi=300)
        print("\n✓ Saved: eda_image_quality.png")
        
        # Quality summary
        print(f"\nQuality Metrics (n={len(sample_images)}):")
        print(f"  Brightness: {np.mean(brightness):.1f} ± {np.std(brightness):.1f}")
        print(f"  Contrast:   {np.mean(contrast):.1f} ± {np.std(contrast):.1f}")
        print(f"  Sharpness:  {np.mean(sharpness):.1f} ± {np.std(sharpness):.1f}")
        
        return {
            'brightness': brightness,
            'contrast': contrast,
            'sharpness': sharpness
        }
    
    def analyze_text_density(self, sample_size=30):
        """Analyze text density in documents"""
        
        print("\n" + "="*60)
        print("TEXT DENSITY ANALYSIS")
        print("="*60)
        
        try:
            from paddleocr import PaddleOCR
            ocr = PaddleOCR(use_angle_cls=True, lang='en', show_log=False)
        except:
            print("PaddleOCR not available, skipping text density analysis")
            return None
        
        sample_images = np.random.choice(
            self.images,
            min(sample_size, len(self.images)),
            replace=False
        )
        
        text_counts = []
        word_counts = []
        
        for img_path in sample_images:
            result = ocr.ocr(str(img_path), cls=True)
            
            if result and result[0]:
                text_lines = len(result[0])
                total_words = sum(len(line[1][0].split()) for line in result[0])
                
                text_counts.append(text_lines)
                word_counts.append(total_words)
        
        # Visualizations
        fig, axes = plt.subplots(1, 2, figsize=(14, 5))
        
        axes[0].hist(text_counts, bins=15, edgecolor='black')
        axes[0].set_title('Text Lines per Document')
        axes[0].set_xlabel('Number of Lines')
        axes[0].set_ylabel('Frequency')
        
        axes[1].hist(word_counts, bins=15, edgecolor='black', color='orange')
        axes[1].set_title('Words per Document')
        axes[1].set_xlabel('Number of Words')
        axes[1].set_ylabel('Frequency')
        
        plt.tight_layout()
        plt.savefig('eda_text_density.png', dpi=300)
        print("\n✓ Saved: eda_text_density.png")
        
        print(f"\nText Density (n={len(sample_images)}):")
        print(f"  Lines per doc: {np.mean(text_counts):.1f} ± {np.std(text_counts):.1f}")
        print(f"  Words per doc: {np.mean(word_counts):.1f} ± {np.std(word_counts):.1f}")
        
        return {
            'text_lines': text_counts,
            'word_counts': word_counts
        }
    
    def visualize_sample_documents(self, n_samples=6):
        """Visualize random sample documents"""
        
        print("\n" + "="*60)
        print("SAMPLE DOCUMENT VISUALIZATION")
        print("="*60)
        
        sample_images = np.random.choice(
            self.images,
            min(n_samples, len(self.images)),
            replace=False
        )
        
        fig, axes = plt.subplots(2, 3, figsize=(18, 12))
        axes = axes.flatten()
        
        for idx, img_path in enumerate(sample_images):
            img = cv2.imread(str(img_path))
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            
            axes[idx].imshow(img_rgb)
            axes[idx].set_title(f'Sample {idx+1}: {img_path.name}')
            axes[idx].axis('off')
        
        plt.tight_layout()
        plt.savefig('eda_sample_documents.png', dpi=300)
        print("\n✓ Saved: eda_sample_documents.png")
    
    def generate_summary_report(self):
        """Generate comprehensive summary report"""
        
        print("\n" + "="*60)
        print("DATASET SUMMARY REPORT")
        print("="*60)
        
        report = {
            'total_documents': len(self.images),
            'file_formats': Counter([img.suffix for img in self.images]),
        }
        
        print(f"\nTotal Documents: {report['total_documents']}")
        print(f"File Formats: {dict(report['file_formats'])}")
        
        # Save report
        with open('eda_summary.json', 'w') as f:
            json.dump(report, f, indent=2)
        
        print("\n✓ Saved: eda_summary.json")
        
        return report


def main():
    """Run comprehensive EDA"""
    
    print("="*60)
    print("INVOICE DATASET - EXPLORATORY DATA ANALYSIS")
    print("="*60)
    
    # Initialize EDA
    eda = InvoiceDatasetEDA(data_dir='data/invoices')
    
    # Run analyses
    print("\n[1/5] Analyzing image properties...")
    eda.analyze_image_properties()
    
    print("\n[2/5] Analyzing image quality...")
    eda.analyze_image_quality(sample_size=50)
    
    print("\n[3/5] Analyzing text density...")
    eda.analyze_text_density(sample_size=30)
    
    print("\n[4/5] Visualizing sample documents...")
    eda.visualize_sample_documents(n_samples=6)
    
    print("\n[5/5] Generating summary report...")
    eda.generate_summary_report()
    
    print("\n" + "="*60)
    print("EDA COMPLETE!")
    print("="*60)
    print("\nGenerated files:")
    print("  • eda_image_properties.png")
    print("  • eda_image_quality.png")
    print("  • eda_text_density.png")
    print("  • eda_sample_documents.png")
    print("  • eda_summary.json")
    print("="*60)


if __name__ == "__main__":
    main()
