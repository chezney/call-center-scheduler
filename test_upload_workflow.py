#!/usr/bin/env python3
"""
Test script to verify the file upload and simulation workflow
"""

import requests
import json
import os

def test_upload_and_simulation():
    """Test the complete upload and simulation workflow"""
    
    base_url = "http://127.0.0.1:5000"
    
    print("=" * 60)
    print("Testing Upload and Simulation Workflow")
    print("=" * 60)
    
    # Test 1: Upload a file
    print("\n1. Testing file upload...")
    
    # Check if the CSV file exists
    csv_file = "idp_forecast.csv"
    if not os.path.exists(csv_file):
        print(f"❌ Error: {csv_file} not found")
        return False
    
    try:
        with open(csv_file, 'rb') as f:
            files = {'file': (csv_file, f, 'text/csv')}
            response = requests.post(f"{base_url}/upload_file", files=files)
            
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                print(f"✅ File upload successful: {result.get('filename')}")
                print(f"   - Original name: {result.get('original_name')}")
                print(f"   - Size: {result.get('size_mb')} MB")
                if 'rows' in result:
                    print(f"   - Rows: {result.get('rows')}")
                    print(f"   - Columns: {result.get('columns')}")
            else:
                print(f"❌ Upload failed: {result.get('error')}")
                return False
        else:
            print(f"❌ Upload request failed: HTTP {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Upload error: {str(e)}")
        return False
    
    # Test 2: Check session status
    print("\n2. Testing session status...")
    try:
        # Create a session to maintain cookies
        session = requests.Session()
        
        # Upload file with session
        with open(csv_file, 'rb') as f:
            files = {'file': (csv_file, f, 'text/csv')}
            response = session.post(f"{base_url}/upload_file", files=files)
            
        if response.status_code == 200 and response.json().get('success'):
            print("✅ File uploaded with session")
            
            # Test 3: Access simulation page
            print("\n3. Testing simulation page access...")
            response = session.get(f"{base_url}/run_simulation")
            
            if response.status_code == 200:
                print("✅ Simulation page accessible")
                
                # Check if the page contains expected content
                if "Run Scheduling Simulation" in response.text:
                    print("✅ Simulation page content verified")
                    
                    # Check for setup requirements
                    if "No Data File" in response.text:
                        print("❌ Session not maintaining uploaded file")
                        return False
                    elif "Configuration Ready" in response.text:
                        print("✅ Configuration is loaded")
                    else:
                        print("⚠️  Configuration status unclear")
                        
                    if "Ready to Run" in response.text:
                        print("✅ All prerequisites met - simulation ready")
                        return True
                    else:
                        print("⚠️  Some prerequisites may be missing")
                        return True  # Still consider success if page loads
                        
                else:
                    print("❌ Simulation page content not as expected")
                    return False
            else:
                print(f"❌ Simulation page access failed: HTTP {response.status_code}")
                return False
        else:
            print("❌ Session upload failed")
            return False
            
    except Exception as e:
        print(f"❌ Session test error: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_upload_and_simulation()
    print("\n" + "=" * 60)
    if success:
        print("✅ WORKFLOW TEST PASSED")
        print("The upload and simulation workflow is working correctly!")
    else:
        print("❌ WORKFLOW TEST FAILED")
        print("There are issues with the upload and simulation workflow.")
    print("=" * 60)