"""NFR-08: layered architecture — no layer may import from a layer above it in the chain
Types -> Config -> Repository -> Service -> API, and api/ may never import repository/ directly
(specs/design/folder-structure.md: "No api/ -> repository/ imports anywhere").
"""

import ast
from pathlib import Path

SRC_ROOT = Path(__file__).resolve().parents[2] / "src"

ALLOWED_IMPORTS: dict[str, set[str]] = {
    "types": set(),
    "config": {"types"},
    "repository": {"types", "config"},
    "service": {"types", "config", "repository"},
    "api": {"types", "config", "service"},
}


def _layer_imports(file_path: Path) -> set[str]:
    tree = ast.parse(file_path.read_text(), filename=str(file_path))
    imported_layers: set[str] = set()

    for node in ast.walk(tree):
        module: str | None = None
        if isinstance(node, ast.Import):
            for alias in node.names:
                module = alias.name
                _record_layer(module, imported_layers)
        elif isinstance(node, ast.ImportFrom) and node.module:
            module = node.module
            _record_layer(module, imported_layers)

    return imported_layers


def _record_layer(module: str, imported_layers: set[str]) -> None:
    parts = module.split(".")
    if len(parts) >= 2 and parts[0] == "src":
        imported_layers.add(parts[1])


def _iter_layer_files(layer: str):
    layer_dir = SRC_ROOT / layer
    return [p for p in layer_dir.rglob("*.py") if p.name != "__init__.py"]


def test_no_layer_imports_from_a_disallowed_layer() -> None:
    violations: list[str] = []

    for layer, allowed in ALLOWED_IMPORTS.items():
        for file_path in _iter_layer_files(layer):
            for imported_layer in _layer_imports(file_path):
                if imported_layer == layer:
                    continue
                if imported_layer not in ALLOWED_IMPORTS:
                    continue
                if imported_layer not in allowed:
                    violations.append(
                        f"{file_path.relative_to(SRC_ROOT)} ({layer}) imports from "
                        f"disallowed layer '{imported_layer}'"
                    )

    assert not violations, "Layering violations found:\n" + "\n".join(violations)


def test_api_never_imports_repository_directly() -> None:
    violations = [
        str(file_path.relative_to(SRC_ROOT))
        for file_path in _iter_layer_files("api")
        if "repository" in _layer_imports(file_path)
    ]

    assert not violations, "api/ must not import repository/ directly:\n" + "\n".join(violations)
