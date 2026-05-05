from __future__ import annotations

from pydantic import BaseModel, Field


class SecurityScheme(BaseModel):
    """One auth scheme from components.securitySchemes."""

    name: str
    type: str  # http, apiKey, oauth2, openIdConnect
    scheme: str | None = None  # For type=http (e.g., "bearer")
    bearer_format: str | None = None
    key_name: str | None = None  # Header/query/cookie name for apiKey
    location: str | None = None  # "header", "query", "cookie" for apiKey
    flows: dict | None = None  # oauth2 flows
    open_id_connect_url: str | None = None
    description: str | None = None


class Parameter(BaseModel):
    name: str
    location: str  # "query", "header", "path", "cookie"
    required: bool = False
    schema_type: str | None = None
    description: str | None = None
    schema_ref: str | None = None


class SchemaField(BaseModel):
    """A field within a schema definition. Recursive via properties."""

    name: str
    type: str
    description: str | None = None
    required: bool = False
    schema_ref: str | None = None
    items_type: str | None = None
    items_ref: str | None = None
    properties: list[SchemaField] | None = None


class RequestBody(BaseModel):
    content_type: str = "application/json"
    required: bool = False
    description: str | None = None
    schema_ref: str | None = None
    fields: list[SchemaField] = Field(default_factory=list)


class Response(BaseModel):
    status_code: str  # "200", "default", "2XX"
    description: str | None = None
    schema_ref: str | None = None
    content_types: list[str] = Field(default_factory=list)


class Endpoint(BaseModel):
    method: str
    path: str
    summary: str | None = None
    description: str | None = None
    operation_id: str | None = None
    tags: list[str] = Field(default_factory=list)
    parameters: list[Parameter] = Field(default_factory=list)
    request_body: RequestBody | None = None
    responses: list[Response] = Field(default_factory=list)
    security: list[dict] | None = None
    deprecated: bool = False
    filename: str = ""


class SchemaDefinition(BaseModel):
    name: str
    description: str | None = None
    type: str = "object"
    fields: list[SchemaField] = Field(default_factory=list)
    filename: str = ""


class Tag(BaseModel):
    name: str
    description: str | None = None
    endpoints: list[Endpoint] = Field(default_factory=list)
    filename: str = ""


class API(BaseModel):
    """Top-level model representing the entire parsed OpenAPI spec."""

    title: str
    version: str
    openapi_version: str
    base_url: str | None = None
    description: str | None = None
    security_schemes: list[SecurityScheme] = Field(default_factory=list)
    tags: list[Tag] = Field(default_factory=list)
    endpoints: list[Endpoint] = Field(default_factory=list)
    schemas: list[SchemaDefinition] = Field(default_factory=list)
