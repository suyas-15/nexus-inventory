from pydantic import BaseModel, Field


class WarehouseCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    location: str = Field(default="", max_length=200)


class WarehouseOut(BaseModel):
    id: int
    name: str
    location: str

    model_config = {"from_attributes": True}
