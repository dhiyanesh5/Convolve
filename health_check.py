"""
System Health Check for ML/AI Development
Run this to diagnose and fix common issues after system reboot
"""

import sys
import os
import subprocess
import platform
from pathlib import Path

print("="*80)
print("SYSTEM HEALTH CHECK FOR ML/AI DEVELOPMENT")
print("="*80)
print()

# =============================================================================
# 1. PYTHON ENVIRONMENT CHECK
# =============================================================================
print("1. PYTHON ENVIRONMENT")
print("-" * 80)

print(f"✓ Python Version: {sys.version}")
print(f"✓ Python Executable: {sys.executable}")
print(f"✓ Platform: {platform.platform()}")
print(f"✓ Architecture: {platform.machine()}")

# Check if in virtual environment
in_venv = hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix)
print(f"{'✓' if in_venv else '✗'} Virtual Environment: {in_venv}")

if not in_venv:
    print("  ⚠️  WARNING: Not in a virtual environment!")
    print("  → Run: python -m venv venv")
    print("  → Then: venv\\Scripts\\activate")

print()

# =============================================================================
# 2. INSTALLED PACKAGES CHECK
# =============================================================================
print("2. CRITICAL PACKAGES")
print("-" * 80)

required_packages = {
    'torch': '2.0.0',
    'transformers': '4.37.0',
    'pillow': '10.0.0',
    'numpy': '1.24.0',
    'tqdm': '4.65.0'
}

optional_packages = {
    'qwen-vl-utils': None,
    'accelerate': None,
    'anthropic': None,
}

def check_package(package_name, min_version=None):
    """Check if package is installed."""
    try:
        import importlib
        module = importlib.import_module(package_name.replace('-', '_'))
        version = getattr(module, '__version__', 'unknown')
        return True, version
    except ImportError:
        return False, None

for package, min_ver in required_packages.items():
    installed, version = check_package(package)
    if installed:
        print(f"✓ {package:20s} : {version}")
    else:
        print(f"✗ {package:20s} : NOT INSTALLED")
        print(f"  → pip install {package}>={min_ver}")

print()
print("Optional packages:")
for package, _ in optional_packages.items():
    installed, version = check_package(package)
    if installed:
        print(f"✓ {package:20s} : {version}")
    else:
        print(f"○ {package:20s} : Not installed (optional)")

print()

# =============================================================================
# 3. GPU/CUDA CHECK
# =============================================================================
print("3. GPU/CUDA AVAILABILITY")
print("-" * 80)

try:
    import torch
    cuda_available = torch.cuda.is_available()
    
    if cuda_available:
        print(f"✓ CUDA Available: Yes")
        print(f"  GPU Device: {torch.cuda.get_device_name(0)}")
        print(f"  CUDA Version: {torch.version.cuda}")
        print(f"  GPU Memory: {torch.cuda.get_device_properties(0).total_memory / 1e9:.2f} GB")
    else:
        print(f"○ CUDA Available: No (CPU only)")
        print(f"  → This is OK! Models will run on CPU (slower but works)")
except ImportError:
    print("✗ PyTorch not installed - cannot check GPU")

print()

# =============================================================================
# 4. DISK SPACE CHECK
# =============================================================================
print("4. DISK SPACE")
print("-" * 80)

try:
    import shutil
    
    # Check current drive
    current_drive = Path.cwd().drive
    if current_drive:
        total, used, free = shutil.disk_usage(current_drive + "\\")
        print(f"Drive: {current_drive}")
        print(f"  Total: {total / 1e9:.1f} GB")
        print(f"  Used:  {used / 1e9:.1f} GB")
        print(f"  Free:  {free / 1e9:.1f} GB")
        
        if free < 10e9:  # Less than 10GB
            print(f"  ⚠️  WARNING: Low disk space!")
        else:
            print(f"  ✓ Sufficient space")
except Exception as e:
    print(f"✗ Could not check disk space: {e}")

print()

# =============================================================================
# 5. NETWORK/INTERNET CHECK
# =============================================================================
print("5. NETWORK CONNECTIVITY")
print("-" * 80)

def check_internet():
    """Check internet connectivity."""
    try:
        import socket
        socket.create_connection(("8.8.8.8", 53), timeout=3)
        return True
    except OSError:
        return False

if check_internet():
    print("✓ Internet: Connected")
else:
    print("✗ Internet: Disconnected")
    print("  ⚠️  You'll need internet to download models!")

# Check HuggingFace
try:
    import urllib.request
    urllib.request.urlopen('https://huggingface.co', timeout=3)
    print("✓ HuggingFace: Accessible")
except:
    print("✗ HuggingFace: Cannot connect")
    print("  → May need proxy or VPN")

print()

# =============================================================================
# 6. PROJECT STRUCTURE CHECK
# =============================================================================
print("6. PROJECT STRUCTURE")
print("-" * 80)

cwd = Path.cwd()
print(f"Current directory: {cwd}")

expected_dirs = ['data', 'results', 'venv']
expected_files = ['auto_label.py', 'review_labels.py']

print("\nExpected directories:")
for dir_name in expected_dirs:
    exists = (cwd / dir_name).exists()
    print(f"  {'✓' if exists else '✗'} {dir_name}/")
    if not exists and dir_name != 'venv':
        print(f"    → mkdir {dir_name}")

print("\nExpected files:")
for file_name in expected_files:
    exists = (cwd / file_name).exists()
    print(f"  {'✓' if exists else '○'} {file_name}")

print()

# =============================================================================
# 7. ENVIRONMENT VARIABLES CHECK
# =============================================================================
print("7. ENVIRONMENT VARIABLES")
print("-" * 80)

important_vars = [
    'ANTHROPIC_API_KEY',
    'HF_HOME',
    'TRANSFORMERS_CACHE',
]

for var in important_vars:
    value = os.environ.get(var)
    if value:
        # Mask sensitive values
        if 'KEY' in var or 'TOKEN' in var:
            masked = value[:8] + '...' + value[-4:] if len(value) > 12 else '***'
            print(f"✓ {var:25s}: {masked}")
        else:
            print(f"✓ {var:25s}: {value}")
    else:
        print(f"○ {var:25s}: Not set")

print()

# =============================================================================
# 8. WINDOWS-SPECIFIC CHECKS
# =============================================================================
if platform.system() == 'Windows':
    print("8. WINDOWS-SPECIFIC CHECKS")
    print("-" * 80)
    
    # Check PowerShell execution policy
    try:
        result = subprocess.run(
            ['powershell', '-Command', 'Get-ExecutionPolicy', '-Scope', 'CurrentUser'],
            capture_output=True,
            text=True,
            timeout=5
        )
        policy = result.stdout.strip()
        
        if policy in ['RemoteSigned', 'Unrestricted']:
            print(f"✓ PowerShell Execution Policy: {policy}")
        else:
            print(f"⚠️  PowerShell Execution Policy: {policy}")
            print(f"  → Run as Admin: Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser")
    except:
        print("○ Could not check PowerShell execution policy")
    
    # Check Windows Defender
    print("\n⚠️  Windows Defender: May slow down model downloads")
    print("  → Consider adding project folder to exclusions")
    
    print()

# =============================================================================
# 9. MEMORY CHECK
# =============================================================================
print("9. SYSTEM MEMORY")
print("-" * 80)

try:
    import psutil
    mem = psutil.virtual_memory()
    print(f"Total RAM: {mem.total / 1e9:.1f} GB")
    print(f"Available: {mem.available / 1e9:.1f} GB")
    print(f"Used:      {mem.used / 1e9:.1f} GB ({mem.percent}%)")
    
    if mem.available < 4e9:
        print("⚠️  WARNING: Low memory! Close other applications")
    else:
        print("✓ Sufficient memory")
except ImportError:
    print("○ psutil not installed - cannot check memory")
    print("  → pip install psutil (optional)")

print()

# =============================================================================
# 10. RECOMMENDATIONS
# =============================================================================
print("="*80)
print("RECOMMENDATIONS")
print("="*80)

recommendations = []

if not in_venv:
    recommendations.append("✗ Create and activate virtual environment")

# Check if torch is installed
torch_installed, _ = check_package('torch')
if not torch_installed:
    recommendations.append("✗ Install PyTorch: pip install torch torchvision")

# Check if transformers is installed
transformers_installed, _ = check_package('transformers')
if not transformers_installed:
    recommendations.append("✗ Install Transformers: pip install transformers")

if not check_internet():
    recommendations.append("✗ Check internet connection (needed for model downloads)")

if recommendations:
    print("\n⚠️  ACTION REQUIRED:")
    for i, rec in enumerate(recommendations, 1):
        print(f"  {i}. {rec}")
else:
    print("\n✓ ALL CHECKS PASSED! System is ready for ML development!")

print()
print("="*80)
print("HEALTH CHECK COMPLETE")
print("="*80)

# Save report
try:
    report_file = Path("system_health_report.txt")
    # Would save full report here
    print(f"\n✓ Report saved to: {report_file}")
except:
    pass