"""Non-invasive static validation of reorganized project paths."""
import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main():
    files = list((ROOT / "src").rglob("*.py"))
    for file in files:
        tree = ast.parse(file.read_text(encoding="utf-8"), str(file))
        for item in ast.walk(tree):
            if isinstance(item, ast.ImportFrom) and item.module and item.module.startswith("src."):
                target = ROOT.joinpath(*item.module.split("."))
                if not (target.with_suffix(".py").exists() or (target / "__init__.py").exists()):
                    raise RuntimeError(f"Broken import: {item.module} ({file})")
    for target in (
        ROOT / "src/ui/document/document_translation_controller.py",
        ROOT / "src/ui/image/image_translation_controller.py",
        ROOT / "src/ui/forms/main_window.ui",
        ROOT / "requirements/document.txt",
    ):
        if not target.is_file():
            raise FileNotFoundError(target)
    print(f"OK: {len(files)} Python source files; imports and expected layout valid")


if __name__ == "__main__":
    main()
