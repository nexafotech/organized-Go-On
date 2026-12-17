import requests

r = requests.get("http://127.0.0.1:8000/")
print("Status code:", r.status_code)
print("Content-Type:", r.headers.get("content-type"))
print("First 300 chars:", r.text[:300])
