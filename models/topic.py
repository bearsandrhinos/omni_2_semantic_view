# Copied from https://github.com/exploreomni/omni-python-sdk/blob/main/models/topic.py
from typing import List, Optional
from pydantic import BaseModel

class Field(BaseModel):
    field_name: str
    fully_qualified_field_name: str
    description: Optional[str] = None
    synonyms: Optional[List[str]] = None
    date_type: Optional[str] = None

class Measure(Field):
    pass

class Dimension(Field):
    pass

class PrimaryKey(BaseModel):
    field_name: str

class View(BaseModel):
    name: str
    fully_scoped_table_name: str
    primary_key: List[PrimaryKey]
    aliases: Optional[List[str]] = None
    description: Optional[str] = None
    dimensions: List[Dimension]
    measures: List[Measure]

class Operand(BaseModel):
    field_name: str

class OnClause(BaseModel):
    operands: List[Operand]

class Relationship(BaseModel):
    id: str
    left_view_name: str
    right_view_name: str
    on: OnClause

class Topic(BaseModel):
    name: str
    views: List[View]
    relationships: List[Relationship]
    @staticmethod
    def model_validate(response):
        return Topic.parse_obj(response) 