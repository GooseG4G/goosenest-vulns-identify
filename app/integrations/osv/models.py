from pydantic import BaseModel, ConfigDict

__all__ = ["OsvEntity"]


class OsvEntity(BaseModel):
    model_config = ConfigDict(
        extra="allow",
        populate_by_name=True,
        serialize_by_alias=True,
    )
