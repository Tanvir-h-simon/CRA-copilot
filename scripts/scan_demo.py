"""Quick check of the scanner without Swagger: scans the first product.

Run from the project root:  uv run python -m scripts.scan_demo
(For the full demo data use scripts.seed_demo instead.)
"""
import asyncio
import time

import app.main  # noqa: F401  (loads all models)
from app.db.session import AsyncSessionLocal, async_engine
from app.modules.products import repositories as products_repositories
from app.modules.scanner import repositories as scanner_repositories
from app.modules.scanner import services as scanner_services


async def main() -> None:
    async with AsyncSessionLocal() as db:
        products = await products_repositories.list_products(db, None, None, skip=0, limit=1)
        if not products:
            raise SystemExit("No product found. Run: uv run python -m scripts.seed_demo")
        product = products[0]
        print(f"Product: {product.id} {product.name}")

        print("Scanning... (first scan can take 30-60 seconds)")
        start = time.time()
        result = await scanner_services.scan_product(db, product)
        print(f"Done in {time.time() - start:.1f} s")
        print(result)

        kev_findings = await scanner_repositories.list_findings(db, product.id, status=None, only_kev=True)
        for finding in kev_findings:
            v = finding.vulnerability
            print(f"KEV: {finding.component.package_name} {finding.component.version} -> "
                  f"{v.cve_id} {v.severity} {v.cvss_score} fixed in {v.fixed_version}")
    await async_engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
