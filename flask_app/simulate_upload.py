"""
Simulate file upload by creating session data
This helps test the web interface without going through the upload process
"""

import os
import json
from datetime import datetime

# Create session data for the uploaded file
session_data = {
    'uploaded_file': {
        'filename': 'idp_forecast.csv',
        'original_name': 'idp_forecast.csv',
        'path': 'uploads/idp_forecast.csv',
        'size_mb': round(os.path.getsize('uploads/idp_forecast.csv') / (1024 * 1024), 2),
        'upload_time': datetime.now().isoformat()
    }
}

print("Session data to simulate upload:")
print(json.dumps(session_data, indent=2))
print("\nFile exists:", os.path.exists('uploads/idp_forecast.csv'))
print("File size:", session_data['uploaded_file']['size_mb'], "MB")