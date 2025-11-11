#!/usr/bin/env python3
"""
Teleperformance Scheduling Optimization Web Application
Startup Script

This script starts the Flask web application for the scheduling optimization system.
"""

import os
import sys
from pathlib import Path

# Add the parent directory to the Python path to import existing modules
current_dir = Path(__file__).parent
parent_dir = current_dir.parent
sys.path.insert(0, str(parent_dir))

# Import the Flask app
from app import app

def main():
    """Main function to start the Flask application."""
    
    print("=" * 60)
    print("Teleperformance Scheduling Optimization Web Application")
    print("=" * 60)
    print()
    
    # Force debug mode for troubleshooting
    debug_mode = True  # Always enable debug mode for troubleshooting
    os.environ['FLASK_ENV'] = 'development'
    
    if debug_mode:
        print("[DEBUG] Running in DEBUG mode")
        print("   - Auto-reload enabled")
        print("   - Detailed error messages")
        print()
    else:
        print("[PRODUCTION] Running in PRODUCTION mode")
        print()
    
    # Configuration info
    print("Application Configuration:")
    print(f"   - Upload folder: {app.config.get('UPLOAD_FOLDER', 'uploads/')}")
    print(f"   - Max file size: {app.config.get('MAX_CONTENT_LENGTH', 16*1024*1024) // (1024*1024)}MB")
    print(f"   - Secret key: {'[OK] Configured' if app.config.get('SECRET_KEY') else '[WARN] Not set'}")
    print()
    
    # Start the application
    host = os.environ.get('FLASK_HOST', '127.0.0.1')
    port = int(os.environ.get('FLASK_PORT', 5000))
    
    print(f"[SERVER] Starting at: http://{host}:{port}")
    print("   Press Ctrl+C to stop the server")
    print()
    
    try:
        app.run(
            host=host,
            port=port,
            debug=debug_mode,
            threaded=True
        )
    except KeyboardInterrupt:
        print("\n[INFO] Server stopped by user")
    except Exception as e:
        print(f"\n[ERROR] Error starting server: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()