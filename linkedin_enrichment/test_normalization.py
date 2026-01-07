import re

def normalize_url(url: str) -> str:
    if not url: return ""
    u = url.lower().strip()
    u = u.replace("http://", "").replace("https://", "")
    u = re.sub(r'^.*?linkedin\.com', 'linkedin.com', u)
    if u.endswith('/'):
        u = u[:-1]
    u = u.split('?')[0]
    return u

test_cases = [
    ("https://www.linkedin.com/in/maggie-maenner-718494338", "linkedin.com/in/maggie-maenner-718494338"),
    ("https://uk.linkedin.com/in/maggie-maenner-718494338/", "linkedin.com/in/maggie-maenner-718494338"),
    ("http://linkedin.com/in/maggie-maenner-718494338?ref=search", "linkedin.com/in/maggie-maenner-718494338"),
    ("https://www.linkedin.com/in/name", "linkedin.com/in/name"),
    ("https://in.linkedin.com/in/name", "linkedin.com/in/name"),
]

for incoming, expected in test_cases:
    result = normalize_url(incoming)
    print(f"Input: {incoming}")
    print(f"Result: {result}")
    print(f"Match: {result == expected}")
    assert result == expected
    print("-" * 20)
