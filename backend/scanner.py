import os
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

SKIP_DIRS = {
    "node_modules", ".git", "dist", "build", "__pycache__",
    ".venv", "venv", ".next", "out", ".idea", ".vscode",
}

SUPPORTED_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".go",
    ".rs", ".rb", ".php", ".css", ".html", ".sql", ".sh",
    ".yaml", ".yml", ".json", ".md",
}

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen2.5:3b"


def _scan_files(directory: str) -> list[dict]:
    MAX_FILES = 100
    MAX_FILE_SIZE = 1024 * 1024 * 1024  # 1GB hard limit

    files = []
    for root, dirs, filenames in os.walk(directory):
        # skip unwanted dirs in-place
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]

        for filename in filenames:
            ext = os.path.splitext(filename)[1].lower()
            if ext not in SUPPORTED_EXTENSIONS:
                continue

            if len(files) >= MAX_FILES:
                break

            filepath = os.path.join(root, filename)
            rel_path = os.path.relpath(filepath, directory)

            if os.path.getsize(filepath) > MAX_FILE_SIZE:
                continue

            try:
                with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
            except Exception:
                continue

            if not content.strip():
                continue

            files.append({"path": rel_path, "content": content})

    return files


SIGNATURE_PATTERNS = [
    # Java/Kotlin
    r'^\s*(?:public|private|protected|static|final|override|suspend)[\w\s<>,\[\]]*\s+(\w+)\s*\(',
    # Python
    r'^\s*(?:async\s+)?def\s+(\w+)\s*\(',
    # TypeScript/JavaScript
    r'^\s*(?:export\s+)?(?:async\s+)?(?:function\s+(\w+)|const\s+(\w+)\s*=\s*(?:async\s+)?\()',
    # Class definitions
    r'^\s*(?:public\s+|abstract\s+|data\s+)?class\s+(\w+)',
    r'^\s*(?:export\s+)?(?:default\s+)?class\s+(\w+)',
    r'^\s*interface\s+(\w+)',
]

def _extract_signatures(content: str) -> list[str]:
    import re
    signatures = []
    for line in content.splitlines():
        for pattern in SIGNATURE_PATTERNS:
            match = re.match(pattern, line)
            if match:
                name = next((g for g in match.groups() if g), None)
                if name and not name.startswith("_"):
                    sig = line.strip().rstrip("{").strip()
                    if sig not in signatures:
                        signatures.append(sig)
                break
    return signatures[:20]  # max 20 imza


def _analyze_file(path: str, content: str) -> str:
    header = content[:300] if len(content) > 300 else content
    signatures = _extract_signatures(content)
    sigs_text = "\n".join(signatures) if signatures else ""

    prompt = (
        f"File: {path}\n\n"
        f"{header}\n\n"
        f"Signatures found:\n{sigs_text}\n\n"
        "In 2 lines:\n"
        "1. What this file does\n"
        "2. List key function/class names only\n"
        "Be concise. No preamble."
    )

    try:
        res = requests.post(
            OLLAMA_URL,
            json={"model": MODEL, "prompt": prompt, "stream": False},
            timeout=30,
        )
        res.raise_for_status()
        return res.json().get("response", "").strip()
    except Exception as e:
        return f"Could not analyze: {e}"


def count_files(directory: str) -> int:
    files = _scan_files(directory)
    return len(files)


def generate_claude_md(directory: str) -> str:
    files = _scan_files(directory)

    if not files:
        return "# Project\n\nNo source files found."

    lines = [
        "# Project Overview",
        f"Root: `{os.path.basename(directory)}`",
        "",
        "## File Map",
    ]

    results: dict[str, str] = {}
    with ThreadPoolExecutor(max_workers=5) as executor:
        future_to_path = {
            executor.submit(_analyze_file, f["path"], f["content"]): f["path"]
            for f in files
        }
        for future in as_completed(future_to_path):
            path = future_to_path[future]
            try:
                results[path] = future.result()
            except Exception:
                results[path] = "Could not analyze"

    for file in files:
        lines.append(f"\n### `{file['path']}`")
        lines.append(results.get(file["path"], ""))

    lines += [
        "",
        "## Rules",
        "- Always respond in minimum tokens",
        "- No explanations unless explicitly asked",
        "- Return only changed code, not full files",
        "- Reference files by path when relevant",
        "- Read existing files before writing. Don't re-read unless changed.",
        "- Thorough in reasoning, concise in output.",
        "- Skip files over 100KB unless required.",
        "- No sycophantic openers or closing fluff.",
        "- No emojis or em-dashes.",
        "- Do not guess APIs, versions, flags, commit SHAs, or package names. Verify by reading code or docs before asserting.",
    ]

    content = "\n".join(lines)
    token_estimate = max(1, int(len(content.split()) * 1.3))
    return content, len(files), token_estimate
