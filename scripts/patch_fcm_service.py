import os

path = os.path.join("app", "services", "fcm_service.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

# Normalize CRLF
text = text.replace("\r\n", "\n")

old_block = """        candidate_paths = [
            os.path.join(base_dir, "secrets", "firebase_service_account.json"),
            os.path.join(base_dir, "secrets", "serviceAccountKey.json"),
            os.path.join(base_dir, "firebase_service_account.json"),
            os.path.join(base_dir, "serviceAccountKey.json"),
        ]
        for p in candidate_paths:
            if os.path.exists(p):
                cred_path = p
                break

    cred_json = os.getenv("FIREBASE_CREDENTIALS_JSON")

    try:
        import firebase_admin
        from firebase_admin import credentials

        if cred_path and os.path.exists(cred_path):
            cred = credentials.Certificate(cred_path)
            _firebase_app = firebase_admin.initialize_app(cred)
            _firebase_initialized = True
            logger.info("Firebase Admin SDK successfully initialized from certificate path: %s", cred_path)
        elif cred_json:
            cred_dict = json.loads(cred_json)
            cred = credentials.Certificate(cred_dict)
            _firebase_app = firebase_admin.initialize_app(cred)
            _firebase_initialized = True
            logger.info("Firebase Admin SDK successfully initialized from JSON string environment variable")
        else:
            logger.info("No Firebase credentials provided. FCM service operating in mock/simulated dispatch mode.")
            _firebase_initialized = True
            _firebase_app = None
    except Exception as exc:
        logger.warning("Could not initialize Firebase Admin SDK: %s. Using mock/simulated dispatch mode.", exc)
        _firebase_initialized = True
        _firebase_app = None"""

new_block = """        candidate_paths = [
            os.path.join(base_dir, "secrets", "firebase_service_account.json"),
            os.path.join(base_dir, "secrets", "serviceAccountKey.json"),
            os.path.join(base_dir, "firebase_service_account.json"),
            os.path.join(base_dir, "serviceAccountKey.json"),
        ]
        # Dynamically discover any service account or adminsdk JSON in secrets/
        secrets_dir = os.path.join(base_dir, "secrets")
        if os.path.isdir(secrets_dir):
            try:
                for fname in sorted(os.listdir(secrets_dir)):
                    if fname.endswith(".json") and any(k in fname.lower() for k in ["adminsdk", "service_account", "serviceaccount", "firebase"]):
                        candidate_paths.append(os.path.join(secrets_dir, fname))
            except Exception:
                pass

        # Also check project root for downloaded adminsdk keys
        try:
            for fname in sorted(os.listdir(base_dir)):
                if fname.endswith(".json") and any(k in fname.lower() for k in ["adminsdk", "serviceaccount"]):
                    candidate_paths.append(os.path.join(base_dir, fname))
        except Exception:
            pass

        for p in candidate_paths:
            if os.path.exists(p) and os.path.getsize(p) > 50:
                cred_path = p
                break

    cred_json = os.getenv("FIREBASE_CREDENTIALS_JSON")

    try:
        import firebase_admin
        from firebase_admin import credentials

        if cred_path and os.path.exists(cred_path):
            cred = credentials.Certificate(cred_path)
            if not firebase_admin._apps:
                _firebase_app = firebase_admin.initialize_app(cred)
            else:
                _firebase_app = firebase_admin.get_app()
            _firebase_initialized = True
            logger.info("Firebase Admin SDK successfully initialized from certificate path: %s", cred_path)
        elif cred_json and len(cred_json.strip()) > 50:
            cred_dict = json.loads(cred_json)
            cred = credentials.Certificate(cred_dict)
            if not firebase_admin._apps:
                _firebase_app = firebase_admin.initialize_app(cred)
            else:
                _firebase_app = firebase_admin.get_app()
            _firebase_initialized = True
            logger.info("Firebase Admin SDK successfully initialized from JSON string environment variable")
        else:
            logger.info("No Firebase credentials provided. FCM service operating in unconfigured mode.")
            _firebase_initialized = False
            _firebase_app = None
    except Exception as exc:
        logger.warning("Could not initialize Firebase Admin SDK: %s. Operating in unconfigured mode.", exc)
        _firebase_initialized = False
        _firebase_app = None"""

if old_block in text:
    text = text.replace(old_block, new_block, 1)
    print("Found and replaced old_block in fcm_service.py")
else:
    print("old_block NOT found in fcm_service.py")

with open(path, "w", encoding="utf-8") as f:
    f.write(text.replace("\n", "\r\n"))
print("Done.")
