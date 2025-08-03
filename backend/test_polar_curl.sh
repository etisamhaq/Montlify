#!/bin/bash

# Load environment variables
source .env

echo "🔍 Testing Polar API Token..."
echo "Token: ${POLAR_ACCESS_TOKEN:0:10}...${POLAR_ACCESS_TOKEN: -4}"

# Test the token by trying to list products
echo -e "\n📦 Testing API access..."
response=$(curl -s -w "\n%{http_code}" -X GET "https://api.polar.sh/v1/products" \
  -H "Authorization: Bearer $POLAR_ACCESS_TOKEN" \
  -H "Accept: application/json")

http_code=$(echo "$response" | tail -n 1)
body=$(echo "$response" | sed '$d')

if [ "$http_code" == "200" ]; then
    echo "✅ Token is valid!"
    echo "Response: $body" | python3 -m json.tool | head -20
elif [ "$http_code" == "401" ]; then
    echo "❌ Token is invalid or expired (HTTP 401)"
    echo "Error: $body"
    echo -e "\n💡 To fix this:"
    echo "1. Go to https://polar.sh/settings/account"
    echo "2. Click on 'Access Tokens' in the sidebar"
    echo "3. Create a new Personal Access Token"
    echo "4. Update POLAR_ACCESS_TOKEN in your .env file"
else
    echo "❌ Unexpected error (HTTP $http_code)"
    echo "Response: $body"
fi