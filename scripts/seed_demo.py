"""Fill the database with demo data and scan it. No Swagger needed.

Run from the project root:  uv run python -m scripts.seed_demo

- creates the admin user admin@cra.dev / admin12345 (if no admin exists yet)
- creates 3 demo products and uploads their requirements files
- scans every product (OSV.dev + CISA KEV) and opens CRA incidents
- prints a short report
Safe to run again: existing data is reused, nothing is duplicated.
"""
import asyncio
import time

import app.main  # noqa: F401  (loads all models)
from app.core.security import hash_password
from app.db.session import AsyncSessionLocal, async_engine
from app.modules.auth import repositories as auth_repositories
from app.modules.auth.models import User
from app.modules.incidents import services as incidents_services
from app.modules.products import repositories as products_repositories
from app.modules.products import services as products_services
from app.modules.products.schemas import ProductCreate
from app.modules.scanner import services as scanner_services

ADMIN_EMAIL = "admin@cra.dev"
ADMIN_PASSWORD = "admin12345"

DEMO_PRODUCTS = [
    {
        "name": "Shop Backend",
        "slug": "shop-backend",
        "version": "2.1",
        "on_eu_market": True,
        "sbom": "data/sboms/shop-backend-requirements.txt",
    },
    {
        "name": "Analytics Dashboard",
        "slug": "analytics-dashboard",
        "version": "1.4",
        "on_eu_market": True,
        "sbom": "data/sboms/analytics-dashboard-requirements.txt",
    },
    {
        "name": "Internal Tool",
        "slug": "internal-tool",
        "version": "0.9",
        "on_eu_market": False,
        "sbom": "data/sboms/internal-tool-requirements.txt",
    },
]


async def get_or_create_admin(db) -> User:
    admin = await auth_repositories.get_first_admin(db)
    if admin is not None:
        print(f"Admin user: {admin.email} (already exists)")
        return admin
    admin = await auth_repositories.create_user(db, ADMIN_EMAIL, hash_password(ADMIN_PASSWORD), "admin")
    print(f"Admin user created: {ADMIN_EMAIL} / {ADMIN_PASSWORD}")
    return admin


async def main() -> None:
    async with AsyncSessionLocal() as db:
        admin = await get_or_create_admin(db)

        for demo in DEMO_PRODUCTS:
            product = await products_repositories.get_product_by_slug(db, demo["slug"])
            if product is None:
                data = ProductCreate(
                    name=demo["name"],
                    slug=demo["slug"],
                    version=demo["version"],
                    on_eu_market=demo["on_eu_market"],
                )
                product = await products_services.create_product(db, data, owner_id=admin.id)
                print(f"\nProduct created: {product.name}")
            else:
                print(f"\nProduct exists: {product.name}")

            with open(demo["sbom"], encoding="utf-8") as f:
                upload = await products_services.replace_sbom(db, product, f.read())
            print(f"  SBOM: {upload.components_saved} components (skipped: {upload.skipped_lines})")

            print("  Scanning... (the first scan can take up to a minute)")
            start = time.time()
            result = await scanner_services.scan_product(db, product)
            print(
                f"  Done in {time.time() - start:.0f}s: {result.findings_total} findings, "
                f"KEV: {result.kev_cve_ids}, incidents opened: {result.incidents_opened}"
            )

        print("\nOpen CRA incidents:")
        incidents = await incidents_services.list_incidents(db, None, None, open_only=True)
        if not incidents:
            print("  none")
        for incident in incidents:
            print(
                f"  #{incident.id} {incident.product_name}: {incident.cve_id} ({incident.severity}) "
                f"-> next: {incident.next_deadline}, {incident.hours_left} hours left"
            )
    await async_engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
