"""
Fill a Decskill CV DOCX template using python-docx-template (docxtpl).

Usage:
    python fill_decskill_cv.py \
      --template /path/to/template.docx \
      --json /path/to/cv_struct.json \
      --out /path/to/output.docx [--pdf]

Requirements:
    pip install docxtpl

Template authoring notes:
  - Put Jinja2 placeholders directly in your DOCX where the data should appear:
      {{ name }}, {{ professional_title }}, {{ email }}, etc.
  - For repeated sections (experiences, projects, education), use Jinja loops:
      {% for exp in experiences %} ... {% endfor %}
  - For optional fields, wrap with conditionals to avoid empty lines:
      {% if linkedin %}LinkedIn: {{ linkedin }}{% endif %}
"""
import json
import argparse
import sys
from pathlib import Path

try:
    from docxtpl import DocxTemplate
except Exception as e:
    print("Missing dependency 'docxtpl'. Install with: pip install docxtpl", file=sys.stderr)
    raise

def load_json(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)

def deep_merge(user_dict, default_dict):
    if isinstance(default_dict, dict):
        out = dict(default_dict)
        for k, v in user_dict.items():
            if k in out and isinstance(out[k], dict) and isinstance(v, dict):
                out[k] = deep_merge(v, out[k])
            else:
                out[k] = v
        return out
    return user_dict

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", "-t", type=Path, required=True, help="Path to DOCX template with Jinja placeholders")
    ap.add_argument("--json", "-j", type=Path, required=True, help="Path to cv_struct JSON")
    ap.add_argument("--out", "-o", type=Path, required=True, help="Output DOCX path")
    ap.add_argument("--pdf", action="store_true", help="Also export PDF with LibreOffice if available")
    args = ap.parse_args()

    # Load template and data
    tpl = DocxTemplate(str(args.template))
    data = load_json(args.json)

    # Minimal expected schema (extend as needed for your template)
    defaults = {
        "name": "",
        "professional_title": "",
        "email": "",
        "phone": "",
        "address": "",
        "linkedin": "",
        "github": "",
        "portfolio": "",
        "summary": "",
        "skills": {
            "technical": [],
            "methodologies": [],
            "languages": []
        },
        "education": [],
        "certifications": [],
        "experiences": [],
        "projects": [],
        "additional_experience": [],
        "awards": [],
        "soft_skills": [],
        "tools_and_technologies": [],
        "notes": ""
    }

    context = deep_merge(data, defaults)

    # Computed helpers (strings for simple one-liners if you prefer those in template)
    if isinstance(context.get("skills"), dict):
        tech = context["skills"].get("technical", [])
        meth = context["skills"].get("methodologies", [])
        langs = context["skills"].get("languages", [])
        context["technical_skills_str"] = ", ".join(tech) if isinstance(tech, list) else str(tech or "")
        context["methodologies_str"] = ", ".join(meth) if isinstance(meth, list) else str(meth or "")
        context["spoken_languages_str"] = ", ".join(langs) if isinstance(langs, list) else str(langs or "")

    # Render and write DOCX
    args.out.parent.mkdir(parents=True, exist_ok=True)
    tpl.render(context)
    tpl.save(str(args.out))

    # Optional: export PDF with LibreOffice
    if args.pdf:
        try:
            import subprocess, tempfile
            tmpdir = Path(tempfile.mkdtemp())
            docx_in = tmpdir / args.out.name
            docx_in.write_bytes(Path(args.out).read_bytes())
            subprocess.run(
                ["libreoffice", "--headless", "--convert-to", "pdf", str(docx_in), "--outdir", str(tmpdir)],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE
            )
            pdf_src = tmpdir / (args.out.stem + ".pdf")
            pdf_dst = args.out.with_suffix(".pdf")
            pdf_dst.write_bytes(pdf_src.read_bytes())
            print(f"PDF written to {pdf_dst}")
        except Exception as e:
            print("PDF conversion failed or LibreOffice not found. Skipping. Error:", e, file=sys.stderr)

if __name__ == "__main__":
    main()
