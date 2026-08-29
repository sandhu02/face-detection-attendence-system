import os
import hmac
import hashlib
import time
import base64
from fastapi import APIRouter, HTTPException, Depends, Header
from pydantic import BaseModel

from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
auth_dir = Path(__file__).resolve().parent
load_dotenv(dotenv_path=auth_dir.parent.parent / ".env")
load_dotenv(dotenv_path=auth_dir.parent / ".env")

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

# In a production setting, this secret and passwords should be stored securely in env vars
SECRET_KEY = os.getenv("SECRET_KEY", "hira-science-college-attendance-key-2026").encode()
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")

class LoginRequest(BaseModel):
    username: str
    password: str

class VerifyRequest(BaseModel):
    token: str

def generate_token(username: str) -> str:
    """Generate a signed HMAC token valid for 7 days."""
    expires = int(time.time()) + 86400 * 7
    message = f"{username}:{expires}"
    sig = hmac.new(SECRET_KEY, message.encode(), hashlib.sha256).hexdigest()
    token_str = f"{message}:{sig}"
    return base64.b64encode(token_str.encode()).decode()

def verify_token(token: str) -> bool:
    """Verify if token is signed correctly and has not expired."""
    try:
        decoded = base64.b64decode(token.encode()).decode()
        parts = decoded.split(":")
        if len(parts) != 3:
            return False
        username, expires, sig = parts
        expires = int(expires)
        if expires < time.time():
            return False
        message = f"{username}:{expires}"
        expected_sig = hmac.new(SECRET_KEY, message.encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(sig, expected_sig) and username == ADMIN_USERNAME
    except Exception:
        return False

# Dependency to check authorization
async def get_current_admin(authorization: str = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization header")
    
    # Expect format "Bearer <token>"
    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise HTTPException(status_code=401, detail="Invalid token scheme")
    except ValueError:
        raise HTTPException(status_code=401, detail="Malformed Authorization header")
        
    if not verify_token(token):
        raise HTTPException(status_code=401, detail="Invalid or expired token")
        
    return ADMIN_USERNAME

@router.post("/login")
async def login(req: LoginRequest):
    """Authenticate admin and return token."""
    if req.username == ADMIN_USERNAME and req.password == ADMIN_PASSWORD:
        token = generate_token(req.username)
        return {
            "success": True,
            "token": token,
            "username": req.username
        }
    raise HTTPException(status_code=401, detail="Invalid credentials")

@router.post("/verify")
async def verify(req: VerifyRequest):
    """Verify validity of a token."""
    is_valid = verify_token(req.token)
    return {"success": is_valid}

@router.post("/logout")
async def logout():
    """Invalidate session."""
    return {"success": True}
