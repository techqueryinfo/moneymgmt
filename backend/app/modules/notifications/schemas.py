from typing import Any

from pydantic import BaseModel


class AlertOut(BaseModel):
    alert_key: str
    alert_type: str
    title: str
    body: str
    severity: str
    meta: dict[str, Any]


class DismissIn(BaseModel):
    alert_key: str
