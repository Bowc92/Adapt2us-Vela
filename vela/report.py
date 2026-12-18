"""Portable, script-free inventory report."""
from html import escape


def money(cents):
    dollars, remainder = divmod(cents, 100)
    return f"${dollars:,}.{remainder:02d}"


def report(data):
    rows = []
    for item in data["assets"]:
        estimates = list(reversed(item["estimates"]))
        history = "".join(f'<li><strong>{money(e["usd_cents"])}</strong> · {escape(e["source"])}'
                          f'<br><small>{escape(e["recorded_utc"])} UTC</small></li>' for e in estimates)
        if item["children"]:
            label = f'Parts · {money(item["known_cents"])}'
            if item["missing"]:
                label += f' · {item["missing"]} missing'
        else:
            label = "Needs estimate" if not estimates else money(item["known_cents"])
        parent = f' · Part of {escape(item["parent"])}' if item["parent"] else " · Main asset"
        rows.append(f"""<details style="margin-left:{min(item["depth"],4)*10}px">
        <summary><span>{escape(item["label"])}<small>{escape(item["id"])}{parent} · {escape(item["condition"])}</small></span>
        <b>{label}</b></summary><div>Direct estimates, newest first
        <ul>{history or "<li>No direct estimate recorded.</li>"}</ul></div></details>""")
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';base-uri 'none';form-action 'none'">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>VELA · Asset inventory</title><style>
    *{{box-sizing:border-box}}body{{color:#102e46;background:#f1f6f8;margin:0;font:16px/1.5 system-ui,sans-serif}}
    header{{background:#0a263f;color:white;padding:20px 5%;letter-spacing:.08em;font-weight:700}}
    header span{{color:#80e2e5}}main{{max-width:870px;padding:24px 5%;margin:auto;overflow-wrap:anywhere}}
    h1{{font-size:clamp(24px,4vw,34px);line-height:1.2;margin-top:6px}}
    small{{display:block;color:#45617a;font-weight:400}}section{{padding:18px 22px;background:#094e60;
    border-radius:14px;color:white}}section strong{{display:block;font-size:30px}}
    details{{background:white;border:1px solid #cbdde4;border-radius:10px;margin:10px 0}}
    summary{{display:flex;align-items:center;gap:10px;cursor:pointer;padding:14px;font-weight:650}}
    summary:before{{content:'+';color:#087885}}details[open] summary:before{{content:'−'}}
    summary b{{margin-left:auto;color:#06665e;text-align:right}}details div{{padding:14px 20px;border-top:1px solid #dae6ed}}
    li{{margin-bottom:8px}}@media(max-width:560px){{summary{{flex-wrap:wrap}}summary b{{width:100%;text-align:left}}
    summary span{{max-width:88%}}}}@media print{{details{{break-inside:avoid}}}}</style>
    <header>ADAPT2US &nbsp; / &nbsp; <span>VELA</span></header><main>
    <small>OmniVal · Mission inventory</small><h1>{escape(data["goal"])}</h1>
    <section>Recorded parts and standalone assets<strong>{money(data["known_cents"])}</strong>
    {data["missing"]} without an estimate · {len(rows)} inventory records</section>
    <p>Only the latest estimate for each standalone asset or lowest-level part counts.
    Assembly estimates stay in the history. Missing estimates are excluded.</p>
    <p>Expand a record to see its sources.</p>
    {"".join(rows) or "<p>No assets recorded.</p>"}
    <p><small>Local snapshot · Values entered by the operator in USD. Keep this file private.</small></p>
    </main></html>"""
