def clean(value):
    return " ".join(value.split()) if isinstance(value, str) else ""


def collect_sources(case):
    """Use only pages the app actually read for this submission."""
    sources = []
    for page in case.get("public_sources") or []:
        if not isinstance(page, dict):
            continue
        url = clean(page.get("url"))
        text = clean(page.get("text"))
        if url.startswith(("https://", "http://")) and text:
            sources.append({"url": url, "text": text[:16000]})
    return sources


def limited_report(flags):
    lines = [
        "## The Scouting Report",
        "Dex needs more evidence for this pitch.",
        "",
        *[f"- {flag}" for flag in flags],
        "",
        "**What would help**",
        "Add a readable company page about a project or priority relevant "
        "to your pitch.",
        "",
        "**Dex’s opening question**",
        "What would make this conversation useful for your team today?",
    ]
    return "\n".join(lines)


import json
import os
import time
from prompts import BASE, STRICT, ROLES, SYNTHESIS


def live_call(prompt, data):
    from dotenv import load_dotenv
    from openai import OpenAI
    from pathlib import Path
    load_dotenv(Path(__file__).with_name(".env"))
    if not os.getenv("OPENAI_API_KEY"):
        raise ValueError("Configure OPENAI_API_KEY in your local .env file.")
    result = OpenAI().chat.completions.create(
        model=os.getenv("OPENAI_MODEL") or "gpt-4.1-mini",
        messages=[{"role": "system", "content": prompt},
                  {"role": "user", "content": json.dumps(data)}],
        response_format={"type": "json_object"})
    output = json.loads(result.choices[0].message.content or "{}")
    if not isinstance(output, dict):
        raise ValueError("Unexpected model output. Please retry.")
    return output, result.usage.model_dump() if result.usage else {}


def validate(items, pages):
    accepted = []
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        n = item.get("source_id")
        quote = clean(item.get("excerpt"))

        # Extract a shorter exact passage before validation.
        import re
        if len(quote.split()) > 25:
            quote = re.split(
                r"\s+(?:X|Twitter|LinkedIn|Facebook|Share)\b",
                quote
            )[0]
            if len(quote.split()) > 25:
                quote = re.split(
                    r"(?<=[.!?])\s+(?=[A-Z])",
                    quote
                )[0]
        if type(n) is not int or n not in pages or not 1 <= len(quote.split()) <= 25:
            continue
        page = pages[n]
        if quote in page["text"] and quote not in [x["excerpt"] for x in accepted]:
            accepted.append(dict(citation=n, url=page["url"], excerpt=quote))
    return accepted[:2]


def generate_scouting_report(case, call=live_call, strict=True):
    sources = collect_sources(case)
    flags = list(case.get("issues", []))
    notes = dict(status="insufficient_evidence", findings=[], flags=flags, calls=[])
    if not sources:
        flags.append("No readable prospect page.")
        return notes, limited_report(flags)
    pages = {i: dict(p, role="Company") for i, p in enumerate(sources, 1)}
    for p in case.get("extra", []):
        pages[len(pages)+1] = dict(role=p["role"], url=p["url"], text=clean(p["text"])[:12000])

    def run(role, prompt, data):
        start = time.monotonic()
        output, usage = call(prompt, data)
        notes["calls"].append(dict(role=role, seconds=round(time.monotonic()-start, 3),
                                   usage=usage, prompt=prompt, output=output))
        return output

    groups = {}
    for role, task in ROLES.items():
        subset = {i:p for i,p in pages.items() if p["role"] == role or
                  (role == "Leadership" and p["role"] == "Company")}
        result = run(role, BASE + (STRICT if strict else "") + task,
                     dict(prospect=case.get("company_url"), pages=subset)) if subset else {}
        groups[role] = validate(result.get("findings"), subset)
        notes["findings"].extend(groups[role])
        if not groups[role]:
            flags.append(f"{role} — no verified excerpt.")
    notes["groups"] = groups
    if not groups["Company"]:
        return notes, limited_report(flags)
    product = clean(case.get("product_name"))
    benefit = clean(case.get("value_proposition"))
    sheet = clean(case.get("product_sheet"))
    draft = run("Synthesis", SYNTHESIS, dict(evidence=groups, seller=product,
                benefit=benefit, category=case.get("product_category"),
                meeting_input=case.get("target_customer"), sheet=sheet[:8000]))
    notes["sheet_match"] = draft.get("sheet_match") if sheet else "absent"
    if sheet and notes["sheet_match"] != "match":
        flags.append("Product sheet mismatch or uncertain match. Excluded from evidence.")
    notes["status"] = "partial" if flags else "ok"
    lines = ["## The Scouting Report", case.get("company_url") or sources[0]["url"],
             f"**Seller input** — {product} · {benefit}"]
    for role, facts in groups.items():
        if facts:
            lines.append("### " + role)
            for fact in facts:
                lines.append('“{}” [{}]'.format(fact["excerpt"], fact["citation"]))
    for key, title in [("fit","Opportunity to explore"), ("comparison","Competitive tradeoff"),
                       ("open_question","Opening question")]:
        if key == "comparison" and not groups["Competition"]:
            continue
        q = clean(draft.get(key))
        if q.endswith("?"):
            lines.extend(["### " + title, q])
    lines.extend(["### Research limits", *flags, "Only supplied pages reviewed. Questions are hypotheses.",
                  "### Sources"])
    for i in sorted({f["citation"] for f in notes["findings"]}):
        lines.append(f'[{i}] {pages[i]["url"]}')
    return notes, "\n\n".join(lines)
