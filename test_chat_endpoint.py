#!/usr/bin/env python
"""
Test script to verify Admin AI Chat endpoint
"""

import requests
import json

# Test the chat endpoint
url = "https://edu.usamif.com/api/v1/admin/chat/"

# Test data
data = {
    "message": "test"
}

print("Testing Admin AI Chat endpoint...")
print(f"URL: {url}")
print(f"Data: {json.dumps(data, indent=2)}")
print()

# Make request
response = requests.post(
    url,
    json=data,
    headers={
        "Content-Type": "application/json"
    }
)

print(f"Status Code: {response.status_code}")
print(f"Response Headers: {dict(response.headers)}")
print()
print("Response Body:")
print(response.text)
print()

if response.status_code == 403:
    print("❌ Authentication required - this is expected without login session")
elif response.status_code == 200:
    print("✅ Endpoint working!")
    print(json.dumps(response.json(), indent=2))
else:
    print(f"❌ Unexpected status code: {response.status_code}")
