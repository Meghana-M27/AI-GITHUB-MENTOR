"""
Static repository analyzer. Walks the cloned repo on disk and derives:
languages, frameworks, dependency lists, folder structure, README excerpt,
and presence flags for Docker/CI/tests.

Pure filesystem inspection - no AI calls here, so it's fast and free.
"""
import json
import os
import re

EXT_LANGUAGE_MAP = {
    ".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript", ".ts": "TypeScript",
    ".tsx": "TypeScript", ".java": "Java", ".go": "Go", ".rb": "Ruby", ".php": "PHP",
    ".c": "C", ".cpp": "C++", ".cc": "C++", ".h": "C/C++ Header", ".cs": "C#",
    ".rs": "Rust", ".kt": "Kotlin", ".swift": "Swift", ".sql": "SQL", ".html": "HTML",
    ".css": "CSS", ".scss": "SCSS", ".vue": "Vue", ".dart": "Dart", ".sh": "Shell",
    ".yml": "YAML", ".yaml": "YAML", ".json": "JSON", ".md": "Markdown",
}

IGNORE_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build",
    ".next", ".nuxt", "target", "vendor", ".pytest_cache", ".mypy_cache", "coverage",
}

FRAMEWORK_SIGNALS = {
    "React": ["package.json:react"],
    "Next.js": ["package.json:next"],
    "Vue": ["package.json:vue"],
    "Angular": ["package.json:@angular/core"],
    "Express": ["package.json:express"],
    "Django": ["requirements.txt:django", "pyproject.toml:django"],
    "Flask": ["requirements.txt:flask", "pyproject.toml:flask"],
    "FastAPI": ["requirements.txt:fastapi", "pyproject.toml:fastapi"],
    "Spring Boot": ["pom.xml:spring-boot", "build.gradle:spring-boot"],
    "Ruby on Rails": ["Gemfile:rails"],
    "Laravel": ["composer.json:laravel/framework"],
    ".NET": [".csproj"],
    "TailwindCSS": ["package.json:tailwindcss"],
}


def _iter_files(root: str, max_files: int):
    count = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS and not d.startswith(".")]
        for fname in filenames:
            if count >= max_files:
                return
            yield os.path.join(dirpath, fname)
            count += 1


def detect_languages(root: str, max_files: int = 2000) -> dict:
    counts: dict[str, int] = {}
    for fpath in _iter_files(root, max_files):
        ext = os.path.splitext(fpath)[1].lower()
        lang = EXT_LANGUAGE_MAP.get(ext)
        if lang and lang not in ("Markdown", "JSON", "YAML"):
            counts[lang] = counts.get(lang, 0) + 1
    total = sum(counts.values()) or 1
    return {lang: round((n / total) * 100, 1) for lang, n in sorted(counts.items(), key=lambda x: -x[1])}


def _read_text(path: str, limit: int = 20000) -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read(limit)
    except (IOError, OSError):
        return ""


def detect_dependencies(root: str) -> dict:
    deps: dict[str, list] = {}

    pkg_json_path = os.path.join(root, "package.json")
    if os.path.exists(pkg_json_path):
        try:
            data = json.loads(_read_text(pkg_json_path))
            deps["npm"] = sorted(list(
                {**data.get("dependencies", {}), **data.get("devDependencies", {})}.keys()
            ))
        except json.JSONDecodeError:
            pass

    req_txt_path = os.path.join(root, "requirements.txt")
    if os.path.exists(req_txt_path):
        lines = _read_text(req_txt_path).splitlines()
        deps["pip"] = sorted({
            re.split(r"[=<>~! ]", line.strip())[0]
            for line in lines if line.strip() and not line.startswith("#")
        })

    pyproject_path = os.path.join(root, "pyproject.toml")
    if os.path.exists(pyproject_path):
        content = _read_text(pyproject_path)
        deps["pyproject_present"] = True if content else False

    gemfile_path = os.path.join(root, "Gemfile")
    if os.path.exists(gemfile_path):
        content = _read_text(gemfile_path)
        deps["gems"] = re.findall(r"gem ['\"]([\w-]+)['\"]", content)

    composer_path = os.path.join(root, "composer.json")
    if os.path.exists(composer_path):
        try:
            data = json.loads(_read_text(composer_path))
            deps["composer"] = sorted(list(data.get("require", {}).keys()))
        except json.JSONDecodeError:
            pass

    go_mod_path = os.path.join(root, "go.mod")
    if os.path.exists(go_mod_path):
        content = _read_text(go_mod_path)
        deps["go"] = re.findall(r"^\s*([\w./-]+)\s+v[\d.]+", content, re.MULTILINE)

    return deps


def detect_frameworks(root: str, dependencies: dict) -> list[str]:
    found = set()
    all_deps_flat = set()
    for group in dependencies.values():
        if isinstance(group, list):
            all_deps_flat.update(d.lower() for d in group)

    checks = {
        "React": "react", "Next.js": "next", "Vue": "vue", "Angular": "@angular/core",
        "Express": "express", "TailwindCSS": "tailwindcss", "Redux": "redux",
    }
    for name, key in checks.items():
        if key in all_deps_flat:
            found.add(name)

    pip_deps = {d.lower() for d in dependencies.get("pip", [])}
    for name, key in {"Django": "django", "Flask": "flask", "FastAPI": "fastapi",
                       "SQLAlchemy": "sqlalchemy", "Celery": "celery"}.items():
        if key in pip_deps:
            found.add(name)

    if os.path.exists(os.path.join(root, "pom.xml")) or os.path.exists(os.path.join(root, "build.gradle")):
        found.add("Java/Spring ecosystem")
    if any(f.endswith(".csproj") for f in os.listdir(root)) if os.path.isdir(root) else False:
        found.add(".NET")

    return sorted(found)


def build_folder_structure(root: str, max_depth: int = 3, max_entries: int = 300) -> dict:
    tree: dict = {"name": os.path.basename(root.rstrip("/")) or "root", "type": "dir", "children": []}
    entries_counted = 0

    def walk(path: str, node: dict, depth: int):
        nonlocal entries_counted
        if depth > max_depth or entries_counted > max_entries:
            return
        try:
            items = sorted(os.listdir(path))
        except (PermissionError, FileNotFoundError):
            return
        for item in items:
            if item in IGNORE_DIRS or item.startswith("."):
                continue
            if entries_counted > max_entries:
                break
            full = os.path.join(path, item)
            entries_counted += 1
            if os.path.isdir(full):
                child = {"name": item, "type": "dir", "children": []}
                node["children"].append(child)
                walk(full, child, depth + 1)
            else:
                node["children"].append({"name": item, "type": "file"})

    walk(root, tree, 0)
    return tree


def detect_flags(root: str) -> dict:
    has_docker = os.path.exists(os.path.join(root, "Dockerfile")) or os.path.exists(
        os.path.join(root, "docker-compose.yml"))
    has_ci = os.path.isdir(os.path.join(root, ".github", "workflows")) or os.path.exists(
        os.path.join(root, ".gitlab-ci.yml"))
    has_tests = any(
        name in ("tests", "test", "__tests__", "spec")
        for name in (os.listdir(root) if os.path.isdir(root) else [])
    )
    return {"has_docker": has_docker, "has_ci": has_ci, "has_tests": has_tests}


def extract_readme_excerpt(root: str, max_chars: int = 3000) -> str | None:
    for candidate in ("README.md", "Readme.md", "README.MD", "readme.md"):
        path = os.path.join(root, candidate)
        if os.path.exists(path):
            return _read_text(path, max_chars)
    return None


def compute_file_stats(root: str, max_files: int = 3000) -> dict:
    total_files = 0
    total_dirs = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS and not d.startswith(".")]
        total_dirs += len(dirnames)
        total_files += len(filenames)
        if total_files >= max_files:
            break
    return {"total_files": total_files, "total_dirs": total_dirs}


def analyze_repository(root: str) -> dict:
    """Full static analysis pipeline, returns a dict ready to persist on the Repository row."""
    languages = detect_languages(root)
    dependencies = detect_dependencies(root)
    frameworks = detect_frameworks(root, dependencies)
    folder_structure = build_folder_structure(root)
    flags = detect_flags(root)
    readme_excerpt = extract_readme_excerpt(root)
    file_stats = compute_file_stats(root)

    return {
        "languages": languages,
        "dependencies": dependencies,
        "frameworks": frameworks,
        "folder_structure": folder_structure,
        "readme_excerpt": readme_excerpt,
        "file_stats": file_stats,
        **flags,
    }
