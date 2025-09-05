"""Verify the Financial Data Lake Platform setup."""

import sys
from pathlib import Path

def main():
    """Verify the project setup."""
    print("🔍 Verifying Financial Data Lake Platform Setup")
    print("=" * 55)
    
    # Get project root
    project_root = Path(__file__).parent.parent
    print(f"📁 Project root: {project_root}")
    
    # Check key files
    key_files = [
        "pyproject.toml",
        "README.md", 
        "docker-compose.yml",
        ".env.example",
        "src/api/main.py",
        "src/common/config.py",
        "src/data_lake/storage.py",
        "scripts/quickstart.py"
    ]
    
    print("\n📋 Checking key files:")
    missing_files = []
    for file_path in key_files:
        full_path = project_root / file_path
        if full_path.exists():
            print(f"  ✅ {file_path}")
        else:
            print(f"  ❌ {file_path} - MISSING")
            missing_files.append(file_path)
    
    # Check directories
    key_dirs = [
        "src",
        "src/api",
        "src/common", 
        "src/data_ingestion",
        "src/data_lake",
        "tests",
        "config",
        "docs",
        "scripts"
    ]
    
    print("\n📂 Checking directories:")
    missing_dirs = []
    for dir_path in key_dirs:
        full_path = project_root / dir_path
        if full_path.exists() and full_path.is_dir():
            print(f"  ✅ {dir_path}")
        else:
            print(f"  ❌ {dir_path} - MISSING")
            missing_dirs.append(dir_path)
    
    # Check uv setup
    print("\n⚙️ Checking uv setup:")
    uv_files = [
        "pyproject.toml",
        "uv.lock",
        ".venv"
    ]
    
    for file_path in uv_files:
        full_path = project_root / file_path
        if full_path.exists():
            print(f"  ✅ {file_path}")
        else:
            print(f"  ❌ {file_path} - MISSING")
    
    # Summary
    print("\n📊 Summary:")
    if not missing_files and not missing_dirs:
        print("  🎉 All checks passed! Project setup is complete.")
        print("  🚀 Ready to run: uv run uvicorn src.api.main:app --reload")
    else:
        print(f"  ⚠️ Found {len(missing_files)} missing files and {len(missing_dirs)} missing directories")
        print("  🔧 Please ensure all project files are in place")
    
    print("\n🎯 Next Steps:")
    print("  1. Navigate to project directory")
    print("  2. Run: uv sync (to install dependencies)")  
    print("  3. Run: uv run uvicorn src.api.main:app --reload")
    print("  4. Visit: http://localhost:8000/docs")

if __name__ == "__main__":
    main()