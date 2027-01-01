"""Show the installed lighting presets in MkDocs without importing their code."""

from pathlib import Path
from textwrap import indent

CLI = Path(__file__).resolve().parent / "cli"
PRESETS = {
    "designs": ("rgb design", {".py", ".json"}),
    "animations": ("rgb animate", {".py"}),
    "animations/lightbar": ("lightbar anim", {".py"}),
    "designs/unified": ("unified apply", {".json"}),
    "animations/unified": ("unified anim", {".py"}),
}


def on_page_markdown(markdown, page, **kwargs):
    if page.file.src_uri != "12-examples.md":
        return markdown

    for folder, (command, extensions) in PRESETS.items():
        blocks = []
        for path in sorted((CLI / folder).iterdir()):
            if path.suffix not in extensions or path.name.startswith(("_", ".")):
                continue
            language = "python" if path.suffix == ".py" else "json"
            source = path.read_text(encoding="utf-8").rstrip("\n")
            blocks.append(
                f'??? example "`{path.name}`"\n\n'
                f"    ```bash\n    venator {command} {path.stem}\n    ```\n\n"
                f"    ```{language}\n{indent(source, '    ')}\n    ```"
            )

        marker = f"<!-- presets: {folder} -->"
        if marker not in markdown or not blocks:
            raise ValueError(f"Missing section or presets for {folder}")
        markdown = markdown.replace(marker, "\n\n".join(blocks))
    return markdown
