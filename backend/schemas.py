from pydantic import BaseModel
from typing import Dict, Any


class RecordData(BaseModel):
    data: Dict[str, Any]