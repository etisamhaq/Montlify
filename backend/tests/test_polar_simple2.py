#!/usr/bin/env python3
"""Simple Polar token test"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file
env_path = Path(__file__).parent / '.env'
load_dotenv(env_path)

print("=== Polar Token Check ===")

# Get token from environment
token = os.getenv('POLAR_ACCESS_TOKEN')
print(f"\nToken from environment: {token[:10] if token else 'NOT SET'}...{token[-4:] if token else ''}")

# Read directly from .env file
print("\nReading .env file directly:")
if env_path.exists():
    with open(env_path, 'r') as f:
        for line in f:
            if line.startswith('POLAR_ACCESS_TOKEN'):
                print(f"Found: {line.strip()}")
                break
else:
    print(".env file not found!")

# Test with curl
print("\n=== Testing with curl ===")
print("Run this command:")
print(f'curl -X GET "https://api.polar.sh/v1/products" -H "Authorization: Bearer {token}" -H "Accept: application/json"')