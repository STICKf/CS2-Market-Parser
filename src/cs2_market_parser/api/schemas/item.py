from pydantic import BaseModel, ConfigDict


class ItemResponse(BaseModel):
    id: int
    hash_name: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class ItemActiveUpdate(BaseModel):
    is_active: bool