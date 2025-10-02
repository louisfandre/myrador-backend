from pydantic import BaseModel
from datetime import datetime

class DocumentQuestionBase(BaseModel):
    question: str
    answer: str

class DocumentQuestionCreate(DocumentQuestionBase):
    pass

class DocumentQuestionResponse(DocumentQuestionBase):
    id: int
    document_id: int
    asked_by: str
    created_at: datetime

    class Config:
        from_attributes = True
