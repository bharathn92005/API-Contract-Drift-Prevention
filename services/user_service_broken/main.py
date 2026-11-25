import os, logging, uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="User Service (BROKEN)", version="2.0.0")

class User(BaseModel):
    user_id: int       # BREAKING: renamed from 'id'
    full_name: str     # BREAKING: renamed from 'name'
    # BREAKING: 'email' field removed entirely

USERS_DB = {
    101: User(user_id=101, full_name="Rahul"),
    102: User(user_id=102, full_name="Alice"),
}

@app.get("/health")
def health():
    return {"status": "ok", "service": "user-service", "version": "2.0.0"}

@app.get("/users/{user_id}", response_model=User)
def get_user(user_id: int):
    user = USERS_DB.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")
    return user

if __name__ == "__main__":
    port = int(os.getenv("USER_SERVICE_PORT", "8003"))
    uvicorn.run(app, host="0.0.0.0", port=port)
