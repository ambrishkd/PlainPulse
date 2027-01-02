import secrets
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.db.models import Site
from app.services.seed_demo import ensure_demo_site

router = APIRouter(prefix="/api/v1", tags=["sites"])


class SiteCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    domain: str = Field(min_length=3, max_length=255)


class SiteOut(BaseModel):
    id: str
    name: str
    domain: str
    public_key: str
    is_demo: bool


def _to_out(site: Site) -> SiteOut:
    return SiteOut(
        id=str(site.id),
        name=site.name,
        domain=site.domain,
        public_key=site.public_key,
        is_demo=site.is_demo,
    )


@router.get("/guest/site", response_model=SiteOut)
async def get_guest_site(db: DbSession) -> SiteOut:
    site = await ensure_demo_site(db)
    return _to_out(site)


@router.get("/sites", response_model=list[SiteOut])
async def list_sites(current_user: CurrentUser, db: DbSession) -> list[SiteOut]:
    stmt = select(Site).where(Site.owner_id == current_user.id).order_by(Site.created_at.desc())
    rows = (await db.scalars(stmt)).all()
    return [_to_out(site) for site in rows]


@router.post("/sites", response_model=SiteOut, status_code=status.HTTP_201_CREATED)
async def create_site(payload: SiteCreate, current_user: CurrentUser, db: DbSession) -> SiteOut:
    clean_domain = (
        payload.domain.strip()
        .lower()
        .removeprefix("https://")
        .removeprefix("http://")
        .split("/")[0]
    )
    site = Site(
        owner_id=current_user.id,
        name=payload.name.strip(),
        domain=clean_domain,
        public_key=f"pp_live_{secrets.token_hex(8)}",
        is_demo=False,
    )
    db.add(site)
    await db.commit()
    await db.refresh(site)
    return _to_out(site)


@router.delete("/sites/{site_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_site(site_id: UUID, current_user: CurrentUser, db: DbSession) -> None:
    site = await db.scalar(select(Site).where(Site.id == site_id, Site.owner_id == current_user.id))
    if not site:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Site not found")
    await db.delete(site)
    await db.commit()
