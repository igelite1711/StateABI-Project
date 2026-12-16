"""Write or verify the current source inventory; this is not authentication."""
import argparse
import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "SHA256SUMS.txt"
DIRECTORIES = (".github", "configs", "docs", "locks", "scripts", "src/stateabi", "tests")
ROOT_FILES = (
    ".editorconfig",
    ".markdownlint-cli2.jsonc",
    ".node-version",
    ".gitattributes",
    ".gitignore",
    "AGENTS.md",
    "CHANGELOG.md",
    "CODE_OF_CONDUCT.md",
    "CONTRIBUTING.md",
    "README.md",
    "ROADMAP.md",
    "SECURITY.md",
    "SUPPORT.md",
    "START-PROMPT.md",
    "package.json",
    "package-lock.json",
    "pyproject.toml",
)


def inventory():
    paths = [ROOT / name for name in ROOT_FILES]
    for name in DIRECTORIES:
        for path in (ROOT / name).rglob("*"):
            if "__pycache__" in path.parts or path.suffix in (".pyc", ".pyo"):
                continue
            if path.is_symlink():
                raise ValueError(f"Source inventory refuses symlinks: {path.relative_to(ROOT)}")
            if path.is_file():
                paths.append(path)
    return {
        path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(paths, key=lambda item: item.relative_to(ROOT).as_posix())
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Replace the inventory after reviewing changes")
    args = parser.parse_args()
    current = inventory()
    content = "".join(f"{value}  {name}\n" for name, value in current.items())
    if args.write:
        MANIFEST.write_text(content, encoding="utf-8", newline="\n")
        print(f"Wrote {len(current)} source checksums.")
        return 0
    if not MANIFEST.is_file() or MANIFEST.read_bytes() != content.encode("utf-8"):
        print("Source checksum inventory differs: review changes, then run scripts/checksums.py --write.")
        return 1
    print(f"Verified {len(current)} source checksums.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
