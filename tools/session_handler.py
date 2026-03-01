import json, os
from datetime import datetime, timezone
from curl_cffi import requests
from . import config

class SessionHandler:
    @staticmethod
    def get_valid_session():
        # Check Cache
        if os.path.exists(config.SESSION_FILE):
            with open(config.SESSION_FILE, 'r') as f: 
                cache = json.load(f)
            
            expiry_str = json.loads(cache['full_json'])['.expires']
            expiry = datetime.strptime(expiry_str, "%a, %d %b %Y %H:%M:%S GMT").replace(tzinfo=timezone.utc)

            if datetime.now(timezone.utc) < expiry:
                return cache

        # Perform Login
        resp = requests.post(
            f"{config.BASE_URL}/api/v1/oauth2/token", 
            data={"grant_type": "password", "username": config.USERNAME, "password": config.PASSWORD, "client_id": "App"},
            headers={"tenant": config.TENANT}, 
            impersonate="chrome110"
        )
        
        if resp.status_code == 200:
            data = resp.json()
            auth_cache = {"sid": data.get("sessionId"), "full_json": json.dumps(data)}
            with open(config.SESSION_FILE, 'w') as f:
                json.dump(auth_cache, f)
            return auth_cache
        return None
    

