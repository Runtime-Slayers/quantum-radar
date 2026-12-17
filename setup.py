"""
QEMWS Setup Script

Automated setup for the QEMWS (Quantum Electromagnetic Metamaterial
Warfare System) development environment.

This script:
1. Creates virtual environment
2. Installs dependencies
3. Validates installation
4. Configures environment

Usage:
    python setup.py
    python setup.py --dev       # Include development tools
    python setup.py --quantum   # Include IBM Quantum
    python setup.py --gpu       # Include GPU libraries
"""

import subprocess
import sys
import os
from pathlib import Path


def print_banner():
    """Print QEMWS banner"""
    print("""
╔══════════════════════════════════════════════════════════════╗
║   QEMWS - Quantum Electromagnetic Metamaterial Warfare System║
║              Setup and Installation Script                    ║
╚══════════════════════════════════════════════════════════════╝
    """)


def check_python_version():
    """Check Python version is compatible"""
    print("🔍 Checking Python version...")
    
    major, minor = sys.version_info[:2]
    print(f"   Python {major}.{minor}")
    
    if major < 3 or (major == 3 and minor < 9):
        print("   ❌ Python 3.9+ required!")
        return False
    
    print("   ✓ Python version OK")
    return True


def create_virtual_environment(venv_path: str = ".venv"):
    """Create virtual environment"""
    print(f"\n📦 Creating virtual environment...")
    
    venv_dir = Path(venv_path)
    
    if venv_dir.exists():
        print(f"   Virtual environment already exists at {venv_path}")
        return True
    
    try:
        subprocess.run(
            [sys.executable, "-m", "venv", venv_path],
            check=True
        )
        print(f"   ✓ Created virtual environment at {venv_path}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"   ❌ Failed to create virtual environment: {e}")
        return False


def get_pip_path(venv_path: str = ".venv"):
    """Get path to pip in virtual environment"""
    if sys.platform == "win32":
        return Path(venv_path) / "Scripts" / "pip.exe"
    else:
        return Path(venv_path) / "bin" / "pip"


def get_python_path(venv_path: str = ".venv"):
    """Get path to Python in virtual environment"""
    if sys.platform == "win32":
        return Path(venv_path) / "Scripts" / "python.exe"
    else:
        return Path(venv_path) / "bin" / "python"


def install_core_dependencies(pip_path: Path):
    """Install core dependencies"""
    print("\n📥 Installing core dependencies...")
    
    core_packages = [
        "numpy",
        "scipy",
        "matplotlib",
        "pyyaml",
        "dataclasses-json",
    ]
    
    for package in core_packages:
        print(f"   Installing {package}...")
        try:
            subprocess.run(
                [str(pip_path), "install", package],
                check=True,
                capture_output=True
            )
            print(f"   ✓ {package}")
        except subprocess.CalledProcessError:
            print(f"   ⚠️  Failed to install {package}")
    
    return True


def install_quantum_dependencies(pip_path: Path):
    """Install quantum computing dependencies"""
    print("\n⚛️  Installing quantum computing dependencies...")
    
    quantum_packages = [
        "qiskit",
        "qiskit-ibm-runtime",
        "qiskit-aer",
    ]
    
    for package in quantum_packages:
        print(f"   Installing {package}...")
        try:
            subprocess.run(
                [str(pip_path), "install", package],
                check=True,
                capture_output=True
            )
            print(f"   ✓ {package}")
        except subprocess.CalledProcessError:
            print(f"   ⚠️  Failed to install {package}")
    
    return True


def install_gpu_dependencies(pip_path: Path):
    """Install GPU acceleration dependencies"""
    print("\n🚀 Installing GPU acceleration dependencies...")
    
    gpu_packages = [
        "torch",
        "cupy-cuda12x",  # Adjust for your CUDA version
    ]
    
    for package in gpu_packages:
        print(f"   Installing {package}...")
        try:
            subprocess.run(
                [str(pip_path), "install", package],
                check=True,
                capture_output=True
            )
            print(f"   ✓ {package}")
        except subprocess.CalledProcessError:
            print(f"   ⚠️  Failed to install {package}")
    
    return True


def install_dev_dependencies(pip_path: Path):
    """Install development dependencies"""
    print("\n🛠️  Installing development dependencies...")
    
    dev_packages = [
        "pytest",
        "pytest-cov",
        "black",
        "flake8",
        "mypy",
        "pre-commit",
    ]
    
    for package in dev_packages:
        print(f"   Installing {package}...")
        try:
            subprocess.run(
                [str(pip_path), "install", package],
                check=True,
                capture_output=True
            )
            print(f"   ✓ {package}")
        except subprocess.CalledProcessError:
            print(f"   ⚠️  Failed to install {package}")
    
    return True


def install_visualization_dependencies(pip_path: Path):
    """Install visualization dependencies"""
    print("\n📊 Installing visualization dependencies...")
    
    viz_packages = [
        "plotly",
        "dash",
        "vtk",
    ]
    
    for package in viz_packages:
        print(f"   Installing {package}...")
        try:
            subprocess.run(
                [str(pip_path), "install", package],
                check=True,
                capture_output=True
            )
            print(f"   ✓ {package}")
        except subprocess.CalledProcessError:
            print(f"   ⚠️  Failed to install {package} (optional)")
    
    return True


def validate_installation(python_path: Path):
    """Validate installation"""
    print("\n✅ Validating installation...")
    
    test_imports = [
        ("numpy", "NumPy"),
        ("scipy", "SciPy"),
        ("matplotlib", "Matplotlib"),
        ("yaml", "PyYAML"),
    ]
    
    all_ok = True
    
    for module, name in test_imports:
        try:
            result = subprocess.run(
                [str(python_path), "-c", f"import {module}; print({module}.__version__)"],
                capture_output=True,
                text=True
            )
            if result.returncode == 0:
                version = result.stdout.strip()
                print(f"   ✓ {name} {version}")
            else:
                print(f"   ❌ {name} import failed")
                all_ok = False
        except Exception as e:
            print(f"   ❌ {name} error: {e}")
            all_ok = False
    
    return all_ok


def create_environment_file():
    """Create .env file with default settings"""
    print("\n📝 Creating environment configuration...")
    
    env_content = """# QEMWS Environment Configuration

# IBM Quantum (get token from quantum-computing.ibm.com)
# IBMQ_TOKEN=your_token_here

# GPU Configuration
# CUDA_VISIBLE_DEVICES=0

# Logging
LOG_LEVEL=INFO

# Network Configuration
QEMWS_UNIT_ID=QEMWS-001
QEMWS_NETWORK_ID=DEFENSE-NET
"""
    
    env_path = Path(".env")
    if not env_path.exists():
        env_path.write_text(env_content)
        print(f"   ✓ Created .env file")
    else:
        print(f"   .env file already exists")
    
    return True


def print_success_message():
    """Print success message with next steps"""
    print("""
╔══════════════════════════════════════════════════════════════╗
║                    SETUP COMPLETE!                            ║
╚══════════════════════════════════════════════════════════════╝

Next steps:

1. Activate virtual environment:
   Windows:  .venv\\Scripts\\activate
   Linux:    source .venv/bin/activate

2. Configure IBM Quantum (optional):
   - Get token from https://quantum-computing.ibm.com
   - Set in .env file or environment variable

3. Run the system:
   python main.py --demo

4. Run tests:
   pytest tests/ -v

5. Run demos:
   python demos/demo_quantum_imaging.py
   python demos/demo_complete_system.py
   python demos/demo_ibm_quantum.py

Documentation: See README.md for full details.

Happy quantum sensing! ⚛️🛰️
    """)


def main():
    """Main setup function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='QEMWS Setup')
    parser.add_argument('--dev', action='store_true', help='Install dev tools')
    parser.add_argument('--quantum', action='store_true', help='Install IBM Quantum')
    parser.add_argument('--gpu', action='store_true', help='Install GPU libraries')
    parser.add_argument('--all', action='store_true', help='Install everything')
    parser.add_argument('--venv', type=str, default='.venv', help='Venv path')
    
    args = parser.parse_args()
    
    print_banner()
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Create virtual environment
    if not create_virtual_environment(args.venv):
        sys.exit(1)
    
    # Get paths
    pip_path = get_pip_path(args.venv)
    python_path = get_python_path(args.venv)
    
    # Upgrade pip
    print("\n📦 Upgrading pip...")
    subprocess.run([str(pip_path), "install", "--upgrade", "pip"], capture_output=True)
    
    # Install dependencies
    install_core_dependencies(pip_path)
    install_visualization_dependencies(pip_path)
    
    if args.quantum or args.all:
        install_quantum_dependencies(pip_path)
    
    if args.gpu or args.all:
        install_gpu_dependencies(pip_path)
    
    if args.dev or args.all:
        install_dev_dependencies(pip_path)
    
    # Validate
    validate_installation(python_path)
    
    # Create .env
    create_environment_file()
    
    # Success
    print_success_message()


if __name__ == '__main__':
    _setuptools_cmds = {
        'egg_info', 'dist_info', 'build', 'build_py', 'bdist_wheel',
        'sdist', 'install', 'develop', 'editable_wheel', 'clean',
    }
    if any(arg in _setuptools_cmds for arg in sys.argv[1:]):
        from setuptools import setup
        setup()
    else:
        main()
