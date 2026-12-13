def normalize_name(name: str) -> str:
    # PyPI treats "Django", "django" and "dj_ango"/"dj-ango" style names the same
    return name.strip().lower().replace("_", "-").replace(".", "-")


def parse_requirements(text: str) -> tuple[list[tuple[str, str]], list[str]]:
    packages: dict[str, str] = {}
    skipped: list[str] = []

    for raw_line in text.splitlines():
        # remove comments, environment markers and line-continuation backslashes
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
