import os
from pathlib import Path
import questionary
import pathspec
import pyperclip
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.progress import track

console = Console()

OUTPUT_FILENAME = "_project_context.md"
LARGE_FILE_THRESHOLD_KB = 100

DEFAULT_IGNORE_DIRS = {
    ".git", "__pycache__", "node_modules", "venv", ".venv", "env",
    ".idea", ".vscode", "dist", "build", ".next", ".nuxt", "coverage",
    ".pytest_cache", ".mypy_cache", "target", "vendor"
}

DEFAULT_IGNORE_FILES = {
    OUTPUT_FILENAME, ".DS_Store", "Thumbs.db", "package-lock.json",
    "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "Cargo.lock", "composer.lock"
}

BINARY_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".webp", ".bmp", ".svg",
    ".mp4", ".mp3", ".wav", ".avi", ".mov", ".pdf", ".doc", ".docx",
    ".xls", ".xlsx", ".ppt", ".pptx", ".zip", ".tar", ".gz", ".rar",
    ".7z", ".exe", ".dll", ".so", ".dylib", ".pyc", ".pyo", ".class",
    ".o", ".obj", ".bin", ".dat", ".db", ".sqlite", ".sqlite3", ".woff",
    ".woff2", ".ttf", ".eot", ".otf"
}


def load_gitignore_spec(root_path: Path):
    gitignore_path = root_path / ".gitignore"
    patterns = []
    if gitignore_path.exists():
        try:
            with open(gitignore_path, "r", encoding="utf-8") as f:
                patterns = f.read().splitlines()
        except Exception:
            pass
    return pathspec.PathSpec.from_lines("gitwildmatch", patterns)


def is_ignored(rel_path: Path, is_dir: bool, spec: pathspec.PathSpec) -> bool:
    name = rel_path.name
    if is_dir and name in DEFAULT_IGNORE_DIRS:
        return True
    if not is_dir:
        if name in DEFAULT_IGNORE_FILES:
            return True
        if rel_path.suffix.lower() in BINARY_EXTENSIONS:
            return True

    rel_str = rel_path.as_posix()
    if is_dir:
        rel_str += "/"
    return spec.match_file(rel_str)


def mask_env_content(content: str) -> str:
    masked_lines = []
    for line in content.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in line:
            masked_lines.append(line)
            continue
        key, _ = line.split("=", 1)
        masked_lines.append(f"{key}=***REDACTED***")
    return "\n".join(masked_lines)


def build_tree(current_dir: Path, root_dir: Path, spec: pathspec.PathSpec, allowed_top_dirs: set, prefix: str = "") -> list[str]:
    lines = []
    try:
        items = sorted(current_dir.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
    except PermissionError:
        return lines

    filtered_items = []
    for item in items:
        rel_path = item.relative_to(root_dir)
        if current_dir == root_dir and item.is_dir() and item.name not in allowed_top_dirs:
            continue
        if not is_ignored(rel_path, item.is_dir(), spec):
            filtered_items.append(item)

    for idx, item in enumerate(filtered_items):
        is_last = idx == len(filtered_items) - 1
        connector = "└── " if is_last else "├── "
        lines.append(f"{prefix}{connector}{item.name}")

        if item.is_dir():
            extension = "    " if is_last else "│   "
            lines.extend(build_tree(item, root_dir, spec, allowed_top_dirs, prefix + extension))

    return lines


def main():
    console.print(Panel.fit(
        "[bold cyan]🤖 VIBEPACK[/bold cyan] — [dim]Codebase-to-Prompt Context Generator[/dim]",
        border_style="cyan"
    ))

    cwd = Path.cwd()
    path_choice = questionary.select(
        "Pilih folder proyek yang akan dipindai:",
        choices=[
            questionary.Choice(f"📁 Gunakan folder saat ini ({cwd})", value="cwd"),
            questionary.Choice("⌨️  Ketik / paste path folder lain", value="custom")
        ]
    ).ask()

    if not path_choice:
        return

    if path_choice == "cwd":
        target_path = cwd
    else:
        custom_str = questionary.text("Masukkan path folder proyek:").ask()
        if not custom_str:
            return
        target_path = Path(custom_str.strip().strip('"').strip("'")).expanduser().resolve()

    if not target_path.exists() or not target_path.is_dir():
        console.print(f"[bold red]❌ Error:[/bold red] Folder tidak ditemukan -> {target_path}")
        return

    spec = load_gitignore_spec(target_path)
    top_dirs = sorted([
        d.name for d in target_path.iterdir()
        if d.is_dir() and not is_ignored(d.relative_to(target_path), True, spec)
    ], key=str.lower)

    allowed_top_dirs = set(top_dirs)
    if top_dirs:
        selected_dirs = questionary.checkbox(
            "Pilih folder yang ingin disertakan (Spasi = centang/hapus, Enter = lanjut):",
            choices=[questionary.Choice(d, checked=True) for d in top_dirs]
        ).ask()
        if selected_dirs is None:
            return
        allowed_top_dirs = set(selected_dirs)

    candidate_files = []
    for root, dirs, files in os.walk(target_path):
        root_p = Path(root)
        if root_p == target_path:
            dirs[:] = [d for d in dirs if d in allowed_top_dirs and not is_ignored(Path(d), True, spec)]
        else:
            dirs[:] = [d for d in dirs if not is_ignored((root_p / d).relative_to(target_path), True, spec)]

        dirs.sort(key=str.lower)
        files.sort(key=str.lower)

        for file in files:
            file_p = root_p / file
            rel_p = file_p.relative_to(target_path)
            if not is_ignored(rel_p, False, spec):
                candidate_files.append(file_p)

    packed_files = []

    for file_p in track(candidate_files, description="[cyan]Memindai & mengemas file...[/cyan]"):
        rel_p = file_p.relative_to(target_path)
        size_kb = file_p.stat().st_size / 1024

        if size_kb > LARGE_FILE_THRESHOLD_KB:
            include_large = questionary.confirm(
                f"⚠️  File besar terdeteksi: '{rel_p.as_posix()}' ({size_kb:.1f} KB / ~{int((size_kb*1024)/4):,} token). Tetap masukkan?",
                default=False
            ).ask()
            if not include_large:
                continue

        try:
            with open(file_p, "r", encoding="utf-8") as f:
                content = f.read()
        except Exception:
            continue

        if file_p.name == ".env" or file_p.name.startswith(".env."):
            content = mask_env_content(content)

        est_tokens = max(1, len(content) // 4)
        packed_files.append({
            "path": rel_p.as_posix(),
            "content": content,
            "tokens": est_tokens
        })

    tree_lines = [f"{target_path.name}/"] + build_tree(target_path, target_path, spec, allowed_top_dirs)
    tree_str = "\n".join(tree_lines)

    intro_prompt = (
        f"# Project Context: {target_path.name}\n\n"
        "Berikut adalah struktur direktori dan isi lengkap kode sumber proyek ini. "
        "Gunakan bagian Directory Structure untuk memahami arsitektur proyek, dan jadikan konten di dalam tag `<file>` sebagai sumber referensi utama.\n\n"
    )

    tree_section = f"## Directory Structure\n```text\n{tree_str}\n```\n\n## Codebase Files\n\n"

    file_blocks = []
    for item in packed_files:
        file_blocks.append(f'<file path="{item["path"]}">\n{item["content"]}\n</file>')

    final_output = intro_prompt + tree_section + "\n\n".join(file_blocks) + "\n"
    total_tokens = len(final_output) // 4

    output_path = target_path / OUTPUT_FILENAME
    with open(output_path, "w", encoding="utf-8") as out:
        out.write(final_output)

    console.print("\n[bold green]✅ Berhasil dikemas![/bold green]")
    console.print(f"📄 File tersimpan di : [bold]{output_path}[/bold]")
    console.print(f"📦 Total file masuk  : [bold]{len(packed_files)} file[/bold]")

    token_color = "green" if total_tokens < 50000 else ("yellow" if total_tokens < 120000 else "red")
    console.print(f"🪙 Estimasi Token    : [bold {token_color}]~{total_tokens:,} token[/bold {token_color}]\n")

    if packed_files:
        top_5 = sorted(packed_files, key=lambda x: x["tokens"], reverse=True)[:5]
        table = Table(title="🔥 Top 5 File Paling Banyak Memakan Token", border_style="dim")
        table.add_column("Rank", justify="center", style="cyan")
        table.add_column("Path File", style="white")
        table.add_column("Est. Token", justify="right", style="yellow")
        table.add_column("Porsi", justify="right", style="magenta")

        for idx, f in enumerate(top_5, 1):
            pct = (f["tokens"] / total_tokens * 100) if total_tokens > 0 else 0
            table.add_row(str(idx), f["path"], f"~{f['tokens']:,}", f"{pct:.1f}%")
        console.print(table)
        console.print()

    copy_prompt = "📋 Salin hasil ke Clipboard (Ctrl+V)?"
    if total_tokens > 30000:
        copy_prompt += f" [⚠️ Ukuran besar (~{total_tokens:,} token), upload file .md lebih disarankan]"

    if questionary.confirm(copy_prompt, default=(total_tokens <= 30000)).ask():
        try:
            pyperclip.copy(final_output)
            console.print("[bold green]✨ Teks berhasil disalin ke clipboard! Siap paste ke AI.[/bold green]")
        except Exception as e:
            console.print(f"[red]Gagal menyalin ke clipboard: {e}[/red]")


if __name__ == "__main__":
    main()
