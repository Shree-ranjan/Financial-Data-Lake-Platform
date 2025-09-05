"""Startup script for the Financial Data Lake Platform API."""

import os
import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Set environment variables if needed
os.environ.setdefault("PYTHONPATH", str(project_root))

if __name__ == "__main__":
    import uvicorn
    
    # Import settings after path is set
    from src.common.config import settings
    
    print("🚀 Starting Financial Data Lake Platform API")
    print(f"📍 Project root: {project_root}")
    print(f"🌐 API will be available at: http://{settings.api.host}:{settings.api.port}")
    print(f"📚 API documentation: http://{settings.api.host}:{settings.api.port}/docs")
    print("=" * 60)
    
    # Run the API server
    uvicorn.run(
        "src.api.main:app",
        host=settings.api.host,
        port=settings.api.port,
        reload=True,
        log_level=settings.monitoring.log_level.lower() if hasattr(settings.monitoring, 'log_level') else "info",
    )