import hmac, os
from fastapi import Header, HTTPException

def require_key(x_api_key: str = Header(default="")):
    key = os.environ.get("API_KEY", "local-demo-key")
    if not key or not hmac.compare_digest(x_api_key.encode(), key.encode()):
        raise HTTPException(401, "Supply a valid X-API-Key header")
