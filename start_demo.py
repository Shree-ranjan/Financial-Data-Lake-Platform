"""Simple startup script for the demo API (no heavy dependencies)."""

import os
import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

if __name__ == "__main__":
    print("🚀 Financial Data Lake Platform - Demo Mode")
    print("=" * 60)
    print("✅ Running in demo mode with minimal dependencies")
    print("✅ No external APIs or databases required")
    print("✅ All data generated locally for demonstration")
    print()
    
    # Start the demo API
    import uvicorn
    uvicorn.run(
        "demo_api:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        app_dir="src"
    )