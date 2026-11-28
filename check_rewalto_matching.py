import os
import json
import requests

from dotenv import load_dotenv

load_dotenv()

key = os.getenv('REWALTO_API_KEY')

if not key:
    raise SystemExit('API key missing')

url = 'https://api.rewalto.com/v1/data/availability'

headers = {
    'Authorization': f'Bearer {key}',
    'Accept': 'application/json'
}

params = {
    'productId': 'c63cab88-4955-4865-a187-e0c3a01a605c',
    'pincode': '560001'
}

response = requests.get(
    url,
    headers=headers,
    params=params,
    timeout=30
)

print('Status code:', response.status_code)

print(
    json.dumps(
        response.json(),
        indent=4
    )
)