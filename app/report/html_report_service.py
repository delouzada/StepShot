from __future__ import annotations

import html
import json
import re
from datetime import datetime
from pathlib import Path

from app.core.models import RecordingSession, Step
from app.report.report_template_catalog import ReportTemplateCatalog
from app.storage.evidence_storage import EvidenceStorage


PLACEHOLDER_PATTERN = re.compile(r"{{\s*([a-zA-Z0-9_]+)\s*}}")


class HtmlReportService:
    def __init__(self, template_catalog: ReportTemplateCatalog | None = None) -> None:
        self.template_catalog = template_catalog or ReportTemplateCatalog()

    def generate(self, session: RecordingSession, profile: dict, storage: EvidenceStorage) -> str:
        self._session_output_dir = Path(session.output_dir)
        self._network_cache: dict[str, list[dict]] = {}
        self._console_cache: dict[str, list[dict]] = {}
        self._step_analysis_cache: dict[int, dict[str, object]] = {}

        summary = self._build_summary(session, profile)
        template = self.template_catalog.get_template(session.metadata.template_key)
        context = self._build_template_context(session, profile, template, summary)
        document = self._render_template(str(template.get("html") or ""), context)

        path = self._session_output_dir / "relatorio_passos.html"
        path.write_text(document, encoding="utf-8")
        return str(path)

    def _build_template_context(
        self,
        session: RecordingSession,
        profile: dict,
        template: dict,
        summary: dict[str, object],
    ) -> dict[str, str]:
        metadata = session.metadata
        timeline_rows = "\n".join(self._render_timeline_row(step) for step in session.steps)
        steps_html = "\n".join(self._render_step(step) for step in session.steps)
        template_summary_copy = str(template.get("summary_copy") or "")
        template_timeline_copy = str(template.get("timeline_copy") or "")
        template_details_copy = str(template.get("details_copy") or "")

        context: dict[str, str] = {
            "base_css": self._base_css(self._render_css_vars(template.get("css_vars") or {})),
            "page_title": self._escape(metadata.title or str(template.get("page_title") or "Relatorio de Execucao de Testes")),
            "report_title": self._escape(metadata.title or str(template.get("page_title") or "Relatorio de Execucao de Testes")),
            "hero_title": self._escape(str(template.get("hero_title") or "Relatorio de Execucao de Testes")),
            "hero_subtitle": self._escape(str(template.get("hero_subtitle") or "")),
            "template_label": self._escape(str(template.get("label") or template.get("key") or "")),
            "template_key": self._escape(str(template.get("key") or "")),
            "template_summary_title": self._escape(str(template.get("summary_title") or "Resumo da Execucao")),
            "template_summary_copy": self._escape(template_summary_copy),
            "template_timeline_title": self._escape(str(template.get("timeline_title") or "Linha do Tempo de Passos")),
            "template_timeline_copy": self._escape(template_timeline_copy),
            "template_details_title": self._escape(str(template.get("details_title") or "Detalhamento dos Passos")),
            "template_details_copy": self._escape(template_details_copy),
            "capture_profile_label": self._escape(session.capture_profile_label),
            "capture_profile_key": self._escape(session.capture_profile_key),
            "profile_enabled": self._escape(str(summary["profile_enabled"])),
            "result_label": self._escape(str(summary["result_label"])),
            "result_badge_class": self._escape(str(summary["result_badge"])),
            "steps_count": self._escape(str(len(session.steps))),
            "click_count": self._escape(str(summary["click_count"])),
            "typed_count": self._escape(str(summary["typed_count"])),
            "network_count": self._escape(str(summary["network_count"])),
            "console_totals": self._escape(str(summary["console_totals"])),
            "timestamp_label": self._escape(str(summary["timestamp_label"])),
            "started_label": self._escape(str(summary["started_label"])),
            "finished_label": self._escape(str(summary["finished_label"])),
            "duration_label": self._escape(session.total_elapsed_without_pauses or "-"),
            "product": self._escape(metadata.product or "-"),
            "request_id": self._escape(metadata.request_id or "-"),
            "environment": self._escape(metadata.environment or "-"),
            "operation": self._escape(metadata.operation or "-"),
            "responsible": self._escape(metadata.responsible or "-"),
            "initial_notes": self._escape(metadata.initial_notes or "-"),
            "meta_metrics_html": self._meta_metrics_html(session, metadata, summary),
            "summary_cards_html": self._summary_cards_html(session, profile, metadata, summary),
            "timeline_rows_html": timeline_rows,
            "timeline_empty_html": '<tr><td colspan="8" class="empty-state">Nenhum passo capturado.</td></tr>',
            "steps_html": steps_html,
            "steps_empty_html": '<p class="empty-state">Nenhum passo disponivel para detalhamento.</p>',
        }

        context["hero_section_html"] = self._hero_section_html(session, metadata, template, summary)
        context["summary_section_html"] = self._summary_section_html(template, context["summary_cards_html"])
        context["timeline_section_html"] = self._timeline_section_html(template, timeline_rows, len(session.steps))
        context["details_section_html"] = self._details_section_html(template, steps_html)

        for key, value in metadata.extra_fields.items():
            context[str(key)] = self._escape(str(value))

        placeholders = template.get("placeholders")
        if isinstance(placeholders, dict):
            for key, value in placeholders.items():
                context[str(key)] = self._escape(str(value))

        return context

    def _render_template(self, template_html: str, context: dict[str, str]) -> str:
        def replace(match: re.Match[str]) -> str:
            key = match.group(1)
            return context.get(key, "")

        return PLACEHOLDER_PATTERN.sub(replace, template_html)

    def _hero_section_html(
        self,
        session: RecordingSession,
        metadata,
        template: dict,
        summary: dict[str, object],
    ) -> str:
        return f"""
  <main class="report">
    <section class="panel hero">
      <span class="badge {self._escape(str(summary["result_badge"]))}">{self._escape(str(summary["result_label"]))}</span>
      <h1>{self._escape(str(template.get("hero_title") or "Relatorio de Execucao de Testes"))}</h1>
      <p>{self._escape(str(template.get("hero_subtitle") or ""))}</p>
      <div class="meta-grid">
        {self._render_metric("Produto", metadata.product)}
        {self._render_metric("Solicitacao", metadata.request_id)}
        {self._render_metric("Ambiente", metadata.environment)}
        {self._render_metric("Operacao", metadata.operation)}
        {self._render_metric("Responsavel", metadata.responsible)}
        {self._render_metric("Perfil", session.capture_profile_label)}
        {self._render_metric("Data/Hora", str(summary["timestamp_label"]))}
        {self._render_metric("Inicio", str(summary["started_label"]))}
        {self._render_metric("Fim", str(summary["finished_label"]))}
        {self._render_metric("Duracao", session.total_elapsed_without_pauses)}
        {self._render_metric("Total de passos", str(len(session.steps)))}
        {self._render_metric("Resultado da execucao", str(summary["result_label"]))}
      </div>
    </section>
"""

    def _summary_section_html(self, template: dict, summary_cards_html: str) -> str:
        return f"""
    <section class="panel section">
      <div class="section-head">
        <div>
          <h2>{self._escape(str(template.get("summary_title") or "Resumo da Execucao"))}</h2>
          <p class="section-copy">{self._escape(str(template.get("summary_copy") or ""))}</p>
        </div>
      </div>
      <div class="summary-grid">
        {summary_cards_html}
      </div>
    </section>
"""

    def _timeline_section_html(self, template: dict, timeline_rows: str, step_count: int) -> str:
        return f"""
    <section class="panel section">
      <div class="section-head">
        <div>
          <h2>{self._escape(str(template.get("timeline_title") or "Linha do Tempo de Passos"))}</h2>
          <p class="section-copy">{self._escape(str(template.get("timeline_copy") or ""))}</p>
        </div>
        <span class="badge ok">{step_count} passos</span>
      </div>
      <div class="table-wrap">
        <table class="timeline-table">
          <thead>
            <tr>
              <th>Passo</th>
              <th>Horario</th>
              <th>Acao</th>
              <th>Descricao</th>
              <th>Janela / Processo</th>
              <th>Console</th>
              <th>Network</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {timeline_rows or '<tr><td colspan="8" class="empty-state">Nenhum passo capturado.</td></tr>'}
          </tbody>
        </table>
      </div>
    </section>
"""

    def _details_section_html(self, template: dict, steps_html: str) -> str:
        return f"""
    <section class="panel section">
      <div class="section-head">
        <div>
          <h2>{self._escape(str(template.get("details_title") or "Detalhamento dos Passos"))}</h2>
          <p class="section-copy">{self._escape(str(template.get("details_copy") or ""))}</p>
        </div>
      </div>
      {steps_html or '<p class="empty-state">Nenhum passo disponivel para detalhamento.</p>'}
    </section>
  </main>
"""

    def _meta_metrics_html(self, session: RecordingSession, metadata, summary: dict[str, object]) -> str:
        return "\n".join(
            [
                self._render_metric("Produto", metadata.product),
                self._render_metric("Solicitacao", metadata.request_id),
                self._render_metric("Ambiente", metadata.environment),
                self._render_metric("Operacao", metadata.operation),
                self._render_metric("Responsavel", metadata.responsible),
                self._render_metric("Perfil", session.capture_profile_label),
                self._render_metric("Data/Hora", str(summary["timestamp_label"])),
                self._render_metric("Inicio", str(summary["started_label"])),
                self._render_metric("Fim", str(summary["finished_label"])),
                self._render_metric("Duracao", session.total_elapsed_without_pauses),
                self._render_metric("Total de passos", str(len(session.steps))),
                self._render_metric("Resultado da execucao", str(summary["result_label"])),
            ]
        )

    def _summary_cards_html(
        self,
        session: RecordingSession,
        profile: dict,
        metadata,
        summary: dict[str, object],
    ) -> str:
        return "\n".join(
            [
                self._render_summary_card("Total de passos capturados", str(len(session.steps))),
                self._render_summary_card("Total de cliques", str(summary["click_count"])),
                self._render_summary_card("Total de textos digitados", str(summary["typed_count"])),
                self._render_summary_card("Total de requisicoes de rede", str(summary["network_count"])),
                self._render_summary_card("Logs / warnings / errors", str(summary["console_totals"])),
                self._render_summary_card("Observacoes iniciais", metadata.initial_notes, small=True),
                self._render_summary_card("Configuracao aplicada", self._profile_summary(profile), small=True),
            ]
        )

    def _build_summary(self, session: RecordingSession, profile: dict) -> dict[str, object]:
        click_count = sum(1 for step in session.steps if step.click_x is not None and step.click_y is not None)
        typed_count = sum(1 for step in session.steps if self._has_value(step.typed_text))
        network_count = 0
        console_logs = 0
        console_warnings = 0
        console_errors = 0
        statuses = []
        for step in session.steps:
            analysis = self._analyze_step(step)
            network_count += int(analysis["network_count"])
            console_logs += int(analysis["console_logs"])
            console_warnings += int(analysis["console_warnings"])
            console_errors += int(analysis["console_errors"])
            statuses.append(str(analysis["status"]["key"]))
        result_key = self._overall_status(statuses)
        return {
            "click_count": click_count,
            "typed_count": typed_count,
            "network_count": network_count,
            "console_totals": f"{console_logs} logs, {console_warnings} warnings, {console_errors} errors",
            "timestamp_label": self._format_iso(session.started_at, "%d/%m/%Y %H:%M:%S"),
            "started_label": self._format_iso(session.started_at, "%d/%m/%Y %H:%M:%S"),
            "finished_label": self._format_iso(session.finished_at, "%d/%m/%Y %H:%M:%S"),
            "result_label": self._status_palette(result_key)["label"],
            "result_badge": self._status_palette(result_key)["badge"],
            "profile_enabled": ", ".join(self._enabled_profile_flags(profile)),
        }

    def _render_timeline_row(self, step: Step) -> str:
        analysis = self._analyze_step(step)
        status = analysis["status"]
        console_text = str(analysis["console_text"])
        failed_requests = int(analysis["failed_requests"])
        network_text = f"{analysis['network_count']} req"
        if failed_requests:
            network_text += f" / {failed_requests} falha(s)"
        process = " / ".join(filter(None, [step.active_window_title, step.active_process_name])) or "-"
        return f"""
            <tr>
              <td><a href="#passo-{step.number:03d}">{step.number:03d}</a></td>
              <td>{self._escape(step.clock_time)}</td>
              <td>{self._escape(step.action)}</td>
              <td>{self._escape(step.description)}</td>
              <td>{self._escape(process)}</td>
              <td>{self._escape(console_text)}</td>
              <td>{self._escape(network_text)}</td>
              <td><span class="badge {status["badge"]}">{self._escape(status["label"])}</span></td>
            </tr>
"""

    def _render_step(self, step: Step) -> str:
        status = self._analyze_step(step)["status"]
        summary_block = self._render_kv_block(
            "Resumo da acao",
            [
                ("Acao realizada", step.action),
                ("Descricao do passo", step.description),
                ("Texto inserido", step.typed_text),
                ("Teclas especiais", ", ".join(step.special_keys) if step.special_keys else None),
                ("Observacao manual", step.notes),
            ],
        )
        technical_block = self._render_kv_block(
            "Dados tecnicos",
            [
                ("Elemento alvo", step.clicked_element_name),
                ("URL", step.page_url),
                ("Titulo da pagina", step.page_title),
                ("Janela ativa", step.active_window_title),
                ("Processo", step.active_process_name),
                ("Coordenada do clique", self._format_click(step)),
                ("Tempo decorrido", step.elapsed_time),
                ("Data / horario", f"{step.date} {step.clock_time}".strip()),
            ],
        )
        console_block = self._render_kv_block(
            "Console / Rede",
            [
                ("Logs", str(step.console_log_count) if step.console_log_count else None),
                ("Warnings", str(step.console_warning_count) if step.console_warning_count else None),
                ("Errors", str(step.console_error_count) if step.console_error_count else None),
                ("Requests", str(step.network_count) if step.network_count else None),
                ("Resumo network", self._network_summary_text(step)),
            ],
        )
        artifacts_block = self._render_artifacts(step)
        image = self._render_image(step)
        requests_table = self._render_requests_table(step)
        return f"""
      <article id="passo-{step.number:03d}" class="panel step-card">
        <header class="step-header">
          <div>
            <h3>Passo {step.number:03d}</h3>
            <div class="step-meta">{self._escape(step.action)} | {self._escape(step.date)} {self._escape(step.clock_time)}</div>
          </div>
          <span class="badge {status["badge"]}">{self._escape(status["label"])}</span>
        </header>
        {image}
        <div class="detail-grid">
          {summary_block}
          {technical_block}
          {console_block}
        </div>
        {artifacts_block}
        {requests_table}
      </article>
"""

    def _render_image(self, step: Step) -> str:
        if not step.screenshot_path:
            return ""
        marker_note = ""
        if step.click_x is not None and step.click_y is not None:
            marker_note = f" Ponto de clique registrado em ({step.click_x}, {step.click_y})."
        return f"""
        <figure class="image-frame">
          <img src="{self._href(step.screenshot_path)}" alt="Evidencia visual do passo {step.number:03d}">
          <figcaption class="caption">Captura do passo {step.number:03d} as {self._escape(step.clock_time)}.{self._escape(marker_note)}</figcaption>
        </figure>
"""

    def _render_artifacts(self, step: Step) -> str:
        groups = []
        source_links = [
            ("HTML da pagina", step.page_html_path),
            ("Console", step.console_summary_path),
            ("Resumo network", step.network_summary_path),
        ]
        sources_html = self._render_link_group("Artefatos disponiveis", source_links)
        if sources_html:
            groups.append(sources_html)

        request_entries = self._load_network_entries(step.network_summary_path)
        request_links = []
        for index, entry in enumerate(request_entries, start=1):
            base_label = f"Req {index:03d} - {entry.get('method', 'GET')} {entry.get('status', '-')}"
            request_links.extend(
                [
                    (f"{base_label} headers", entry.get("request_headers_path")),
                    (f"{base_label} body", entry.get("request_body_path")),
                    (f"{base_label} response", entry.get("response_body_path")),
                    (f"{base_label} curl", entry.get("curl_command_path")),
                ]
            )
        request_group_html = self._render_link_group("Links tecnicos de request", request_links)
        if request_group_html:
            groups.append(request_group_html)

        if not groups:
            return ""
        return f"""
        <div class="artifact-groups">
          {"".join(groups)}
        </div>
"""

    def _render_link_group(self, title: str, items: list[tuple[str, str | None]]) -> str:
        valid_items = [(label, path) for label, path in items if self._has_value(path)]
        if not valid_items:
            return ""
        links = "\n".join(
            f'<a class="link-pill" href="{self._href(path)}"><span>{self._escape(label)}</span><span>Abrir</span></a>'
            for label, path in valid_items
        )
        return f"""
          <section class="artifact-group">
            <h4>{self._escape(title)}</h4>
            <div class="link-list">
              {links}
            </div>
          </section>
"""

    def _render_requests_table(self, step: Step) -> str:
        entries = self._analyze_step(step)["network_entries"]
        if not entries:
            return ""
        rows = []
        for index, entry in enumerate(entries, start=1):
            status = entry.get("status")
            status_value = str(status) if status is not None else ("falhou" if entry.get("failed") else "-")
            duration = self._network_duration_ms(entry)
            method = entry.get("method") or "-"
            url = entry.get("url") or "-"
            if len(url) > 120:
                url = url[:117] + "..."
            artifact_links = [
                self._table_link("Headers", entry.get("request_headers_path")),
                self._table_link("Body", entry.get("request_body_path")),
                self._table_link("Response", entry.get("response_body_path")),
                self._table_link("Curl", entry.get("curl_command_path")),
            ]
            rows.append(
                f"""
            <tr>
              <td>{index}</td>
              <td>{self._escape(method)}</td>
              <td>{self._escape(status_value)}</td>
              <td class="mono">{self._escape(url)}</td>
              <td>{self._escape(duration)}</td>
              <td>{artifact_links[0]}</td>
              <td>{artifact_links[1]}</td>
              <td>{artifact_links[2]}</td>
              <td>{artifact_links[3]}</td>
            </tr>
"""
            )
        return f"""
        <div class="requests-title">
          <h4>Requisicoes e artefatos tecnicos</h4>
          <span class="muted">{len(entries)} requisicao(oes)</span>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Req.</th>
                <th>Metodo</th>
                <th>Status</th>
                <th>URL</th>
                <th>Duracao (ms)</th>
                <th>Headers</th>
                <th>Body</th>
                <th>Response</th>
                <th>Curl</th>
              </tr>
            </thead>
            <tbody>
              {"".join(rows)}
            </tbody>
          </table>
        </div>
"""

    def _render_kv_block(self, title: str, items: list[tuple[str, str | None]]) -> str:
        valid_items = [(label, value) for label, value in items if self._has_value(value)]
        if not valid_items:
            return ""
        rows = "\n".join(
            f'<div class="kv-row"><dt>{self._escape(label)}</dt><dd>{self._escape(value)}</dd></div>'
            for label, value in valid_items
        )
        return f"""
          <section class="detail-block">
            <h4>{self._escape(title)}</h4>
            <dl class="kv-list">
              {rows}
            </dl>
          </section>
"""

    def _render_metric(self, label: str, value: str | None) -> str:
        safe_value = value if self._has_value(value) else "-"
        return f"""
        <div class="metric">
          <span class="metric-label">{self._escape(label)}</span>
          <span class="metric-value">{self._escape(safe_value)}</span>
        </div>
"""

    def _render_summary_card(self, label: str, value: str | None, small: bool = False) -> str:
        safe_value = value if self._has_value(value) else "-"
        css = "summary-value small" if small else "summary-value"
        return f"""
        <div class="summary-card">
          <span class="summary-label">{self._escape(label)}</span>
          <span class="{css}">{self._escape(safe_value)}</span>
        </div>
"""

    def _load_network_entries(self, relative_network_path: str | None) -> list[dict]:
        if not self._has_value(relative_network_path):
            return []
        cache_key = str(relative_network_path)
        if cache_key in self._network_cache:
            return self._network_cache[cache_key]
        try:
            network_path = self._session_output_dir / relative_network_path
            entries = json.loads(network_path.read_text(encoding="utf-8"))
            if not isinstance(entries, list):
                entries = []
        except Exception:
            entries = []
        self._network_cache[cache_key] = entries
        return entries

    def _load_console_entries(self, relative_console_path: str | None) -> list[dict]:
        if not self._has_value(relative_console_path):
            return []
        cache_key = str(relative_console_path)
        if cache_key in self._console_cache:
            return self._console_cache[cache_key]
        try:
            console_path = self._session_output_dir / relative_console_path
            entries = json.loads(console_path.read_text(encoding="utf-8"))
            if not isinstance(entries, list):
                entries = []
        except Exception:
            entries = []
        self._console_cache[cache_key] = entries
        return entries

    def _analyze_step(self, step: Step) -> dict[str, object]:
        cached = self._step_analysis_cache.get(step.number)
        if cached is not None:
            return cached

        network_entries = self._load_network_entries(step.network_summary_path)
        failed_requests = sum(1 for entry in network_entries if self._network_entry_failed(entry))

        if self._has_value(step.notes):
            status = self._status_palette("manual")
        elif step.console_error_count > 0 or failed_requests > 0:
            status = self._status_palette("error")
        elif step.console_warning_count > 0 or self._has_relevant_console_logs(step):
            status = self._status_palette("attention")
        else:
            status = self._status_palette("ok")

        analysis = {
            "status": status,
            "network_entries": network_entries,
            "network_count": len(network_entries),
            "failed_requests": failed_requests,
            "console_logs": step.console_log_count,
            "console_warnings": step.console_warning_count,
            "console_errors": step.console_error_count,
            "console_text": f"{step.console_log_count} log(s) / {step.console_warning_count} warn / {step.console_error_count} err",
        }
        self._step_analysis_cache[step.number] = analysis
        return analysis

    def _status_palette(self, key: str) -> dict[str, str]:
        mapping = {
            "ok": {"key": "ok", "label": "OK", "badge": "ok"},
            "attention": {"key": "attention", "label": "Atencao", "badge": "attention"},
            "error": {"key": "error", "label": "Erro", "badge": "error"},
            "manual": {"key": "manual", "label": "Manual", "badge": "manual"},
        }
        return mapping.get(key, mapping["ok"])

    def _overall_status(self, statuses: list[str]) -> str:
        if "error" in statuses:
            return "error"
        if "attention" in statuses:
            return "attention"
        if "manual" in statuses:
            return "manual"
        return "ok"

    def _has_relevant_console_logs(self, step: Step) -> bool:
        if step.console_log_count > 0:
            return True
        for entry in self._load_console_entries(step.console_summary_path):
            level = str(entry.get("level", "")).lower()
            if level in {"log", "warning", "warn", "error", "verbose"}:
                return True
        return False

    def _network_entry_failed(self, entry: dict) -> bool:
        status = entry.get("status")
        if entry.get("failed"):
            return True
        return isinstance(status, int) and status >= 400

    def _network_duration_ms(self, entry: dict) -> str:
        try:
            started = float(entry.get("started_at"))
            finished = float(entry.get("finished_at"))
            return str(round((finished - started) * 1000))
        except Exception:
            return "-"

    def _network_summary_text(self, step: Step) -> str | None:
        entries = self._load_network_entries(step.network_summary_path)
        if not entries:
            return None
        failed = sum(1 for entry in entries if self._network_entry_failed(entry))
        payload = sum(int(entry.get("response_body_size_bytes") or 0) for entry in entries)
        base = f"{len(entries)} requisicao(oes)"
        if failed:
            base += f", {failed} com falha"
        if payload:
            base += f", {self._format_bytes(payload)} recebidos"
        return base

    def _table_link(self, label: str, path: str | None) -> str:
        if not self._has_value(path):
            return '<span class="muted">-</span>'
        return f'<a href="{self._href(path)}">{self._escape(label)}</a>'

    def _profile_summary(self, profile: dict) -> str:
        summary_parts = [profile.get("label")] if profile.get("label") else []
        enabled = self._enabled_profile_flags(profile)
        if enabled:
            summary_parts.append(", ".join(enabled))
        return " | ".join(summary_parts) if summary_parts else "-"

    def _enabled_profile_flags(self, profile: dict) -> list[str]:
        labels = {
            "capture_screenshot": "captura de tela",
            "capture_mouse": "mouse",
            "capture_keyboard": "teclado",
            "capture_active_window": "janela ativa",
            "chrome_cdp_enabled": "CDP",
            "capture_page_url": "URL",
            "capture_page_title": "titulo",
            "capture_page_html": "HTML da pagina",
            "capture_console": "console",
            "capture_network": "network",
            "capture_headers": "headers",
            "capture_request_body": "body request",
            "capture_response_body": "body response",
        }
        return [label for key, label in labels.items() if profile.get(key)]

    def _format_iso(self, value: str | None, fmt: str) -> str:
        if not self._has_value(value):
            return "-"
        try:
            return datetime.fromisoformat(str(value)).strftime(fmt)
        except Exception:
            return str(value)

    def _format_click(self, step: Step) -> str | None:
        if step.click_x is None or step.click_y is None:
            return None
        return f"({step.click_x}, {step.click_y})"

    def _format_bytes(self, size: int) -> str:
        units = ["B", "KB", "MB", "GB"]
        value = float(size)
        for unit in units:
            if value < 1024 or unit == units[-1]:
                if unit == "B":
                    return f"{int(value)} {unit}"
                return f"{value:.2f} {unit}"
            value /= 1024
        return f"{size} B"

    def _render_css_vars(self, css_vars: dict[str, object]) -> str:
        lines = []
        for name, value in css_vars.items():
            lines.append(f"      --{name}: {value};")
        return "\n".join(lines)

    def _base_css(self, css_vars: str) -> str:
        return f"""    :root {{
{css_vars}
    }}
    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; }}
    body {{
      margin: 0;
      font-family: "Segoe UI", Arial, sans-serif;
      color: var(--text);
      background: var(--body-gradient);
    }}
    a {{ color: var(--primary); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    .report {{
      width: min(1280px, calc(100% - 32px));
      margin: 24px auto 48px;
    }}
    .panel {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
    }}
    .hero {{
      padding: 28px;
      margin-bottom: 20px;
      background: var(--hero-gradient);
      position: relative;
      overflow: hidden;
    }}
    .hero::after {{
      content: "";
      position: absolute;
      right: -48px;
      bottom: -72px;
      width: 220px;
      height: 220px;
      border-radius: 50%;
      background: var(--hero-orb);
    }}
    .hero h1 {{
      margin: 0;
      font-size: 32px;
      line-height: 1.15;
    }}
    .hero p {{
      margin: 8px 0 0;
      color: var(--muted);
      font-size: 14px;
    }}
    .section {{
      margin-bottom: 20px;
      padding: 22px 24px;
    }}
    .section h2 {{
      margin: 0 0 16px;
      font-size: 22px;
    }}
    .section-head {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      margin-bottom: 16px;
    }}
    .section-copy {{
      color: var(--muted);
      font-size: 13px;
      margin: 0;
    }}
    .meta-grid,
    .summary-grid,
    .detail-grid {{
      display: grid;
      gap: 14px;
    }}
    .meta-grid {{
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      margin-top: 20px;
    }}
    .summary-grid {{
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    }}
    .detail-grid {{
      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
      margin-top: 18px;
    }}
    .metric,
    .summary-card,
    .detail-block,
    .artifact-group,
    .image-frame {{
      border: 1px solid var(--line);
      border-radius: 16px;
      background: var(--card-gradient);
    }}
    .metric,
    .summary-card {{
      padding: 16px;
      min-height: 96px;
    }}
    .metric-label,
    .summary-label {{
      display: block;
      color: var(--muted);
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      margin-bottom: 8px;
    }}
    .metric-value,
    .summary-value {{
      display: block;
      font-size: 20px;
      font-weight: 700;
      line-height: 1.25;
      word-break: break-word;
    }}
    .summary-value.small {{
      font-size: 14px;
      font-weight: 600;
      line-height: 1.5;
    }}
    .badge {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.04em;
      text-transform: uppercase;
      white-space: nowrap;
      border: 1px solid transparent;
    }}
    .badge.ok {{ color: var(--success); background: var(--success-soft); border-color: rgba(23, 122, 77, 0.14); }}
    .badge.attention {{ color: var(--warning); background: var(--warning-soft); border-color: rgba(154, 103, 0, 0.16); }}
    .badge.error {{ color: var(--danger); background: var(--danger-soft); border-color: rgba(191, 47, 69, 0.15); }}
    .badge.manual {{ color: var(--manual); background: var(--manual-soft); border-color: rgba(91, 82, 204, 0.15); }}
    .table-wrap {{
      overflow-x: auto;
      border: 1px solid var(--line);
      border-radius: 16px;
      background: #fff;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
    }}
    th,
    td {{
      padding: 12px 14px;
      border-bottom: 1px solid var(--line);
      vertical-align: top;
      text-align: left;
      font-size: 13px;
    }}
    th {{
      background: var(--panel-soft);
      color: var(--muted);
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }}
    tr:last-child td {{ border-bottom: none; }}
    .timeline-table td:nth-child(1),
    .timeline-table td:nth-child(2),
    .timeline-table td:nth-child(7),
    .timeline-table td:nth-child(8) {{
      white-space: nowrap;
    }}
    .muted {{
      color: var(--muted);
    }}
    .step-card {{
      padding: 20px;
      margin-bottom: 18px;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .step-header {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 16px;
      margin-bottom: 18px;
      padding-bottom: 14px;
      border-bottom: 1px solid var(--line);
    }}
    .step-header h3 {{
      margin: 0;
      font-size: 22px;
    }}
    .step-meta {{
      margin-top: 6px;
      color: var(--muted);
      font-size: 13px;
    }}
    .image-frame {{
      padding: 14px;
      margin-bottom: 18px;
      background: var(--image-gradient);
    }}
    .image-frame img {{
      display: block;
      width: 100%;
      height: auto;
      border: 1px solid var(--line-strong);
      border-radius: 12px;
      background: #fff;
    }}
    .caption {{
      margin-top: 10px;
      font-size: 12px;
      color: var(--muted);
    }}
    .detail-block {{
      padding: 16px;
    }}
    .detail-block h4 {{
      margin: 0 0 12px;
      font-size: 15px;
    }}
    .kv-list {{
      display: grid;
      gap: 10px;
      margin: 0;
    }}
    .kv-row {{
      display: grid;
      grid-template-columns: minmax(120px, 168px) 1fr;
      gap: 12px;
      align-items: start;
    }}
    .kv-row dt {{
      color: var(--muted);
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }}
    .kv-row dd {{
      margin: 0;
      font-size: 13px;
      word-break: break-word;
    }}
    .artifact-groups {{
      display: grid;
      gap: 14px;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      margin-top: 18px;
    }}
    .artifact-group {{
      padding: 16px;
    }}
    .artifact-group h4 {{
      margin: 0 0 12px;
      font-size: 15px;
    }}
    .link-list {{
      display: grid;
      gap: 8px;
    }}
    .link-pill {{
      display: inline-flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      padding: 10px 12px;
      border-radius: 12px;
      border: 1px solid var(--line);
      background: var(--panel-soft);
      font-size: 13px;
    }}
    .mono {{
      font-family: Consolas, "Courier New", monospace;
      font-size: 12px;
      word-break: break-word;
    }}
    .empty-state {{
      color: var(--muted);
      font-style: italic;
      font-size: 13px;
    }}
    .requests-title {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      margin: 18px 0 10px;
    }}
    .requests-title h4 {{
      margin: 0;
      font-size: 16px;
    }}
    @media (max-width: 880px) {{
      .report {{ width: calc(100% - 20px); margin: 12px auto 28px; }}
      .hero, .section, .step-card {{ padding: 16px; }}
      .step-header {{ flex-direction: column; align-items: stretch; }}
      .kv-row {{ grid-template-columns: 1fr; gap: 4px; }}
    }}
    @media print {{
      @page {{ size: A4; margin: 12mm; }}
      body {{ background: #fff; }}
      .report {{ width: 100%; margin: 0; }}
      .panel {{ box-shadow: none; }}
      a {{ color: inherit; text-decoration: none; }}
      .section, .step-card, .hero {{ break-inside: avoid; page-break-inside: avoid; }}
      .table-wrap {{ overflow: visible; }}
    }}"""

    def _href(self, value: str) -> str:
        return self._escape(str(value).replace("\\", "/"))

    def _escape(self, value: str | None) -> str:
        return html.escape("" if value is None else str(value))

    def _has_value(self, value: str | None) -> bool:
        if value is None:
            return False
        text = str(value).strip()
        return text not in {"", "-"}
