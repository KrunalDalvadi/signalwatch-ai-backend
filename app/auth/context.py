from pydantic import BaseModel


class CurrentContext(BaseModel):
    user_id: int
    org_id: int
    email: str
