from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.modules.products.models import Component


class Vulnerability(Base):
    __tablename__ = "vulnerabilities"

    id: Mapped[int] = mapped_column(primary_key=True)
    osv_id: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    cve_id: Mapped[str | None] = mapped_column(String(50), index=True)
    summary: Mapped[str] = mapped_column(Text, default="")
    severity: Mapped[str] = mapped_column(String(20), default="UNKNOWN")
    cvss_score: Mapped[float | None] = mapped_column()
    cwe: Mapped[str | None] = mapped_column(String(50))
    fixed_version: Mapped[str | None] = mapped_column(String(100))
    in_kev: Mapped[bool] = mapped_column(default=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Finding(Base):
    __tablename__ = "findings"
    __table_args__ = (
        UniqueConstraint("component_id", "vulnerability_id", name="uq_findings_component_vulnerability"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    component_id: Mapped[int] = mapped_column(
        ForeignKey("components.id", ondelete="CASCADE"), index=True
    )
    vulnerability_id: Mapped[int] = mapped_column(
        ForeignKey("vulnerabilities.id", ondelete="CASCADE"), index=True
    )
    status: Mapped[str] = mapped_column(String(20), default="open")
    found_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # lazy="selectin": load component and vulnerability together with the finding
    # (async SQLAlchemy can't load them later on attribute access)
    component: Mapped[Component] = relationship(lazy="selectin")
    vulnerability: Mapped[Vulnerability] = relationship(lazy="selectin")
