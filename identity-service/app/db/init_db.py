import asyncio
import uuid

from sqlalchemy import func, select

from app.core.database import AsyncSessionLocal
from app.models.genome import Role


async def init_db() -> None:
    async with AsyncSessionLocal() as session:
        async with session.begin():
            result = await session.execute(select(func.count(Role.id)))
            count = int(result.scalar_one() or 0)
            if count > 0:
                return

            admin4_id = uuid.uuid4()
            admin4 = Role(
                id=admin4_id,
                slug="ADMIN_4",
                name="Founder",
                parent_id=None,
                is_immutable=True,
                path="ADMIN_4",
            )

            admin3 = Role(
                id=uuid.uuid4(),
                slug="ADMIN_3",
                name="Director",
                parent_id=admin4_id,
                is_immutable=False,
                path="ADMIN_4.ADMIN_3",
            )

            session.add_all([admin4, admin3])


def run() -> None:
    asyncio.run(init_db())


if __name__ == "__main__":
    run()
