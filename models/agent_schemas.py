from pydantic import BaseModel
from langchain_core.messages import AnyMessage


class WebberAgent_Schema(BaseModel):
    messages: list[AnyMessage]
