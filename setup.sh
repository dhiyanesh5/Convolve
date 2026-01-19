#!/bin/bash
# Setup script for Invoice Extraction Pipeline

echo "================================================"
echo "Invoice Extraction Pipeline - Setup"
echo "================================================"

# Check Python version
echo -e "\n[1/6] Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python version: $python_version"

# Create virtual environment
echo -e "\n[2/6] Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate
echo "✓ Virtual environment created"

# Upgrade pip
echo -e "\n[3/6] Upgrading pip..."
pip install --upgrade pip setuptools wheel
echo "✓ Pip upgraded"

# Install PyTorch (CUDA 11.8 version - adjust based on your CUDA version)
echo -e "\n[4/6] Installing PyTorch..."
echo "Select your platform:"
echo "  1) CUDA 11.8 (NVIDIA GPU)"
echo "  2) CUDA 12.1 (NVIDIA GPU)"
echo "  3) CPU only"
read -p "Enter choice [1-3]: " pytorch_choice

case $pytorch_choice in
    1)
        pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
        ;;
    2)
        pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
        ;;
    3)
        pip install torch torchvision
        ;;
    *)
        echo "Invalid choice, installing CPU version"
        pip install torch torchvision
        ;;
esac
echo "✓ PyTorch installed"

# Install PaddlePaddle
echo -e "\n[5/6] Installing PaddlePaddle..."
if [ "$pytorch_choice" == "3" ]; then
    pip install paddlepaddle
else
    pip install paddlepaddle-gpu
fi
echo "✓ PaddlePaddle installed"

# Install remaining requirements
echo -e "\n[6/6] Installing other dependencies..."
pip install -r requirements.txt
echo "✓ All dependencies installed"

# Create necessary directories
echo -e "\nCreating directory structure..."
mkdir -p data/invoices
mkdir -p data/annotations
mkdir -p models
mkdir -p outputs
mkdir -p logs
echo "✓ Directories created"

# Download models (optional)
echo -e "\nDo you want to download pre-trained models? (y/n)"
read -p "Choice: " download_choice

if [ "$download_choice" == "y" ]; then
    echo "Downloading Qwen2-VL-2B model..."
    python3 -c "
from transformers import Qwen2VLForConditionalGeneration, AutoProcessor
model_name = 'Qwen/Qwen2-VL-2B-Instruct'
processor = AutoProcessor.from_pretrained(model_name, trust_remote_code=True)
model = Qwen2VLForConditionalGeneration.from_pretrained(model_name, trust_remote_code=True)
print('✓ Model downloaded and cached')
"
fi

# Run tests
echo -e "\nDo you want to run tests? (y/n)"
read -p "Choice: " test_choice

if [ "$test_choice" == "y" ]; then
    echo "Running tests..."
    python3 tests/test_pipeline.py
fi

echo -e "\n================================================"
echo "Setup Complete!"
echo "================================================"
echo -e "\nTo activate the environment:"
echo "  source venv/bin/activate"
echo -e "\nTo run the pipeline:"
echo "  python executable.py <input_image.png>"
echo -e "\nTo run EDA:"
echo "  python eda_template.py"
echo "================================================"
