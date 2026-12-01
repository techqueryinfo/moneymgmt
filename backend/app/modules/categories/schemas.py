from pydantic import BaseModel, Field


class CategoryCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    parent_id: str | None = None


class CategoryUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    parent_id: str | None = None


class CategoryOut(BaseModel):
    id: str
    name: str
    parent_id: str | None
    is_default: bool
    status: str
