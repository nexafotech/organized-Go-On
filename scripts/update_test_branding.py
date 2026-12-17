with open('mobile/test/server_connection_failure_view_test.dart', 'r', encoding='utf-8') as f:
    text = f.read()

text = text.replace(
    "We're unable to connect to the go-On server right now. Please check your internet connection and try again.",
    "We're unable to connect to the Go-On server right now. Please check your internet connection and try again."
)
text = text.replace(
    "We couldn't connect to go-On. Please try signing in again.",
    "We couldn't connect to Go-On. Please try signing in again."
)

with open('mobile/test/server_connection_failure_view_test.dart', 'w', encoding='utf-8', newline='') as f:
    f.write(text)
print("Updated test expectations successfully.")
