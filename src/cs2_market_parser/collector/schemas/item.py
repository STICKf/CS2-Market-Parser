
from pydantic import BaseModel


class Item(BaseModel):
    id: int
    hash_name: str
    

class ItemsResponse(BaseModel):
    success: bool
    time: int
    items: list[Item]