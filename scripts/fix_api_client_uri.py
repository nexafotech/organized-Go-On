with open('mobile/lib/core/network/api_client.dart', 'r', encoding='utf-8') as f:
    s = f.read()

bad = """    final String cleanPath = path.startsWith('/') ? path : '/';
    final String urlStr = '';"""

good = """    final String cleanPath = path.startsWith('/') ? path : '/$path';
    final String urlStr = '${ApiConfig.baseUrl}$cleanPath';"""

if bad in s:
    s = s.replace(bad, good)
    with open('mobile/lib/core/network/api_client.dart', 'w', encoding='utf-8') as f:
        f.write(s)
    print("Fixed api_client.dart successfully!")
else:
    print("Pattern not found, check lines:")
    for line in s.splitlines()[32:46]:
        print(line)
