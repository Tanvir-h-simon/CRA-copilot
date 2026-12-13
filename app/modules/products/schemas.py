from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    slug: str = Field(min_length=1, max_length=200, pattern=r"^[a-z0-9-]+$")
    version: str = Field(min_length=1, max_length=50)
    on_eu_market: bool = True


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    version: str | None = Field(default=None, min_length=1, max_length=50)
    on_eu_market: bool | None = None


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    version: str
    on_eu_market: bool
    owner_id: int
    created_at: datetime


class ComponentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    package_name: str
    version: str
    ecosystem: str
    is_direct: bool


class SbomUploadResult(BaseModel):
    product_id: int
    components_saved: int
    skipped_lines: list[str]
