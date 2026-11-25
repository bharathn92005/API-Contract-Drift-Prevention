import os
import logging
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import httpx

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("order_service")

app = FastAPI(title="Order Service", description="API Consumer - Order Management Service", version="1.0.0")

USER_SERVICE_URL = os.getenv("USER_SERVICE_URL", "http://localhost:8001")

class UserInfo(BaseModel):
    id: int
    name: str
    email: str

class OrderResponse(BaseModel):
    order_id: int
    product: str
    quantity: int
    user: UserInfo

# In-memory order store
ORDERS_DB = {
    5001: {"order_id": 5001, "product": "Laptop", "quantity": 1, "user_id": 101},
    5002: {"order_id": 5002, "product": "Phone", "quantity": 2, "user_id": 102},
    5003: {"order_id": 5003, "product": "Tablet", "quantity": 1, "user_id": 103},
}

@app.get("/")
def root():
    return {
        "service": "Order Service (API Consumer)",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
        "sample_endpoint": "/orders/5001"
    }

@app.get("/health")
def health():
    return {"status": "ok", "service": "order-service", "version": "1.0.0"}

@app.get("/orders/{order_id}", response_model=OrderResponse)
async def get_order(order_id: int):
    """Get order by ID. Fetches user info from User Service."""
    order = ORDERS_DB.get(order_id)
    if not order:
        raise HTTPException(status_code=404, detail=f"Order {order_id} not found")
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{USER_SERVICE_URL}/users/{order['user_id']}")
            if resp.status_code != 200:
                raise HTTPException(status_code=502, detail="User service returned error")
            user_data = resp.json()
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail="User service unavailable")
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="User service timeout")
    
    return OrderResponse(
        order_id=order["order_id"],
        product=order["product"],
        quantity=order["quantity"],
        user=UserInfo(**user_data)
    )

if __name__ == "__main__":
    port = int(os.getenv("ORDER_SERVICE_PORT", "8002"))
    uvicorn.run(app, host="0.0.0.0", port=port)
