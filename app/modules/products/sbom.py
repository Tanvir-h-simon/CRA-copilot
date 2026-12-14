def normalize_name(name: str) -> str:
    """PEP 503 style: case, "_" and "." don't matter in PyPI names."""
    return name.strip().lower().replace("_", "-").replace(".", "-")


def parse_requirements(text: str) -> tuple[list[tuple[str, str]], list[str]]:
    """Return the pinned (name, version) pairs of a requirements.txt and the lines skipped."""
    packages: dict[str, str] = {}
    skipped: list[str] = []

    for raw_line in text.splitlines():
        # Drop comments, environment markers and line continuations
        line = raw_line.split("#")[0].split(";")[0].strip().rstrip("\\").strip()

        if line == "" or line.startswith("-"):
            continue

        if "==" not in line:
            skipped.append(line)
            continue

        name, version = line.split("==", 1)
        name = name.split("[")[0]
        version = version.strip()

        if name.strip() == "" or version == "":
            skipped.append(line)
            continue

        packages[normalize_name(name)] = version

    return list(packages.items()), skipped
