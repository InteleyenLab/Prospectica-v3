"""Conector GitHub de solo lectura con escáner de secretos y cero retención para entrenamiento (V3 §15)."""

from __future__ import annotations

import base64
import json
import os
import re
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import httpx

SECRET_PATTERNS: List[tuple[str, re.Pattern[str]]] = [
    ("github_token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("generic_api_key", re.compile(r"(?i)(?:api_key|secret_key|password|token)\s*[:=]\s*['\"][A-Za-z0-9_\-]{12,}['\"]")),
    ("private_key_block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
]


class GitHubReadOnlyConnector:
    """Inspecciona metadatos y documentación de un repositorio en modo solo lectura."""

    @staticmethod
    def scan_secrets(text: str) -> List[Dict[str, str]]:
        hits: List[Dict[str, str]] = []
        for kind, pat in SECRET_PATTERNS:
            for _ in pat.finditer(text or ""):
                hits.append({"type": kind})
        return hits

    @classmethod
    def redact_secrets(cls, text: str) -> str:
        out = text or ""
        for kind, pat in SECRET_PATTERNS:
            out = pat.sub(f"[SECRETO_REDACTADO_{kind.upper()}]", out)
        return out

    @classmethod
    def analyze_repository_snapshot(
        cls,
        repo_url: str,
        readme_text: str = "",
        file_tree: Optional[List[str]] = None,
        package_files: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Extrae capacidades de producto sin almacenar código fuente completo ni entrenar modelos."""
        files = list(file_tree or [])
        combined = "\n".join([readme_text or ""] + list((package_files or {}).values()))
        secrets_found = cls.scan_secrets(combined)
        safe_readme = cls.redact_secrets(readme_text or "")

        stack: List[str] = []
        joined_files = " ".join(files).lower() + " " + safe_readme.lower()
        for tech in ("python", "flask", "fastapi", "vue", "react", "typescript", "postgres", "sqlite", "docker"):
            if tech in joined_files:
                stack.append(tech)

        return {
            "repo_url": repo_url,
            "mode": "read_only",
            "training_opt_out": True,
            "secrets_detected_count": len(secrets_found),
            "secrets_redacted": len(secrets_found) > 0,
            "detected_stack": stack,
            "files_count": len(files),
            "product_summary": safe_readme[:800],
        }

    @classmethod
    def fetch_and_analyze_repository(
        cls,
        repo_url: str,
        repo_consent_granted: bool = False,
        github_token: Optional[str] = None,
        http_fetcher: Optional[Callable[[str, Dict[str, str]], Dict[str, Any]]] = None,
        project_dir: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """Consulta la API de GitHub en modo solo lectura verificando consentimiento explícito y manejando 403."""
        if not repo_consent_granted:
            return {
                "status": "consent_required",
                "status_code": 403,
                "repo_url": repo_url,
                "mode": "read_only",
                "training_opt_out": True,
                "error": "Se requiere consentimiento explícito (repo_consent_granted=True) antes de consultar el repositorio.",
            }

        m = re.search(r"github\.com[:/]([^/]+)/([^/#?]+)", str(repo_url or "").strip())
        if not m:
            return {
                "status": "invalid_repo_url",
                "status_code": 400,
                "repo_url": repo_url,
                "error": "URL de repositorio GitHub inválida.",
            }
        owner = m.group(1)
        repo_name = re.sub(r"\.git$", "", m.group(2))
        base = f"https://api.github.com/repos/{owner}/{repo_name}"

        token = github_token or os.environ.get("GITHUB_TOKEN") or ""
        headers: Dict[str, str] = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "Prospectica-ReadOnly-Connector/3.0",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"

        def _default_fetcher(url: str, req_headers: Dict[str, str]) -> Dict[str, Any]:
            with httpx.Client(timeout=8.0, follow_redirects=True) as client:
                r = client.get(url, headers=req_headers)
                parsed_json: Any = {}
                try:
                    parsed_json = r.json()
                except Exception:
                    parsed_json = {}
                return {"status_code": r.status_code, "json": parsed_json, "text": r.text}

        fetcher = http_fetcher or _default_fetcher

        meta_resp = fetcher(base, headers)
        meta_code = int(meta_resp.get("status_code") or 500)
        if meta_code in (401, 403):
            return {
                "status": "access_denied_403",
                "status_code": 403,
                "repo_url": repo_url,
                "mode": "read_only",
                "training_opt_out": True,
                "error": "Acceso denegado (403) al repositorio privado o permisos insuficientes de GitHub App.",
            }
        if meta_code >= 400:
            return {
                "status": f"http_error_{meta_code}",
                "status_code": meta_code,
                "repo_url": repo_url,
                "error": f"Error HTTP {meta_code} consultando repositorio.",
            }

        meta_json = meta_resp.get("json") if isinstance(meta_resp.get("json"), dict) else {}

        readme_resp = fetcher(f"{base}/readme", headers)
        if int(readme_resp.get("status_code") or 200) in (401, 403):
            return {
                "status": "access_denied_403",
                "status_code": 403,
                "repo_url": repo_url,
                "error": "Acceso denegado (403) leyendo README del repositorio.",
            }
        readme_text = str(readme_resp.get("text") or "")
        readme_json = readme_resp.get("json") if isinstance(readme_resp.get("json"), dict) else {}
        if not readme_text and isinstance(readme_json.get("content"), str):
            try:
                readme_text = base64.b64decode(readme_json["content"]).decode("utf-8", errors="ignore")
            except Exception:
                readme_text = ""

        tree_resp = fetcher(f"{base}/git/trees/HEAD?recursive=1", headers)
        tree_json = tree_resp.get("json") if isinstance(tree_resp.get("json"), dict) else {}
        file_tree = [
            str(item.get("path"))
            for item in (tree_json.get("tree") or [])
            if isinstance(item, dict) and item.get("path")
        ]

        commits_resp = fetcher(f"{base}/commits?per_page=10", headers)
        commits_list = commits_resp.get("json") if isinstance(commits_resp.get("json"), list) else []

        issues_resp = fetcher(f"{base}/issues?state=open&per_page=10", headers)
        issues_list = issues_resp.get("json") if isinstance(issues_resp.get("json"), list) else []

        snapshot = cls.analyze_repository_snapshot(
            repo_url=repo_url,
            readme_text=readme_text,
            file_tree=file_tree,
            package_files={},
        )

        license_info = meta_json.get("license") if isinstance(meta_json.get("license"), dict) else {}
        license_id = str(license_info.get("spdx_id") or "NOASSERTION")
        desc = cls.redact_secrets(str(meta_json.get("description") or ""))

        technical_risks: List[str] = []
        if snapshot["secrets_redacted"]:
            technical_risks.append(f"Se detectaron y redactaron {snapshot['secrets_detected_count']} posibles credenciales en README/archivos.")
        if license_id in ("", "NOASSERTION", "NONE"):
            technical_risks.append("Repositorio sin licencia SPDX declarada; revisar propiedad intelectual antes de uso comercial.")
        if len(issues_list) > 0:
            technical_risks.append(f"{len(issues_list)} issues técnicos abiertos reportados en el repositorio (revisar estabilidad operativa).")
        if not file_tree:
            technical_risks.append("Árbol de archivos vacío o inaccesible; verificación de arquitectura pendiente.")

        result = {
            **snapshot,
            "status": "ok",
            "status_code": 200,
            "repo_full_name": str(meta_json.get("full_name") or f"{owner}/{repo_name}"),
            "private": bool(meta_json.get("private", False)),
            "description": desc,
            "study_context_signals": {
                "detected_stack": snapshot["detected_stack"],
                "license": license_id,
                "recent_commits_count": len(commits_list),
                "open_issues_count": len(issues_list),
                "has_package_manifest": any(f.endswith(("package.json", "pyproject.toml", "requirements.txt")) for f in file_tree),
            },
            "technical_risks": technical_risks,
        }

        if project_dir is not None:
            pdir = Path(project_dir)
            pdir.mkdir(parents=True, exist_ok=True)
            (pdir / "github_analysis.json").write_text(
                json.dumps(result, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        return result
