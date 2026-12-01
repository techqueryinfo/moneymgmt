from pydantic import BaseModel, Field

_RELATION = "^(self|spouse|child|parent|other)$"


class FamilyMemberCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    relation: str = Field(default="other", pattern=_RELATION)


class FamilyMemberUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    relation: str | None = Field(default=None, pattern=_RELATION)


class FamilyMemberOut(BaseModel):
    id: str
    name: str
    relation: str
    status: str
    user_id: str | None
