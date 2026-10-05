"""POST /courses/{course_id}/modules, GET /courses/{course_id}/modules (E2-S2 AC1, AC3, AC6)."""

import uuid

from fastapi import APIRouter

from src.api.deps import CurrentUser, DbSession, OptionalUser
from src.api.schemas.course_schemas import CreateModuleRequest, ModuleListResponse, ModuleResponse
from src.service.course_service import build_course_service

router = APIRouter()


def _to_module_response(module: object) -> ModuleResponse:
    """`module` is a src.repository.models.Module row; typed as `object` here because api/ may
    not import repository/ directly (NFR-08, tests/architecture/test_layers.py)."""
    return ModuleResponse(
        module_id=module.id,  # type: ignore[attr-defined]
        course_id=module.course_id,  # type: ignore[attr-defined]
        title=module.title,  # type: ignore[attr-defined]
        order=module.order,  # type: ignore[attr-defined]
    )


@router.post("/{course_id}/modules", response_model=ModuleResponse, status_code=201)
async def add_module(
    course_id: uuid.UUID, body: CreateModuleRequest, db: DbSession, actor: CurrentUser
) -> ModuleResponse:
    module = await build_course_service(db).add_module(
        actor=actor, course_id=course_id, title=body.title, order=body.order
    )
    return _to_module_response(module)


@router.get("/{course_id}/modules", response_model=ModuleListResponse)
async def list_modules(
    course_id: uuid.UUID, db: DbSession, actor: OptionalUser
) -> ModuleListResponse:
    modules = await build_course_service(db).list_modules(actor=actor, course_id=course_id)
    return ModuleListResponse(items=[_to_module_response(module) for module in modules])
