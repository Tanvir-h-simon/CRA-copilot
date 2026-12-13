"""Quick check of the scanner without Swagger.

Run from the project root:  uv run python -m scripts.scan_demo
"""
import time

import app.main  # noqa: F401  (loads all models)
from app.db.session import SessionLocal
from app.modules.products import repositories as products_repositories
from app.modules.products.models import Product
from app.modules.products.sbom import parse_requirements
from app.modules.scanner import repositories as scanner_repositories
from app.modules.scanner.services import scan_product

SBOM_FILE = "data/sboms/shop-backend-requirements.txt"

db = SessionLocal()
try:
    product = db.query(Product).order_by(Product.id).first()
    if product is None:
        print("No product found. Create one in Swagger first.")
        raise SystemExit(1)
    print(f"Product: {product.id} {product.name}")

    components = products_repositories.list_components(db, product.id)
    print(f"Components: {len(components)}")
    if len(components) == 0:
        with open(SBOM_FILE, encoding="utf-8") as f:
            packages, skipped = parse_requirements(f.read())
        products_repositories.replace_components(db, product.id, packages)
        print(f"Uploaded demo SBOM: {len(packages)} components, skipped {skipped}")

    print("Scanning... (first scan can take 30-60 seconds)")
    start = time.time()
    result = scan_product(db, product.id)
    print(f"Done in {time.time() - start:.1f} s")
    print(result)

    kev_findings = scanner_repositories.list_findings(db, product.id, status=None, only_kev=True)
    for finding in kev_findings:
        v = finding.vulnerability
        print(f"KEV: {finding.component.package_name} {finding.component.version} -> "
              f"{v.cve_id} {v.severity} {v.cvss_score} fixed in {v.fixed_version}")
finally:
    db.close()
