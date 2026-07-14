"""
Generates a professional README.md and a developer documentation page
by summarizing the repository's analyzed structure + a sample of embedded
context through the AI service.
"""
from app.db.models import Repository
from app.services.ai_service import generate_text
from app.services.embedding_service import query_repository


def _analysis_summary(repo: Repository) -> str:
    langs = ", ".join(f"{k} ({v}%)" for k, v in (repo.languages or {}).items()) or "Unknown"
    frameworks = ", ".join(repo.frameworks or []) or "None detected"
    deps = repo.dependencies or {}
    dep_lines = []
    for source, items in deps.items():
        if isinstance(items, list) and items:
            dep_lines.append(f"{source}: {', '.join(items[:15])}")
    dep_summary = "\n".join(dep_lines) or "No dependency manifests detected"

    return f"""
Repository: {repo.full_name}
Languages: {langs}
Frameworks/Libraries: {frameworks}
Dependencies:
{dep_summary}
Has Docker: {repo.has_docker}
Has CI: {repo.has_ci}
Has Tests: {repo.has_tests}
Existing README excerpt:
{(repo.readme_excerpt or "None found")[:1500]}
""".strip()


async def generate_readme(repo: Repository) -> str:
    context_chunks = query_repository(repo.id, "project purpose overview main entry point", top_k=5)
    sample_context = "\n\n".join(f"[{c['file_path']}]\n{c['content'][:500]}" for c in context_chunks)

    prompt = f"""Generate a complete, professional README.md for this repository in proper Markdown.

{_analysis_summary(repo)}

Sample source context:
{sample_context}

The README must include these sections: Project Title & Tagline, Overview, Features, \
Tech Stack, Architecture (brief), Installation, Usage, Screenshots (placeholder section), \
License, Contributors (placeholder section). Write it as final Markdown only — no preamble, \
no commentary, no code fences wrapping the whole thing."""

    return await generate_text(prompt)


async def generate_documentation(repo: Repository) -> str:
    context_chunks = query_repository(repo.id, "architecture folder structure key modules setup", top_k=8)
    sample_context = "\n\n".join(f"[{c['file_path']}]\n{c['content'][:500]}" for c in context_chunks)

    prompt = f"""Generate complete developer documentation in Markdown for this repository, \
intended to help a new engineer ramp up quickly.

{_analysis_summary(repo)}

Sample source context:
{sample_context}

Include: Architecture Overview, Folder-by-Folder Explanation, Key Modules & Responsibilities, \
Setup & Local Development, Environment Variables (list what you can infer), Data Flow, \
Suggested Reading Order for a newcomer. Output final Markdown only."""

    return await generate_text(prompt)
