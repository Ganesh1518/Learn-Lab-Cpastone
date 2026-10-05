"""Public course catalog: search/filter/paginate PUBLISHED courses (E3-S1).

Depends on repository/, types/, config/.
"""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from src.repository.course_repository import CourseRepository
from src.repository.models import Course
from src.types.enums import Difficulty
from src.types.errors import InvalidQueryParamException

_DEFAULT_PAGE = 1
_DEFAULT_LIMIT = 10
_MAX_LIMIT = 100


@dataclass(frozen=True)
class CatalogItem:
    course: Course
    instructor_name: str


@dataclass(frozen=True)
class CatalogPage:
    items: list[CatalogItem]
    page: int
    limit: int
    total_count: int


class CatalogService:
    def __init__(self, course_repository: CourseRepository) -> None:
        self._course_repository = course_repository

    async def browse(
        self,
        *,
        search: str | None,
        category: str | None,
        difficulty: Difficulty | None,
        page: int = _DEFAULT_PAGE,
        limit: int = _DEFAULT_LIMIT,
    ) -> CatalogPage:
        """E3-S1 AC1-AC6."""
        if page < 1:
            raise InvalidQueryParamException("page")
        if limit < 1 or limit > _MAX_LIMIT:
            raise InvalidQueryParamException("limit")

        rows, total_count = await self._course_repository.search_published(
            search=search,
            category=category,
            difficulty=difficulty,
            offset=(page - 1) * limit,
            limit=limit,
        )
        items = [CatalogItem(course=course, instructor_name=name) for course, name in rows]
        return CatalogPage(items=items, page=page, limit=limit, total_count=total_count)


def build_catalog_service(session: AsyncSession) -> CatalogService:
    """Factory used by the API layer so routers depend on service/, never repository/ directly
    (specs/design/folder-structure.md: "No api/ -> repository/ imports anywhere")."""
    return CatalogService(CourseRepository(session))
