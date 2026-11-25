import os
import logging
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("user_service")

app = FastAPI(title="User Service", description="API Provider - User Information Service", version="1.0.0")

class User(BaseModel):
    id: int
    name: str
    email: str

# In-memory user store
USERS_DB = {
    101: User(id=101, name="Rahul", email="rahul@example.com"),
    102: User(id=102, name="Alice", email="alice@example.com"),
    103: User(id=103, name="Bob", email="bob@example.com"),
}

@app.get("/")
def root():
    return {
        "service": "User Service (API Provider)",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
        "sample_endpoint": "/users/101"
    }

@app.get("/health")
def health():
    return {"status": "ok", "service": "user-service", "version": "1.0.0"}

@app.get("/users/{user_id}", response_model=User)
def get_user(user_id: int):
    """Get user by ID. This is the contract endpoint consumed by Order Service."""
    user = USERS_DB.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")
    logger.info(f"Returning user {user_id}")
    return user

@app.get("/users", response_model=list[User])
def list_users():
    """List all users."""
    return list(USERS_DB.values())

if __name__ == "__main__":
    port = int(os.getenv("USER_SERVICE_PORT", "8001"))
    uvicorn.run(app, host="0.0.0.0", port=port)
