with open('client/main.dart.js', 'r', encoding='utf-8', errors='ignore') as f:
    text = f.read()

print("Contains 'Welcome to Go-On':", 'Welcome to Go-On' in text)
print("Contains 'Welcome to go-On':", 'Welcome to go-On' in text)
print("Contains 'Accounts in Go-On':", 'Accounts in Go-On' in text)
print("Contains 'Accounts in go-On':", 'Accounts in go-On' in text)
print("Contains 'Connected to Go-On':", 'Connected to Go-On' in text)
print("Contains 'Connected to go-On':", 'Connected to go-On' in text)
print("Contains 'We couldn\'t connect to Go-On':", "We couldn't connect to Go-On" in text)
print("Contains 'We couldn\'t connect to go-On':", "We couldn't connect to go-On" in text)
