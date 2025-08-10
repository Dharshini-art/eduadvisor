import os, requests

key = os.environ.get("AIzaSyB-D6N1kq44HlnKA3z0iX-3zBvKKcahSvg")
url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-05-20:generateContent?key={key}"
payload = {"contents":[{"role":"user","parts":[{"text":"hello"}]}]}
response = requests.post(url, json=payload)
print(response.text)
