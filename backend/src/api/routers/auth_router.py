"""POST /auth/register, POST /auth/login (E1-S1, E1-S2)."""

from fastapi import APIRouter, Request

from src.api.deps import CorrelationId, DbSession, SettingsDep
from src.api.schemas.auth_schemas import (
    LoginRequest,
    LoginResponse,
    RegisterRequest,
    RegisterResponse,
)
from src.service.audit_service import build_audit_service
from src.service.auth_service import build_auth_service

router = APIRouter()


@router.post("/register", response_model=RegisterResponse, status_code=201)
async def register(
    body: RegisterRequest, db: DbSession, correlation_id: CorrelationId
) -> RegisterResponse:
    auth_service = build_auth_service(db)
    user = await auth_service.register(email=body.email, password=body.password, name=body.name)

    await build_audit_service(db).log_user_created(user_id=user.id, correlation_id=correlation_id)

    return RegisterResponse(
        user_id=user.id,
        email=user.email,
        name=user.name,
        role=user.role,
        created_at=user.created_at,
    )


@router.post("/login", response_model=LoginResponse)
async def login(
    body: LoginRequest, db: DbSession, settings: SettingsDep, request: Request
) -> LoginResponse:
    auth_service = build_auth_service(db)
    client_ip = request.client.host if request.client else "unknown"
    token = await auth_service.login(
        email=body.email,
        password=body.password,
        jwt_secret=settings.jwt_secret,
        jwt_expires_in=settings.jwt_expires_in,
        ip_address=client_ip,
    )
    return LoginResponse(access_token=token.access_token, expires_in=token.expires_in)
