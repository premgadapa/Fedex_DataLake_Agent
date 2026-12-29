from pydantic import BaseModel
from typing import List


class WebberAgent_Schema(BaseModel):
    messages: List[str]
    result: str
