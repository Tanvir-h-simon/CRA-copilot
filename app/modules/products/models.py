from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    slug: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    version: Mapped[str] = mapped_column(String(50))
    on_eu_market: Mapped[bool] = mapped_column(default=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # passive_deletes: let Postgres delete the components (ON DELETE CASCADE),
    # so SQLAlchemy doesn't have to load them first (async can't lazy-load)
    components: Mapped[list["Component"]] = relationship(
        back_populates="product", cascade="all, delete-orphan", passive_deletes=True
    )


class Component(Base):
    __tablename__ = "components"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    package_name: Mapped[str] = mapped_column(String(200))
    version: Mapped[str] = mapped_column(String(100))
    ecosystem: Mapped[str] = mapped_column(String(50), default="PyPI")
    is_direct: Mapped[bool] = mapped_column(default=True)

    # lazy="selectin": load the product together with the component (async needs eager loading)
    product: Mapped["Product"] = relationship(back_populates="components", lazy="selectin")
