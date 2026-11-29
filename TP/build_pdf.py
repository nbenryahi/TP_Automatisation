#!/usr/bin/env python3
"""
Convertisseur de COMPTE_RENDU_TP_AUTOMATISATION.md vers PDF haute fidélité
via génération HTML/CSS soignée et impression Chrome / Edge headless.
"""

import base64
import html
import os
import re
import subprocess
from pathlib import Path

def image_to_base64(img_path: Path) -> str:
    if not img_path.exists():
        return ""
    suffix = img_path.suffix.lower()
    mime = "image/jpeg" if suffix in (".jpg", ".jpeg") else "image/png"
    encoded = base64.b64encode(img_path.read_bytes()).decode("utf-8")
    return f"data:{mime};base64,{encoded}"

def parse_markdown_to_html(md_text: str, base_dir: Path) -> str:
    lines = md_text.splitlines()
    html_out = []
    in_code_block = False
    code_block_lang = ""
    code_lines = []
    in_table = False
    table_rows = []
    in_ul = False
    in_ol = False

    def close_lists():
        nonlocal in_ul, in_ol
        res = []
        if in_ul:
            res.append("</ul>")
            in_ul = False
        if in_ol:
            res.append("</ol>")
            in_ol = False
        return res

    def format_inline(text: str) -> str:
        # Code inline
        text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
        # Bold + Italic
        text = re.sub(r"\*\*\*([^*]+)\*\*\*", r"<strong><em>\1</em></strong>", text)
        # Bold
        text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
        # Italic
        text = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", text)
        # Inline math
        text = text.replace(r"$\rightarrow$", "→")
        text = text.replace(r"\rightarrow", "→")
        text = text.replace(r"\times", "×")
        text = text.replace(r"\ge", "≥")
        text = text.replace(r"\le", "≤")
        text = text.replace(r"$", "")
        # Links
        text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
        return text

    i = 0
    while i < len(lines):
        line = lines[i]

        # Bloc de code
        if line.strip().startswith("```"):
            if not in_code_block:
                html_out.extend(close_lists())
                in_code_block = True
                code_block_lang = line.strip()[3:].strip()
                code_lines = []
            else:
                in_code_block = False
                escaped_code = html.escape("\n".join(code_lines))
                html_out.append(f'<pre class="code-block language-{code_block_lang}"><code>{escaped_code}</code></pre>')
            i += 1
            continue

        if in_code_block:
            code_lines.append(line)
            i += 1
            continue

        # Ligne vide
        stripped = line.strip()
        if not stripped:
            html_out.extend(close_lists())
            if in_table:
                # render table
                html_out.append(render_table(table_rows, format_inline))
                in_table = False
                table_rows = []
            i += 1
            continue

        # Séparateur horizontal
        if stripped in ("---", "***", "___"):
            html_out.extend(close_lists())
            html_out.append("<hr/>")
            i += 1
            continue

        # Tableaux markdown
        if stripped.startswith("|") and stripped.endswith("|"):
            html_out.extend(close_lists())
            in_table = True
            table_rows.append(stripped)
            i += 1
            continue
        elif in_table:
            html_out.append(render_table(table_rows, format_inline))
            in_table = False
            table_rows = []

        # Images Markdown ![Alt](path)
        img_match = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", stripped)
        if img_match:
            html_out.extend(close_lists())
            alt_text = img_match.group(1)
            img_rel_path = img_match.group(2)
            # Résolution de l'image
            local_img_path = (base_dir / img_rel_path).resolve()
            b64_src = image_to_base64(local_img_path)
            if not b64_src:
                # Fallback sur dossier images
                fname = Path(img_rel_path).name
                b64_src = image_to_base64(base_dir / "images" / fname)

            # Vérifier si la ligne suivante est une légende en italique
            caption_html = ""
            if i + 1 < len(lines) and lines[i + 1].strip().startswith("*Figure"):
                caption_html = f'<figcaption>{format_inline(lines[i+1].strip())}</figcaption>'
                i += 1

            html_out.append(
                f'<figure class="figure-container">'
                f'<img src="{b64_src}" alt="{html.escape(alt_text)}"/>'
                f'{caption_html}'
                f'</figure>'
            )
            i += 1
            continue

        # Titres
        if stripped.startswith("# "):
            html_out.extend(close_lists())
            html_out.append(f'<h1>{format_inline(stripped[2:])}</h1>')
            i += 1
            continue
        if stripped.startswith("## "):
            html_out.extend(close_lists())
            html_out.append(f'<h2>{format_inline(stripped[3:])}</h2>')
            i += 1
            continue
        if stripped.startswith("### "):
            html_out.extend(close_lists())
            html_out.append(f'<h3>{format_inline(stripped[4:])}</h3>')
            i += 1
            continue

        # Listes ordonnées (ex: 1. ...)
        ol_match = re.match(r"^(\d+)\.\s+(.*)", stripped)
        if ol_match:
            if in_ul:
                html_out.extend(close_lists())
            if not in_ol:
                html_out.append("<ol>")
                in_ol = True
            html_out.append(f'<li>{format_inline(ol_match.group(2))}</li>')
            i += 1
            continue

        # Listes non-ordonnées (* ou -)
        ul_match = re.match(r"^[\*\-]\s+(.*)", stripped)
        if ul_match:
            if in_ol:
                html_out.extend(close_lists())
            if not in_ul:
                html_out.append("<ul>")
                in_ul = True
            html_out.append(f'<li>{format_inline(ul_match.group(1))}</li>')
            i += 1
            continue

        # Paragraphe standard
        html_out.extend(close_lists())
        html_out.append(f'<p>{format_inline(stripped)}</p>')
        i += 1

    html_out.extend(close_lists())
    if in_table:
        html_out.append(render_table(table_rows, format_inline))

    return "\n".join(html_out)

def render_table(rows: list[str], format_fn) -> str:
    if len(rows) < 2:
        return ""
    header_cells = [c.strip() for c in rows[0].strip("|").split("|")]
    # Vérifier ligne séparatrice
    body_start_idx = 2 if len(rows) > 1 and "---" in rows[1] else 1

    html_table = ['<div class="table-wrapper"><table><thead><tr>']
    for hc in header_cells:
        html_table.append(f'<th>{format_fn(hc)}</th>')
    html_table.append('</tr></thead><tbody>')

    for r in rows[body_start_idx:]:
        cells = [c.strip() for c in r.strip("|").split("|")]
        html_table.append('<tr>')
        for c in cells:
            html_table.append(f'<td>{format_fn(c)}</td>')
        html_table.append('</tr>')

    html_table.append('</tbody></table></div>')
    return "\n".join(html_table)

def generate_html_document(body_html: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8"/>
<title>Compte rendu – TP : Automatisation et enrichissement des alertes Wazuh</title>
<style>
@page {{
    size: A4;
    margin: 22mm 18mm 22mm 18mm;
    @bottom-center {{
        content: counter(page);
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
        font-size: 9pt;
        color: #718096;
    }}
}}

body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    color: #1a202c;
    background: #ffffff;
    font-size: 10.5pt;
    line-height: 1.55;
    margin: 0;
    padding: 0;
}}

/* En-tête */
h1 {{
    font-size: 19pt;
    color: #1a365d;
    border-bottom: 2.5px solid #2b6cb0;
    padding-bottom: 8px;
    margin-top: 0;
    margin-bottom: 16px;
    font-weight: 700;
}}

h2 {{
    font-size: 13.5pt;
    color: #2b6cb0;
    border-bottom: 1px solid #e2e8f0;
    padding-bottom: 5px;
    margin-top: 24px;
    margin-bottom: 12px;
    font-weight: 600;
    page-break-after: avoid;
}}

h3 {{
    font-size: 11pt;
    color: #2d3748;
    margin-top: 16px;
    margin-bottom: 8px;
    font-weight: 600;
    page-break-after: avoid;
}}

p {{
    margin-top: 0;
    margin-bottom: 10px;
    text-align: justify;
}}

strong {{
    color: #1a202c;
    font-weight: 600;
}}

em {{
    color: #4a5568;
}}

/* Liens */
a {{
    color: #2b6cb0;
    text-decoration: none;
}}

/* Tableaux */
.table-wrapper {{
    margin: 14px 0;
    overflow-x: auto;
    page-break-inside: avoid;
}}

table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 9.5pt;
    border: 1px solid #cbd5e0;
}}

th {{
    background-color: #2b6cb0;
    color: #ffffff;
    font-weight: 600;
    text-align: left;
    padding: 7px 10px;
    border: 1px solid #2b6cb0;
}}

td {{
    padding: 6px 10px;
    border: 1px solid #e2e8f0;
    vertical-align: top;
}}

tr:nth-child(even) {{
    background-color: #f7fafc;
}}

/* Listes */
ul, ol {{
    margin-top: 0;
    margin-bottom: 12px;
    padding-left: 24px;
}}

li {{
    margin-bottom: 5px;
}}

/* Blocs de code */
pre.code-block {{
    background-color: #1a202c;
    color: #e2e8f0;
    padding: 12px 14px;
    border-radius: 6px;
    font-family: "Consolas", "Courier New", monospace;
    font-size: 9pt;
    line-height: 1.45;
    overflow-x: auto;
    margin: 12px 0;
    page-break-inside: avoid;
    box-shadow: inset 0 1px 3px rgba(0,0,0,0.3);
}}

code {{
    font-family: "Consolas", "Courier New", monospace;
    font-size: 9.5pt;
    background-color: #edf2f7;
    color: #c53030;
    padding: 1px 4px;
    border-radius: 3px;
}}

pre code {{
    background-color: transparent;
    color: inherit;
    padding: 0;
}}

/* Figures et Captures d'écran */
.figure-container {{
    margin: 16px 0;
    text-align: center;
    page-break-inside: avoid;
}}

.figure-container img {{
    max-width: 95%;
    height: auto;
    border: 1px solid #cbd5e0;
    border-radius: 6px;
    box-shadow: 0 2px 6px rgba(0,0,0,0.08);
}}

figcaption {{
    font-size: 9pt;
    color: #4a5568;
    font-style: italic;
    margin-top: 6px;
}}

hr {{
    border: none;
    border-top: 1px solid #e2e8f0;
    margin: 20px 0;
}}
</style>
</head>
<body>
{body_html}
</body>
</html>
"""

def main():
    workspace = Path(__file__).parent.resolve()
    md_file = workspace / "COMPTE_RENDU_TP_AUTOMATISATION.md"
    html_file = workspace / "COMPTE_RENDU_TP_AUTOMATISATION.html"
    pdf_file = workspace / "COMPTE_RENDU_TP_AUTOMATISATION.pdf"

    if not md_file.exists():
        print(f"[ERREUR] Fichier introuvable : {md_file}")
        return

    print(f"[+] Lecture du markdown : {md_file}")
    md_content = md_file.read_text(encoding="utf-8")

    print("[+] Conversion Markdown vers HTML...")
    body_html = parse_markdown_to_html(md_content, workspace)
    full_html = generate_html_document(body_html)

    html_file.write_text(full_html, encoding="utf-8")
    print(f"[+] Document HTML généré : {html_file}")

    # Recherche du binaire Chrome ou Edge
    chrome_path = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    edge_path = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

    browser_bin = None
    if chrome_path.exists():
        browser_bin = str(chrome_path)
        print("[+] Utilisation du moteur Google Chrome Headless")
    elif edge_path.exists():
        browser_bin = str(edge_path)
        print("[+] Utilisation du moteur Microsoft Edge Headless")
    else:
        print("[!] Aucun navigateur Chromium trouvé pour l'impression PDF.")
        return

    cmd = [
        browser_bin,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_file}",
        str(html_file),
    ]

    print(f"[+] Génération du PDF : {pdf_file}...")
    result = subprocess.run(cmd, capture_output=True, text=True)

    if pdf_file.exists() and pdf_file.stat().st_size > 1000:
        size_kb = pdf_file.stat().st_size / 1024
        print(f"[SUCCÈS] Fichier PDF créé avec succès : {pdf_file} ({size_kb:.1f} KB)")
    else:
        print(f"[ERREUR] Échec de la génération du PDF. Sortie stderr : {result.stderr}")

if __name__ == "__main__":
    main()
