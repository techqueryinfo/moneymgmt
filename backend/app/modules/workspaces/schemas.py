from pydantic import BaseModel, Field


class WorkspaceCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    type: str = Field(default="family", pattern="^(personal|family)$")


class WorkspaceOut(BaseModel):
    id: str
    name: str
    type: str
    currency: str
    timezone: str
