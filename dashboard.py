"""Build a self-contained, offline HTML view of the SQL report results."""
from __future__ import annotations

from html import escape
from pathlib import Path
import re


def safe(value: object) -> str:
    return escape(str(value), quote=True)


def bar(label: object, count: object, maximum: int) -> str:
    width = round(100 * int(count) / maximum) if maximum else 0
    return (
        '<div class="bar-row">'
        f'<span class="bar-label">{safe(label)}</span>'
        '<span class="bar-track">'
        f'<span class="bar-fill" style="width:{width}%"></span>'
        '</span>'
        f'<strong>{safe(count)}</strong>'
        '</div>'
    )


def render_dashboard(
    results: dict[str, list[dict[str, object]]], cutoff: str, output_dir: Path
) -> None:
    overview = results["overview"][0]
    metrics = (
        ("Requests", overview["total_requests"]),
        ("Open", overview["open_requests"]),
        ("Overdue open", overview["overdue_open_requests"]),
        ("With quality issue", overview["requests_with_quality_issue"]),
    )
    cards = "".join(
        f'<div class="card"><span>{safe(label)}</span><strong>{safe(value)}</strong></div>'
        for label, value in metrics
    )

    rules = results["quality_rules"]
    max_rule = max((int(row["affected_requests"]) for row in rules), default=0)
    rule_labels = {
        "duplicate_reference": "Duplicate reference",
        "missing_team": "Missing team",
        "incomplete_documents": "Incomplete documents",
        "due_before_opened": "Due before opened",
        "status_date_conflict": "Status/date conflict",
    }
    rule_bars = "".join(
        bar(rule_labels[str(row["rule"])], row["affected_requests"], max_rule)
        for row in rules
    )

    teams = results["team_summary"]
    team_rows = "".join(
        "<tr>"
        f"<th scope='row'>{safe(row['team'])}</th>"
        f"<td>{safe(row['total_requests'])}</td>"
        f"<td>{safe(row['open_requests'])}</td>"
        f"<td>{safe(row['overdue_open_requests'])}</td>"
        f"<td>{safe(row['incomplete_document_requests'])}</td>"
        "</tr>"
        for row in teams
    )

    months = results["monthly_trend"]
    max_month = max((int(row["opened_requests"]) for row in months), default=0)
    month_bars = "".join(
        bar(row["opened_month"], row["opened_requests"], max_month)
        for row in months
    )
    month_note = ", ".join(
        f"{safe(row['opened_month'])}: {safe(row['currently_closed_requests'])} currently closed"
        for row in months
    )

    flag_labels = (
        ("duplicate_reference", "Duplicate"),
        ("missing_team", "No team"),
        ("incomplete_documents", "Documents"),
        ("due_before_opened", "Date order"),
        ("status_date_conflict", "Status/date"),
        ("overdue_open", "Overdue"),
    )
    queue_rows = "".join(
        "<tr>"
        f"<th scope='row'>{safe(row['request_id'])}</th>"
        f"<td>{safe(row['reference_code'])}</td>"
        f"<td>{safe(row['team'] or 'Unassigned')}</td>"
        f"<td>{safe(row['due_on'])}</td>"
        f"<td>{safe(row['flag_count'])}</td>"
        "<td>" + ", ".join(
            label for key, label in flag_labels if int(row[key]) == 1
        ) + "</td>"
        "</tr>"
        for row in results["review_queue"]
    )

    page = PAGE
    for marker, content in {
        "__CUTOFF__": safe(cutoff),
        "__CARDS__": cards,
        "__RULE_BARS__": rule_bars,
        "__TEAM_ROWS__": team_rows,
        "__MONTH_BARS__": month_bars,
        "__MONTH_NOTE__": month_note,
        "__QUEUE_ROWS__": queue_rows,
    }.items():
        page = page.replace(marker, content)
    (output_dir / "dashboard.html").write_text(page, encoding="utf-8")
    (output_dir / "dashboard.pt-BR.html").write_text(
        portuguese_dashboard(page), encoding="utf-8"
    )


PORTUGUESE_LABELS = {
    "Back-Office Data Quality": "Qualidade de dados operacionais",
    "Request quality overview": "Visão geral da qualidade das solicitações",
    "SQL checks for workload, overdue requests, missing information, and cases that need human review.":
        "Consultas SQL sobre volume de trabalho, atrasos, informações incompletas e casos que precisam de revisão humana.",
    "Fictional snapshot:": "Retrato fictício:",
    "Overdue cutoff:": "Data de corte para atrasos:",
    "Requests": "Solicitações",
    "Open": "Abertas",
    "Overdue open": "Abertas em atraso",
    "With quality issue": "Com inconsistências",
    "Quality checks": "Verificações de qualidade",
    "Duplicate reference": "Referência repetida",
    "Missing team": "Sem equipe",
    "Incomplete documents": "Documentação incompleta",
    "Due before opened": "Vencimento antes da abertura",
    "Status/date conflict": "Conflito entre status e data",
    "A request may fail more than one check. Counts must not be added together.":
        "Uma solicitação pode falhar em mais de uma regra. As contagens não devem ser somadas.",
    "Requests opened by month": "Solicitações abertas por mês",
    "“Currently closed” refers to the snapshot, not the month of closure.":
        "“Encerradas no retrato” descreve o estado na base, não o mês do encerramento.",
    "currently closed": "encerradas no retrato",
    "Workload by team": "Volume por equipe",
    "Team": "Equipe",
    "Unassigned": "Sem equipe",
    "Priority review queue": "Fila priorizada para revisão",
    "The top 50 flagged requests, ordered by number of flags. This list recommends investigation and makes no automatic corrections.":
        "As 50 primeiras solicitações sinalizadas, ordenadas pelo número de alertas. A lista orienta a investigação e não corrige registros automaticamente.",
    "Search this queue": "Buscar nesta fila",
    "Request": "Solicitação",
    "Reference": "Referência",
    "Due": "Vencimento",
    "Flags": "Alertas",
    "Reasons": "Motivos",
    "Duplicate": "Referência repetida",
    "No team": "Sem equipe",
    "Documents": "Documentos",
    "Date order": "Ordem das datas",
    "Status/date": "Status/data",
    "Overdue": "Atraso",
    "No requests found.": "Nenhuma solicitação encontrada.",
    "All 240 records are generated for demonstration. The dataset contains no personal or employer information. Only overdue measures use the cutoff date; other metrics describe the fixed snapshot.":
        "Os 240 registros foram gerados para demonstração. A base não contém informações pessoais nem de empregadores. Apenas as medidas de atraso usam a data de corte; as demais descrevem o retrato fixo da base.",
}


def portuguese_dashboard(page: str) -> str:
    """Translate presentation text while preserving SQL values and English output."""
    phrases = re.compile("|".join(
        re.escape(label) for label in sorted(PORTUGUESE_LABELS, key=len, reverse=True)
    ))
    page = re.sub(
        r">([^<]*)<",
        lambda match: ">" + phrases.sub(
            lambda phrase: PORTUGUESE_LABELS[phrase.group()], match.group(1)
        ) + "<",
        page,
    )
    return page.replace('lang="en"', 'lang="pt-BR"').replace(
        'placeholder="Request, reference, team, or flag"',
        'placeholder="Solicitação, referência, equipe ou alerta"',
    ).replace(
        'grid-template-columns: 150px 1fr 34px',
        'grid-template-columns: 195px 1fr 34px',
    ).replace('white-space: nowrap; }\n    .bar-track',
              'white-space: normal; }\n    .bar-track')


PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Back-Office Data Quality</title>
  <style>
    :root { color-scheme: light; font-family: Arial, Helvetica, sans-serif; background: #f5f7fb; color: #172235; }
    * { box-sizing: border-box; }
    body { margin: 0; line-height: 1.45; }
    main { max-width: 1120px; margin: auto; padding: 28px 22px 64px; }
    header { background: #11233f; color: #fff; padding: 36px 22px; }
    header > div { max-width: 1120px; margin: auto; }
    .eyebrow { color: #9fdbff; font-size: .75rem; font-weight: bold; letter-spacing: .14em; text-transform: uppercase; }
    h1 { margin: 8px 0 10px; font-size: clamp(1.8rem, 4vw, 2.7rem); }
    header p { max-width: 720px; margin: 0; color: #d7e5f4; }
    .meta { margin-top: 17px; font-size: .9rem; color: #d7e5f4; }
    .cards { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin: 22px 0; }
    .card, section { background: #fff; border: 1px solid #dce4ef; border-radius: 12px; box-shadow: 0 3px 14px rgba(18, 37, 65, .04); }
    .card { padding: 18px; }
    .card span { display: block; color: #4b5d74; font-size: .88rem; }
    .card strong { display: block; color: #123a66; font-size: 2rem; margin-top: 5px; }
    .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
    section { padding: 21px; margin-bottom: 18px; }
    h2 { font-size: 1.12rem; margin: 0 0 14px; }
    .note { color: #53657c; font-size: .84rem; margin: 10px 0 0; }
    .bar-row { display: grid; grid-template-columns: 150px 1fr 34px; align-items: center; gap: 11px; margin: 12px 0; font-size: .88rem; }
    .bar-label { white-space: nowrap; }
    .bar-track { height: 12px; border-radius: 20px; background: #e9eef5; overflow: hidden; }
    .bar-fill { display: block; height: 100%; border-radius: 20px; background: #1c75bc; }
    .bar-row strong { text-align: right; }
    .table-wrap { overflow-x: auto; }
    table { border-collapse: collapse; width: 100%; font-size: .88rem; }
    th, td { padding: 10px 9px; text-align: left; border-bottom: 1px solid #e5ebf2; white-space: nowrap; }
    thead th { background: #edf3f9; color: #314968; }
    tbody tr:hover { background: #f5f9fd; }
    input { display: block; width: 100%; max-width: 360px; padding: 10px 12px; margin: 0 0 14px; border: 1px solid #aebdd0; border-radius: 7px; font: inherit; }
    footer { color: #53657c; font-size: .84rem; margin-top: 20px; }
    @media (max-width: 750px) { .cards { grid-template-columns: 1fr 1fr; } .grid { grid-template-columns: 1fr; } .bar-row { grid-template-columns: 135px 1fr 30px; } }
    @media (max-width: 430px) { .cards { grid-template-columns: 1fr; } }
  </style>
</head>
<body>
  <header><div>
    <div class="eyebrow">Request quality overview</div>
    <h1>Back-Office Data Quality</h1>
    <p>SQL checks for workload, overdue requests, missing information, and cases that need human review.</p>
    <div class="meta">Fictional snapshot: 2026-09-30 &nbsp;·&nbsp; Overdue cutoff: __CUTOFF__</div>
  </div></header>
  <main>
    <div class="cards">__CARDS__</div>
    <div class="grid">
      <section aria-labelledby="quality-heading">
        <h2 id="quality-heading">Quality checks</h2>
        __RULE_BARS__
        <p class="note">A request may fail more than one check. Counts must not be added together.</p>
      </section>
      <section aria-labelledby="monthly-heading">
        <h2 id="monthly-heading">Requests opened by month</h2>
        __MONTH_BARS__
        <p class="note">__MONTH_NOTE__. “Currently closed” refers to the snapshot, not the month of closure.</p>
      </section>
    </div>
    <section aria-labelledby="team-heading">
      <h2 id="team-heading">Workload by team</h2>
      <div class="table-wrap"><table>
        <thead><tr><th>Team</th><th>Total</th><th>Open</th><th>Overdue open</th><th>Incomplete documents</th></tr></thead>
        <tbody>__TEAM_ROWS__</tbody>
      </table></div>
    </section>
    <section aria-labelledby="queue-heading">
      <h2 id="queue-heading">Priority review queue</h2>
      <p class="note">The top 50 flagged requests, ordered by number of flags. This list recommends investigation and makes no automatic corrections.</p>
      <label for="request-search">Search this queue</label>
      <input id="request-search" type="search" placeholder="Request, reference, team, or flag">
      <div id="queue-status" role="status"></div>
      <div class="table-wrap"><table id="queue-table">
        <thead><tr><th>Request</th><th>Reference</th><th>Team</th><th>Due</th><th>Flags</th><th>Reasons</th></tr></thead>
        <tbody>__QUEUE_ROWS__</tbody>
      </table></div>
    </section>
    <footer>All 240 records are generated for demonstration. The dataset contains no personal or employer information. Only overdue measures use the cutoff date; other metrics describe the fixed snapshot.</footer>
  </main>
  <script>
    const search = document.getElementById('request-search');
    const queue = document.getElementById('queue-table');
    const queueStatus = document.getElementById('queue-status');
    const rows = queue.querySelectorAll('tbody tr');

    function filterQueue() {
      const query = search.value.toLowerCase().trim();
      let hasMatches = false;
      for (const row of rows) {
        row.hidden = !row.textContent.toLowerCase().includes(query);
        if (!row.hidden) hasMatches = true;
      }
      queue.hidden = !hasMatches;
      queueStatus.textContent = hasMatches ? '' : 'No requests found.';
    }

    search.addEventListener('input', filterQueue);
    filterQueue();
  </script>
</body>
</html>
"""
