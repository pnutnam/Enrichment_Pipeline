import requests

production_url = 'https://maker-services.monumetric.com/customer/6031/'
headers = {'Authorization': 'Token 4b7f2e793f5c4470424cbd141e45f8244d602a0a4e0c0fadda233e9bfd041ce5'}

account_number = 215
params = {'account': account_number}

payload = {
    'audiences': [],
    'customer_type': 'lead',
    'email': '',
    'first_name': '',
    'last_name': '',
    'ig_username': '',
    'company': 'EDGEhomes',
    'website': 'http://www.edgehomes.com',
    'email': 'cgraff@edgehomes.com',
    'linkedin_username': 'https://www.linkedin.com/company/edge-homes'
}

# Run the patch request
r = requests.patch(url=production_url, params=params, json=payload, headers=headers)
print(f"Status Code: {r.status_code}")
print(f"Response JSON: {r.json()}")
