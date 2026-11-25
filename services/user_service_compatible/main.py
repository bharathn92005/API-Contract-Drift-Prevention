import os, logging, uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="User Service (Compatible)", version="1.1.0")

class User(BaseModel):
    id: int
    name: str
    email: str
    phone: Optional[str] = None    # COMPATIBLE: new optional field
    created_at: Optional[str] = None  # COMPATIBLE: new optional field

USERS_DB = {
    101: User(id=101, name="Rahul", email="rahul@example.com", phone="+91-9876543210"),
    102: User(id=102, name="Alice", email="alice@example.com"),
}

@app.get("/health")
def health():
    return {"status": "ok", "service": "user-service", "version": "1.1.0"}

@app.get("/users/{user_id}", response_model=User)
def get_user(user_id: int):
    user = USERS_DB.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")
    return user

if __name__ == "__main__":
    port = int(os.getenv("USER_SERVICE_PORT", "8004"))
    uvicorn.run(app, host="0.0.0.0", port=port)
