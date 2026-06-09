from pydantic import BaseModel

class ShopItemResponse(BaseModel):
    id: str
    name: str
    description: str
    price_sparks: int
    item_type: str
    owned: bool = False

    model_config = {"from_attributes": True}

class BuyRequest(BaseModel):
    user_id: str
    item_id: str

class BuyResponse(BaseModel):
    success: bool
    item_id: str
    sparks_spent: int
    new_balance: int
