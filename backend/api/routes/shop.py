import logging
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from api.dependencies import get_current_user
from core.database import get_db
from models.shop_item import ShopItem
from models.user import User
from schemas.shop import ShopItemResponse, BuyResponse
from services.spark_service import SparkService

router = APIRouter(prefix="/shop", tags=["shop"])
spark_service = SparkService()
logger = logging.getLogger(__name__)

SHOP_SEED = [
    {"id": "theme_cyberpunk", "name": "Kiberpank 2087", "description": "Naratyvnyi styl dlia Story rezhymu", "price_sparks": 350, "item_type": "narrative_theme", "metadata_": {"theme_key": "cyberpunk"}},
    {"id": "theme_zombie", "name": "Zombi-apokalipsys", "description": "Naratyvnyi styl dlia Story rezhymu", "price_sparks": 300, "item_type": "narrative_theme", "metadata_": {"theme_key": "zombie"}},
    {"id": "theme_medieval", "name": "Serednovichne korolivstvo", "description": "Naratyvnyi styl dlia Story rezhymu", "price_sparks": 250, "item_type": "narrative_theme", "metadata_": {"theme_key": "medieval"}},
    {"id": "theme_space", "name": "Kosmichna misiia", "description": "Naratyvnyi styl dlia Story rezhymu", "price_sparks": 200, "item_type": "narrative_theme", "metadata_": {"theme_key": "space"}},
    {"id": "narrator_sarcastic", "name": "Sarcastychnyi vchenyi", "description": "Zminiuie styl tekstu LLM", "price_sparks": 150, "item_type": "narrator_personality", "metadata_": {"personality_key": "sarcastic_scientist"}},
    {"id": "narrator_pirate", "name": "Piratskyi kapitan", "description": "Zminiuie styl tekstu LLM", "price_sparks": 150, "item_type": "narrator_personality", "metadata_": {"personality_key": "pirate_captain"}},
    {"id": "narrator_noir", "name": "Detektyv-nuar", "description": "Zminiuie styl tekstu LLM", "price_sparks": 150, "item_type": "narrator_personality", "metadata_": {"personality_key": "noir_detective"}},
    {"id": "narrator_bard", "name": "Dramatychnyi bard", "description": "Zminiuie styl tekstu LLM", "price_sparks": 150, "item_type": "narrator_personality", "metadata_": {"personality_key": "dramatic_bard"}},
    {"id": "streak_shield", "name": "Streak Shield", "description": "Zakhyshchaie seriiu vid 1 pomylky", "price_sparks": 80, "item_type": "consumable", "metadata_": {"max_stack": 3}},
    {"id": "hint_5pack", "name": "Pidkazka x5", "description": "Prybyraje 1 nepravylnyi variant", "price_sparks": 30, "item_type": "consumable", "metadata_": {"hint_count": 5}},
    {"id": "exercise_pack", "name": "Paket vprav +5", "description": "5 dodatkovykh vprav po slabkii pidtemi", "price_sparks": 60, "item_type": "consumable", "metadata_": {}},
    {"id": "boss_anytime", "name": "Boss Battle pozacherhovo", "description": "Boss Battle v bud-yakyi moment sesii", "price_sparks": 120, "item_type": "consumable", "metadata_": {}},
]

async def seed_shop(db: AsyncSession) -> None:
    for item_data in SHOP_SEED:
        result = await db.execute(select(ShopItem).where(ShopItem.id == item_data["id"]))
        if not result.scalar_one_or_none():
            db.add(ShopItem(**item_data))
    await db.commit()

@router.get("/items", response_model=list[ShopItemResponse])
async def get_shop_items(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await seed_shop(db)
    result = await db.execute(select(ShopItem))
    items = result.scalars().all()
    owned = set(current_user.owned_items or [])

    return [ShopItemResponse(
        id=item.id,
        name=item.name,
        description=item.description,
        price_sparks=item.price_sparks,
        item_type=item.item_type,
        owned=item.id in owned,
    ) for item in items]

class BuyItemRequest(BaseModel):
    item_id: str

@router.post("/buy", response_model=BuyResponse)
async def buy_item(
    request: BuyItemRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    item_result = await db.execute(select(ShopItem).where(ShopItem.id == request.item_id))
    item = item_result.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    if request.item_id in (current_user.owned_items or []) and item.item_type != "consumable":
        raise HTTPException(status_code=400, detail="Item already owned")

    try:
        new_balance = await spark_service.deduct_sparks(db, current_user.id, item.price_sparks)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    owned = list(current_user.owned_items or [])
    owned.append(request.item_id)
    current_user.owned_items = owned
    await db.commit()

    return BuyResponse(
        success=True,
        item_id=request.item_id,
        sparks_spent=item.price_sparks,
        new_balance=new_balance,
    )
