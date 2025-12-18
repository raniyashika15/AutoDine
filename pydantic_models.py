from pydantic import BaseModel,Field
from typing import Literal
from datetime import time,date
from typing import Optional

class ClassificationSchema(BaseModel):
    intent: Literal["book", "cancel","infocollector","chatbot","availability"] = Field(description="The intent of the user query, either 'book' or 'cancel' or 'INFOcollector' or 'chatbot'")
    
class SQLQuerySchema(BaseModel):
    query: str = Field(description="The  SQL query of the user query, a valid SQL query string")
    
class QueryEvaluator(BaseModel):
    query_feedback: str = Field(description="Feedback on the query , scopes of improvement in syntax or matching with user request etc. if any")
    query_approved: Literal["Yes", "No"] = Field(description="Approval status of the query,is it correct in syntax and matches with the user request, either 'Yes' or 'No'")
    
class infoCollectorSchema(BaseModel):
    booker_name: str | None = Field(default = None ,description="Name of the person booking the table, if provided")
    num_persons: str = Field(default="not mentioned",description="Number of persons for the booking, if provided")
    booking_time: str | None = Field(default = None, description="Time of the booking, if provided")
    booking_date: str | None = Field(default = None, description="Date of the booking, if provided")
    
class Booking_slot_checker_schema(BaseModel):
    booking_confirm: Literal["yes","no"] = Field(description="Whether the booking can be confirmed or not, either 'yes' if available available in available_times or else 'no'.")
    available_times: list[int] = Field(description="A list of available booking hours (e.g., [10, 11, 12, ...]).") 

class DatetimeFormatterSchema(BaseModel):
    formatted_time: Optional[str] = Field(default=None, description="The formatted time in HH:MM format (e.g., '14:30').")
    formatted_date: Optional[str] = Field(default=None, description="The formatted date in YYYY-MM-DD format (e.g., '2023-09-15').")

class CancelInfoSchema(BaseModel):
    booker_name: Optional[str] = None
    booking_date: Optional[str] = None
    booking_time: Optional[str] = None
