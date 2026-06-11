from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from app.core.paths import bundled_path, user_data_root


DEFAULT_TEMPLATE_KEY = "default"

DEFAULT_METADATA_FIELDS: list[dict[str, Any]] = [
    {"key": "title", "label": "Titulo do relatorio", "type": "text", "column": 0},
    {"key": "product", "label": "Produto testado", "type": "text", "column": 0},
    {"key": "request_id", "label": "Solicitacao / ticket", "type": "text", "column": 1},
    {"key": "environment", "label": "Ambiente", "type": "text", "column": 0},
    {"key": "operation", "label": "Operacao", "type": "text", "column": 1},
    {"key": "responsible", "label": "Responsavel", "type": "text", "column": 0},
    {"key": "initial_notes", "label": "Observacoes iniciais", "type": "textarea", "full_width": True},
]


DEFAULT_TEMPLATES: dict[str, dict[str, Any]] = {
    "default": {
        "key": "default",
        "label": "Padrao executivo",
        "description": "Modelo equilibrado para uso geral.",
        "sort_order": 10,
        "page_title": "Relatorio de Execucao de Testes",
        "hero_title": "Relatorio de Execucao de Testes",
        "hero_subtitle": "Evidencias, rastreabilidade tecnica e visao executiva da execucao capturada.",
        "summary_title": "Resumo da Execucao",
        "summary_copy": "Consolidacao dos principais indicadores e da configuracao usada na captura.",
        "timeline_title": "Linha do Tempo de Passos",
        "timeline_copy": "Visao rapida dos passos, sinais tecnicos e classificacao de status.",
        "details_title": "Detalhamento dos Passos",
        "details_copy": "Cada passo foi reorganizado em blocos de leitura rapida, mantendo os artefatos tecnicos completos.",
        "html_file": "default.html",
        "metadata_fields": DEFAULT_METADATA_FIELDS,
        "css_vars": {
            "bg": "#edf3fb",
            "panel": "#ffffff",
            "panel-soft": "#f7faff",
            "panel-strong": "#eef4ff",
            "line": "#d8e2f0",
            "line-strong": "#c6d5eb",
            "text": "#162132",
            "muted": "#5f6f86",
            "primary": "#1f5fbf",
            "primary-soft": "#e9f1ff",
            "success": "#177a4d",
            "success-soft": "#e8f7ef",
            "warning": "#9a6700",
            "warning-soft": "#fff4dd",
            "danger": "#bf2f45",
            "danger-soft": "#ffe9ec",
            "manual": "#5b52cc",
            "manual-soft": "#efecff",
            "shadow": "0 8px 28px rgba(20, 42, 74, 0.08)",
            "radius": "18px",
            "body-gradient": "radial-gradient(circle at top right, rgba(31,95,191,0.10), transparent 24%), linear-gradient(180deg, #f8fbff 0%, var(--bg) 100%)",
            "hero-gradient": "linear-gradient(135deg, rgba(31,95,191,0.10), rgba(31,95,191,0.00) 36%), var(--panel)",
            "hero-orb": "radial-gradient(circle, rgba(31,95,191,0.18), rgba(31,95,191,0))",
            "image-gradient": "linear-gradient(180deg, #fcfdff 0%, #f5f9ff 100%)",
            "card-gradient": "linear-gradient(180deg, #ffffff 0%, #fbfdff 100%)",
        },
    },
    "simple_visual": {
        "key": "simple_visual",
        "label": "Simples visual",
        "description": "Foco em leitura humana e comprovacao visual.",
        "sort_order": 20,
        "extends": "default",
        "page_title": "Relatorio Simples",
        "hero_title": "Relatorio Simples de Passos",
        "hero_subtitle": "Modelo enxuto para sessoes sem dependencia de navegacao tecnica.",
        "html_file": "simple_visual.html",
        "metadata_fields": [
            {"key": "title", "label": "Titulo do relatorio", "type": "text", "column": 0},
            {"key": "product", "label": "Sistema / Produto", "type": "text", "column": 0},
            {"key": "environment", "label": "Ambiente", "type": "text", "column": 1},
            {"key": "responsible", "label": "Responsavel", "type": "text", "column": 0},
            {"key": "objective", "label": "Objetivo", "type": "text", "column": 1},
            {"key": "initial_notes", "label": "Observacoes iniciais", "type": "textarea", "full_width": True},
        ],
    },
    "browser_technical": {
        "key": "browser_technical",
        "label": "Navegador tecnico",
        "description": "Prioriza console, rede e artefatos tecnicos.",
        "sort_order": 30,
        "extends": "default",
        "page_title": "Relatorio Tecnico de Navegacao",
        "hero_title": "Relatorio Tecnico de Navegacao",
        "hero_subtitle": "Modelo voltado para CDP, requests, console e detalhes de browser.",
        "html_file": "browser_technical.html",
        "metadata_fields": [
            {"key": "title", "label": "Titulo do relatorio", "type": "text", "column": 0},
            {"key": "product", "label": "Produto testado", "type": "text", "column": 0},
            {"key": "request_id", "label": "Solicitacao / ticket", "type": "text", "column": 1},
            {"key": "environment", "label": "Ambiente", "type": "text", "column": 0},
            {"key": "operation", "label": "Fluxo / Operacao", "type": "text", "column": 1},
            {"key": "responsible", "label": "Responsavel", "type": "text", "column": 0},
            {"key": "browser_name", "label": "Navegador", "type": "text", "column": 1},
            {"key": "test_data", "label": "Massa de teste", "type": "text", "column": 0},
            {"key": "initial_notes", "label": "Observacoes iniciais", "type": "textarea", "full_width": True},
        ],
    },
    "validation": {
        "key": "validation",
        "label": "Validacao formal",
        "description": "Leitura mais documental para validacao.",
        "sort_order": 40,
        "extends": "default",
        "page_title": "Roteiro de Validacao",
        "hero_title": "Roteiro de Validacao",
        "hero_subtitle": "Modelo com enfase em conformidade, ambiente e rastreabilidade da execucao.",
        "summary_title": "Resumo de Validacao",
        "summary_copy": "Panorama da execucao para revisao funcional e documental.",
        "timeline_title": "Sequencia Validada",
        "timeline_copy": "Tabela resumida com o encadeamento dos passos e seus sinais tecnicos.",
        "details_title": "Evidencias por Passo",
        "details_copy": "Detalhamento organizado para homologacao, revisao e anexo documental.",
        "html_file": "validation.html",
        "metadata_fields": [
            {"key": "title", "label": "Titulo do relatorio", "type": "text", "column": 0},
            {"key": "product", "label": "Sistema / Produto", "type": "text", "column": 0},
            {"key": "request_id", "label": "SCAT / Ticket", "type": "text", "column": 1},
            {"key": "environment", "label": "Ambiente", "type": "text", "column": 0},
            {"key": "operation", "label": "Cenario validado", "type": "text", "column": 1},
            {"key": "responsible", "label": "Analista responsavel", "type": "text", "column": 0},
            {"key": "expected_result", "label": "Resultado esperado", "type": "textarea", "full_width": True},
            {"key": "initial_notes", "label": "Observacoes iniciais", "type": "textarea", "full_width": True},
        ],
        "css_vars": {
            "bg": "#f4f1ea",
            "panel": "#fffdf8",
            "panel-soft": "#f7f2e8",
            "panel-strong": "#efe5d5",
            "line": "#d9ccb9",
            "line-strong": "#cab79d",
            "text": "#34291d",
            "muted": "#72614d",
            "primary": "#7a4b22",
            "primary-soft": "#f1e2cf",
            "success": "#2f6b3b",
            "success-soft": "#e5f2e7",
            "warning": "#9a6a14",
            "warning-soft": "#fff1d5",
            "danger": "#9b3d34",
            "danger-soft": "#fde8e4",
            "manual": "#715c2a",
            "manual-soft": "#f3ecd3",
            "shadow": "0 10px 24px rgba(66, 46, 24, 0.10)",
            "radius": "14px",
            "body-gradient": "linear-gradient(180deg, #fbf8f2 0%, var(--bg) 100%)",
            "hero-gradient": "linear-gradient(135deg, rgba(122,75,34,0.14), rgba(122,75,34,0.00) 40%), var(--panel)",
            "hero-orb": "radial-gradient(circle, rgba(122,75,34,0.12), rgba(122,75,34,0))",
            "image-gradient": "linear-gradient(180deg, #fffdf9 0%, #f8f1e6 100%)",
            "card-gradient": "linear-gradient(180deg, #fffdf9 0%, #fbf6ee 100%)",
        },
    },
    "homologation": {
        "key": "homologation",
        "label": "Homologacao objetiva",
        "description": "Modelo direto para aprovacao funcional.",
        "sort_order": 50,
        "extends": "default",
        "page_title": "Roteiro de Homologacao",
        "hero_title": "Roteiro de Homologacao",
        "hero_subtitle": "Leitura mais direta para evidenciar o resultado da execucao e a aprovacao funcional.",
        "summary_title": "Resumo de Homologacao",
        "summary_copy": "Indicadores principais para decisao rapida sobre aprovacao ou ajuste.",
        "timeline_title": "Passos de Homologacao",
        "timeline_copy": "Lista enxuta dos passos executados com seus principais alertas.",
        "details_title": "Comprovacoes",
        "details_copy": "Blocos organizados para revisar rapidamente cada evidencia gerada.",
        "html_file": "homologation.html",
        "metadata_fields": [
            {"key": "title", "label": "Titulo do relatorio", "type": "text", "column": 0},
            {"key": "product", "label": "Sistema / Produto", "type": "text", "column": 0},
            {"key": "request_id", "label": "SCAT / Ticket", "type": "text", "column": 1},
            {"key": "environment", "label": "Ambiente", "type": "text", "column": 0},
            {"key": "responsible", "label": "Homologador", "type": "text", "column": 1},
            {"key": "approval_status", "label": "Status de aprovacao", "type": "text", "column": 0},
            {"key": "business_area", "label": "Area solicitante", "type": "text", "column": 1},
            {"key": "initial_notes", "label": "Observacoes iniciais", "type": "textarea", "full_width": True},
        ],
        "css_vars": {
            "bg": "#eef6f1",
            "panel": "#ffffff",
            "panel-soft": "#f4faf6",
            "panel-strong": "#e0efe6",
            "line": "#cadfd1",
            "line-strong": "#b2d0bb",
            "text": "#163126",
            "muted": "#577365",
            "primary": "#176a4a",
            "primary-soft": "#dff4e9",
            "success": "#176a4a",
            "success-soft": "#dff4e9",
            "warning": "#9b6a11",
            "warning-soft": "#fff0d3",
            "danger": "#ad3d42",
            "danger-soft": "#fde8ea",
            "manual": "#4f6b91",
            "manual-soft": "#e8f0fb",
            "shadow": "0 10px 26px rgba(20, 59, 41, 0.08)",
            "radius": "20px",
            "body-gradient": "radial-gradient(circle at top left, rgba(23,106,74,0.08), transparent 22%), linear-gradient(180deg, #f9fdfa 0%, var(--bg) 100%)",
            "hero-gradient": "linear-gradient(135deg, rgba(23,106,74,0.12), rgba(23,106,74,0.00) 38%), var(--panel)",
            "hero-orb": "radial-gradient(circle, rgba(23,106,74,0.16), rgba(23,106,74,0))",
            "image-gradient": "linear-gradient(180deg, #fcfffd 0%, #eff8f2 100%)",
            "card-gradient": "linear-gradient(180deg, #ffffff 0%, #f8fcf9 100%)",
        },
    },
}


class ReportTemplateCatalog:
    def __init__(self) -> None:
        self._bundled_dir = bundled_path("config", "report_templates")
        self._user_dir = user_data_root() / "report_templates"

    def list_templates(self) -> list[tuple[str, str]]:
        items = sorted(
            self._load_templates().items(),
            key=lambda item: (int(item[1].get("sort_order", 9999)), str(item[1].get("label") or item[0]).lower()),
        )
        return [(key, str(template.get("label") or key)) for key, template in items]

    def get_template(self, key: str | None) -> dict[str, Any]:
        templates = self._load_templates()
        selected_key = key or DEFAULT_TEMPLATE_KEY
        resolved_key = selected_key if selected_key in templates else DEFAULT_TEMPLATE_KEY
        template = deepcopy(templates[resolved_key])
        template["key"] = resolved_key
        template["html"] = self._load_template_html(template)
        template["metadata_fields"] = self._normalize_metadata_fields(template.get("metadata_fields"))
        return template

    def get_metadata_fields(self, key: str | None) -> list[dict[str, Any]]:
        return deepcopy(self.get_template(key).get("metadata_fields") or DEFAULT_METADATA_FIELDS)

    def ensure_example_template(self) -> Path:
        self._user_dir.mkdir(parents=True, exist_ok=True)

        html_path = self._user_dir / "meu_template.html"
        if not html_path.exists():
            html_path.write_text(
                self._example_html(),
                encoding="utf-8",
            )

        json_path = self._user_dir / "meu_template.json"
        if not json_path.exists():
            example = {
                "key": "meu-template",
                "label": "Meu template",
                "extends": "browser_technical",
                "html_file": "meu_template.html",
                "sort_order": 900,
                "hero_title": "Meu relatorio personalizado",
                "hero_subtitle": "Edite o HTML e o JSON desta pasta para controlar estrutura, textos e cores.",
                "placeholders": {
                    "custom_note": "Este bloco veio de um placeholder customizado do JSON.",
                },
                "css_vars": {
                    "primary": "#8a2d3b",
                    "primary-soft": "#f7dfe3",
                    "bg": "#f8f1f2",
                },
            }
            json_path.write_text(json.dumps(example, ensure_ascii=False, indent=2), encoding="utf-8")

        return self._user_dir

    def _load_templates(self) -> dict[str, dict[str, Any]]:
        templates = {}
        for key, value in DEFAULT_TEMPLATES.items():
            item = deepcopy(value)
            item["__template_dir__"] = self._bundled_dir
            templates[key] = item
        for directory in (self._bundled_dir, self._user_dir):
            self._merge_directory(templates, directory)
        if DEFAULT_TEMPLATE_KEY not in templates:
            templates[DEFAULT_TEMPLATE_KEY] = deepcopy(DEFAULT_TEMPLATES[DEFAULT_TEMPLATE_KEY])
            templates[DEFAULT_TEMPLATE_KEY]["__template_dir__"] = self._bundled_dir
        return templates

    def _merge_directory(self, templates: dict[str, dict[str, Any]], directory: Path) -> None:
        if not directory.exists():
            return

        for path in sorted(directory.glob("*.json")):
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not isinstance(payload, dict):
                continue

            key = str(payload.get("key") or path.stem).strip()
            if not key:
                continue

            extends_key = str(payload.get("extends") or DEFAULT_TEMPLATE_KEY).strip() or DEFAULT_TEMPLATE_KEY
            base = deepcopy(templates.get(extends_key, templates[DEFAULT_TEMPLATE_KEY]))
            base["__template_dir__"] = directory
            base["key"] = key

            html_file = payload.get("html_file")
            sibling_html = directory / f"{path.stem}.html"
            if not html_file and sibling_html.exists():
                payload = dict(payload)
                payload["html_file"] = sibling_html.name

            css_vars = payload.get("css_vars")
            if isinstance(css_vars, dict):
                merged_css = dict(base.get("css_vars") or {})
                merged_css.update({str(name): str(value) for name, value in css_vars.items()})
                payload = dict(payload)
                payload["css_vars"] = merged_css

            placeholders = payload.get("placeholders")
            if isinstance(placeholders, dict):
                merged_placeholders = dict(base.get("placeholders") or {})
                merged_placeholders.update({str(name): str(value) for name, value in placeholders.items()})
                payload = dict(payload)
                payload["placeholders"] = merged_placeholders

            if isinstance(payload.get("metadata_fields"), list):
                payload = dict(payload)
                payload["metadata_fields"] = self._normalize_metadata_fields(payload.get("metadata_fields"))

            base.update(payload)
            templates[key] = base

        for path in sorted(directory.glob("*.html")):
            key = path.stem.strip()
            if not key:
                continue
            if key in templates and templates[key].get("html_file"):
                continue
            if key in DEFAULT_TEMPLATES:
                continue
            base = deepcopy(templates.get(DEFAULT_TEMPLATE_KEY, DEFAULT_TEMPLATES[DEFAULT_TEMPLATE_KEY]))
            base.update(
                {
                    "key": key,
                    "label": key.replace("_", " ").replace("-", " ").title(),
                    "html_file": path.name,
                    "sort_order": 950,
                    "__template_dir__": directory,
                }
            )
            templates[key] = base

    def _load_template_html(self, template: dict[str, Any]) -> str:
        html_file = str(template.get("html_file") or "").strip()
        template_dir = template.get("__template_dir__")
        if html_file and isinstance(template_dir, Path):
            target = (template_dir / html_file).resolve()
            if target.exists():
                return target.read_text(encoding="utf-8")
        return self._default_html()

    def _default_html(self) -> str:
        return """<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{{page_title}}</title>
  <style>
{{base_css}}
  </style>
</head>
<body>
  {{hero_section_html}}
  {{summary_section_html}}
  {{timeline_section_html}}
  {{details_section_html}}
</body>
</html>
"""

    def _normalize_metadata_fields(self, fields: Any) -> list[dict[str, Any]]:
        if not isinstance(fields, list) or not fields:
            fields = DEFAULT_METADATA_FIELDS
        normalized: list[dict[str, Any]] = []
        for index, item in enumerate(fields):
            if not isinstance(item, dict):
                continue
            key = str(item.get("key") or "").strip()
            if not key:
                continue
            normalized.append(
                {
                    "key": key,
                    "label": str(item.get("label") or key),
                    "type": str(item.get("type") or "text"),
                    "column": int(item.get("column", index % 2)),
                    "full_width": bool(item.get("full_width", False)),
                }
            )
        return normalized or deepcopy(DEFAULT_METADATA_FIELDS)

    def _example_html(self) -> str:
        return """<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{{page_title}}</title>
  <style>
{{base_css}}
  </style>
</head>
<body>
  {{hero_section_html}}

  <main class="report">
    <section class="panel section">
      <div class="section-head">
        <div>
          <h2>Quadro executivo</h2>
          <p class="section-copy">{{template_summary_copy}}</p>
        </div>
        <span class="badge {{result_badge_class}}">{{result_label}}</span>
      </div>
      <div class="summary-grid">
        {{summary_cards_html}}
      </div>
    </section>

    <section class="panel section">
      <div class="section-head">
        <div>
          <h2>Recado do template</h2>
          <p class="section-copy">{{custom_note}}</p>
        </div>
      </div>
      <div class="detail-block">
        <dl class="kv-list">
          <div class="kv-row"><dt>Perfil</dt><dd>{{capture_profile_label}}</dd></div>
          <div class="kv-row"><dt>Flags</dt><dd>{{profile_enabled}}</dd></div>
          <div class="kv-row"><dt>Template</dt><dd>{{template_label}}</dd></div>
        </dl>
      </div>
    </section>

    {{timeline_section_html}}
    {{details_section_html}}
  </main>
</body>
</html>
"""
