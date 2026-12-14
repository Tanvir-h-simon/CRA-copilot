from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.modules.products.models import Product
from app.modules.scanner.models import Vulnerability


class Incident(Base):
    __tablename__ = "incidents"
    __table_args__ = (
        UniqueConstraint("product_id", "vulnerability_id", name="uq_incidents_product_vulnerability"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    vulnerability_id: Mapped[int] = mapped_column(
        ForeignKey("vulnerabilities.id", ondelete="CASCADE")
    )
    status: Mapped[str] = mapped_column(String(30), default="open")

    # CRA clocks
    aware_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    early_warning_due: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    notification_due: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    fix_available_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    final_report_due: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # lazy="selectin": always load product and vulnerability with the incident (needed for async)
    product: Mapped[Product] = relationship(lazy="selectin")
    vulnerability: Mapped[Vulnerability] = relationship(lazy="selectin")
