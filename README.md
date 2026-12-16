# The Playbook | Aaron Ray | CAP 931

Dex prepares a sales meeting brief from public pages selected by the rep. Run locally with Python 3.11 or newer on macOS. From this folder run:

    python3 -m unittest -v
    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt

Create a local .env containing OPENAI_API_KEY= followed by your own key. OPENAI_MODEL optionally overrides gpt-4.1-mini. Never commit credentials.

    python -m streamlit run app.py

For a full run enter the product and benefit, a company strategy page, a leadership page and a competing product page. Use trusted public HTML URLs only. Review details, build and download the report and log. The model receives page excerpts and seller inputs including uploaded content. Use nonconfidential material. Requests incur API fees.

## How it works

app.py manages input and downloads. product_reader.py reads TXT, PDF, Word and PowerPoint. web_reader.py fetches supplied pages without browser rendering. Dex.py uses prompts.py to run company, leadership and competitor research separately. Python checks exact excerpts, length and source IDs before passing accepted findings to synthesis. No competitor URL skips that call. Missing company evidence stops synthesis. Pasted evidence is labeled in the export. Quote matching cannot verify relevance or truth. Review names, sources and sales questions manually. Use browser print preview to check page length.

## Evidence for review

test_dex.py uses synthetic data and simulated calls. offline-tests.txt captures the development run. Repeat locally. For live evidence capture the retrieved pages, agent log, report, and terminal results. Check that the relevant names and roles appear together. Try specific static pages if a site blocks requests. This local prototype does not discover links or restrict requests to public networks. Do not host it publicly.

Run python compare.py with three readable URLs for a paid comparison (up to eight model calls before retries). It fetches once, then runs baseline and stricter research prompts against the same inputs. Compare baseline.md and strict.md and their JSON logs. Check each excerpt against its URL, count relevant findings and covered sections, review question quality, sum seconds and input/output tokens per configuration, and apply current model rates for estimated cost. A single pair is illustrative. Repeat to assess variability. Inspect logs for private data before sharing. Add reviewed evidence and the updated report to the repository and submit its URL directly in Canvas.
