"""Pydantic request schemas for the REST API (responses are plain dicts produced by services)."""
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

Diet = Literal["veg", "nonveg", "jain", "eggetarian"]
City = Literal["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"]


class AddressIn(BaseModel):
    label: str = Field(default="Home", max_length=60)
    line1: str = Field(min_length=3, max_length=255)
    city: City
    lat: Optional[float] = Field(default=None, ge=-90, le=90)
    lng: Optional[float] = Field(default=None, ge=-180, le=180)
    is_default: bool = False


class SignupIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8, max_length=128)
    city: City
    diet: Diet
    allergens: List[str] = Field(default_factory=list, max_length=20)
    default_budget: Optional[float] = Field(default=None, gt=0, le=100000)
    address: Optional[AddressIn] = None


class LoginIn(BaseModel):
    email: str
    password: str


class ProfileUpdateIn(BaseModel):
    name: Optional[str] = Field(default=None, max_length=120)
    city: Optional[City] = None
    diet: Optional[Diet] = None
    allergens: Optional[List[str]] = Field(default=None, max_length=20)
    default_budget: Optional[float] = Field(default=None, ge=0, le=100000)


class EvalTokenIn(BaseModel):
    diet: Diet
    allergens: List[str] = Field(default_factory=list, max_length=20)
    city: City
    budget: Optional[float] = Field(default=None, gt=0, le=100000)


class CartItemIn(BaseModel):
    dish_id: str = Field(pattern=r"^D\d{4}$")
    quantity: int = Field(ge=0, le=20)
    mode: Literal["add", "set"] = "add"
    budget: Optional[float] = Field(default=None, ge=0)


class PreviewIn(BaseModel):
    budget: Optional[float] = Field(default=None, ge=0)


class PlaceOrderIn(BaseModel):
    confirmation_id: str = Field(min_length=1, max_length=128)
    high_value_ack: bool = False


class CancelIn(BaseModel):
    reason: Optional[str] = Field(default=None, max_length=200)


class ChatIn(BaseModel):
    conversation_id: Optional[str] = None
    message: str = Field(min_length=1, max_length=2000)
