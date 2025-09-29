import sys, zipfile, re, io, os

docx = sys.argv[1] if len(sys.argv) > 1 else "/data/templates/template_cv_decskill_v.docx"
with zipfile.ZipFile(docx) as z:
    paths = [p for p in z.namelist() if p.startswith("word/") and p.endswith(".xml")]
    bad = []
    for p in paths:
        xml = z.read(p).decode("utf-8", errors="ignore")
        # détecte si un tag Jinja s’ouvre dans un <w:t> et se ferme dans un autre (<w:t>…</w:t>)
        ts = list(re.finditer(r"<w:t[^>]*>(.*?)</w:t>", xml, flags=re.S))
        open_tag = None
        for i, m in enumerate(ts):
            text = m.group(1)
            if open_tag:
                # attend fermeture correspondante
                if open_tag == "{{" and "}}" in text:
                    open_tag = None
                elif open_tag == "{%" and "%}" in text:
                    open_tag = None
                else:
                    bad.append((p, i, (text[:80]+"...")))
                    continue
            # nouveau tag ouvrant sans fermeture dans le même <w:t>
            if "{{" in text and "}}" not in text:
                open_tag = "{{"
            elif "{%" in text and "%}" not in text:
                open_tag = "{%"
        # Vérifie restes handlebars
        if "{{#each" in xml or "{{/each}}" in xml:
            bad.append((p, -1, "Found Handlebars {{#each}}/{{/each}}"))
    if not bad:
        print("OK: no split Jinja tags detected (high-level check).")
    else:
        print("SUSPECT TAG SPLITS / MIXED SYNTAX:")
        for p,i,s in bad:
            print(f"- {p} : <w:t> index {i} => {s}")
        print("\nFix in Word: retype each Jinja tag so the whole tag stays in ONE run/paragraph (no line breaks/columns inside).")
