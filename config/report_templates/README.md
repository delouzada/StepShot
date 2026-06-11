Coloque nesta pasta arquivos `*.html` e, opcionalmente, `*.json` para criar templates personalizados de relatorio.

Como funciona:

- O `HTML` define a estrutura do relatorio.
- O `JSON` define metadados, textos, ordem, cores e placeholders extras.
- Se existir apenas `meu_template.html`, ele ja aparece como opcao no app.
- Se existir `meu_template.json` e `meu_template.html`, o JSON controla nome exibido, heranca e parametros.

Campos suportados no `JSON`:

- `key`: identificador interno do template.
- `label`: nome exibido na interface.
- `description`: descricao curta do template.
- `extends`: template base (`default`, `simple_visual`, `browser_technical`, `validation` ou `homologation`).
- `sort_order`: ordem no seletor.
- `html_file`: arquivo HTML usado por esse template.
- `page_title`
- `hero_title`
- `hero_subtitle`
- `summary_title`
- `summary_copy`
- `timeline_title`
- `timeline_copy`
- `details_title`
- `details_copy`
- `css_vars`: mapa de variaveis CSS.
- `placeholders`: placeholders adicionais para usar dentro do HTML.

Placeholders principais disponiveis no HTML:

- `{{page_title}}`
- `{{report_title}}`
- `{{hero_title}}`
- `{{hero_subtitle}}`
- `{{template_label}}`
- `{{capture_profile_label}}`
- `{{profile_enabled}}`
- `{{result_label}}`
- `{{result_badge_class}}`
- `{{product}}`
- `{{request_id}}`
- `{{environment}}`
- `{{operation}}`
- `{{responsible}}`
- `{{initial_notes}}`
- `{{started_label}}`
- `{{finished_label}}`
- `{{duration_label}}`
- `{{steps_count}}`
- `{{click_count}}`
- `{{typed_count}}`
- `{{network_count}}`
- `{{console_totals}}`
- `{{meta_metrics_html}}`
- `{{summary_cards_html}}`
- `{{timeline_rows_html}}`
- `{{steps_html}}`
- `{{hero_section_html}}`
- `{{summary_section_html}}`
- `{{timeline_section_html}}`
- `{{details_section_html}}`
- `{{base_css}}`

Exemplo minimo:

```json
{
  "key": "meu-template",
  "label": "Meu template",
  "extends": "browser_technical",
  "html_file": "meu_template.html",
  "placeholders": {
    "custom_note": "Texto livre vindo do JSON."
  },
  "css_vars": {
    "primary": "#8a2d3b",
    "bg": "#faf1f4"
  }
}
```

Exemplo de HTML:

```html
<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <title>{{page_title}}</title>
  <style>
{{base_css}}
  </style>
</head>
<body>
  {{hero_section_html}}
  <main class="report">
    <section class="panel section">
      <h2>Bloco customizado</h2>
      <p>{{custom_note}}</p>
      <div class="summary-grid">
        {{summary_cards_html}}
      </div>
    </section>
    {{details_section_html}}
  </main>
</body>
</html>
```
