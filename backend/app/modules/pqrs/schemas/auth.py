from uuid import UUID

from pydantic import BaseModel, ConfigDict, model_validator

from app.modules.pqrs.models.funcionario import FuncionarioRole


class LoginRequest(BaseModel):
    username: str | None = None
    email: str | None = None
    password: str

    @model_validator(mode="after")
    def validar_identificador(self) -> "LoginRequest":
        if not (self.username and self.username.strip()) and not (
            self.email and self.email.strip()
        ):
            raise ValueError("Debe proporcionar 'username' o 'email'.")
        return self


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    role: FuncionarioRole
    user_id: UUID | None = None
    organization_id: str | None = None


class RefreshRequest(BaseModel):
    refresh_token: str


class FuncionarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    username: str
    full_name: str | None
    role: FuncionarioRole
    area_id: UUID | None
    is_active: bool


class FuncionarioCreate(BaseModel):
    username: str
    password: str
    full_name: str | None = None
    role: FuncionarioRole = FuncionarioRole.ANALISTA
    area_id: UUID | None = None
