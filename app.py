from urllib.parse import urlsplit

import streamlit as st
from openai import APIError
from requests.exceptions import RequestException

from Dex import generate_scouting_report
from product_reader import read_product_file
from web_reader import read_company_page


st.set_page_config(
    page_title="The Playbook",
    page_icon="📋",
    layout="centered",
)


def clean_website(value):
    """Check a website address and add https:// when needed."""
    address = value.strip()

    if not address or any(char.isspace() for char in address):
        return None

    if "://" not in address:
        address = "https://" + address

    try:
        parts = urlsplit(address)
        host = parts.hostname or ""
        port = parts.port
    except ValueError:
        return None

    if parts.scheme not in ("http", "https"):
        return None

    if parts.username is not None or port == 0:
        return None

    labels = host.rstrip(".").split(".")
    if len(labels) < 2:
        return None

    for label in labels:
        if not label or label.startswith("-") or label.endswith("-"):
            return None
        if not label.replace("-", "").isalnum():
            return None

    return address


def clear_report():
    st.session_state.pop("dex_result", None)


st.title("The Playbook")
st.write("Hey, I’m Dex. Who are we pitching?")
st.caption("Tell me what you’re selling and who you’re meeting with.")

st.divider()
st.subheader("Set up your scouting report")

with st.form("sales_form"):
    product_name = st.text_input(
        "What are you selling?",
        placeholder="Product or service name",
    )
    company_url = st.text_input(
        "What’s the website of the company you’re pitching?",
        placeholder="company.com",
    )
    product_category = st.text_input(
        "What kind of product is it?",
        placeholder="A few words is fine, like inventory software",
    )
    value_proposition = st.text_area(
        "What problem does it solve for the buyer?",
        placeholder="It helps store managers spot low inventory before shelves go empty.",
    )
    leadership = st.text_input("Leadership page URL (optional)")
    competitors = st.text_area(
        "What else might the buyer consider?",
        help="Enter one competitor website per line.",
        placeholder="competitor-one.com\ncompetitor-two.com",
    )
    target_customer = st.text_input(
        "Who are you hoping to meet with?",
        placeholder="Their name, or their role if you’re still figuring that out",
    )
    uploaded_file = st.file_uploader(
        "Got a product sheet or slide deck? (optional)",
        type=["pdf", "txt", "docx", "pptx"],
    )
    submitted = st.form_submit_button("Review my details")


if submitted:
    # Start each review fresh so an old quote cannot follow a new prospect.
    clear_report()
    st.session_state.pop("dex_inputs", None)
    st.session_state.pop("dex_review", None)
    st.session_state.pop("pasted_company_text", None)

    errors = []
    company_website = clean_website(company_url)
    competitor_websites = []

    if not product_name.strip():
        errors.append("Add the name of the product or service you’re selling.")

    if not company_website:
        errors.append("Enter a company website, like company.com.")

    for number, line in enumerate(competitors.splitlines(), start=1):
        if not line.strip():
            continue

        website = clean_website(line)
        if website:
            competitor_websites.append(website)
        else:
            errors.append(
                f"Check the competitor website on line {number}. "
                "Enter one website per line, like competitor.com."
            )

    if leadership.strip() and not clean_website(leadership):
        errors.append("Check the leadership URL.")
    if len(competitor_websites) > 3:
        errors.append("Use up to three competitor URLs.")
    if errors:
        for message in errors:
            st.error(message)
        st.stop()

    product_text = ""
    file_message = ""
    if uploaded_file is not None:
        try:
            uploaded_file.seek(0)
            product_text = (read_product_file(uploaded_file) or "").strip()
        except Exception:
            file_message = (
                "Dex couldn’t read this file. Try a UTF-8 text file, "
                "a text-based PDF, a Word document, or a PowerPoint deck."
            )
        else:
            if not product_text:
                file_message = (
                    "Dex couldn’t find readable text in this file. "
                    "If it’s a scan, try a version with selectable text."
                )

    public_sources = []
    try:
        with st.spinner("Dex is reading the company page..."):
            page = read_company_page(company_website)
    except (RequestException, ValueError):
        page = None

    if page and (page.get("text") or "").strip():
        public_sources.append({
            "title": page.get("title") or "Company page",
            "url": page.get("url") or company_website,
            "text": page["text"].strip()[:12000],
        })

    extra = []
    issues = []
    for role, address in [("Leadership", clean_website(leadership) if leadership.strip() else None)] + [("Competition", u) for u in competitor_websites]:
        if address:
            try:
                extra.append(dict(read_company_page(address), role=role))
            except (RequestException, ValueError) as exc:
                issues.append(f"{role} page unavailable ({type(exc).__name__}) {address}")
    st.session_state["dex_inputs"] = {
        "product_name": product_name.strip(),
        "product_category": product_category.strip(),
        "value_proposition": value_proposition.strip(),
        "target_customer": target_customer.strip(),
        "company_url": company_website,
        "competitor_urls": competitor_websites,
        "product_sheet": product_text[:8000],
        "public_sources": public_sources,
        "extra": extra, "issues": issues,
    }
    st.session_state["dex_review"] = {
        "file_name": uploaded_file.name if uploaded_file is not None else "",
        "file_message": file_message,
    }


inputs = st.session_state.get("dex_inputs")
if inputs is None:
    st.stop()

review = st.session_state.get("dex_review", {})
for issue in inputs["issues"]:
    st.warning(issue)
for page in inputs["extra"]:
    st.write(page["role"], page["url"])
st.subheader("Your scouting setup")
st.write("**What you’re selling:**", inputs["product_name"])
st.write("**Company you’re pitching:**", inputs["company_url"])
st.write("**Product category:**", inputs["product_category"] or "Not provided")
st.write("**Problem it solves:**", inputs["value_proposition"] or "Not provided")
st.write("**Who you’re meeting:**", inputs["target_customer"] or "Not provided")

st.markdown("**Competitor websites**")
if inputs["competitor_urls"]:
    for website in inputs["competitor_urls"]:
        st.write(website)
else:
    st.write("None entered")

if review.get("file_name"):
    st.write("**Product sheet:**", review["file_name"])
    if review.get("file_message"):
        st.warning(review["file_message"])
    elif inputs["product_sheet"]:
        with st.expander("See what Dex could read", expanded=True):
            st.text(inputs["product_sheet"][:2000])
            if len(inputs["product_sheet"]) > 2000:
                st.caption("Showing the first 2,000 characters.")

st.subheader("What Dex found on the company website")

pasted_text = ""
if inputs["public_sources"]:
    source = inputs["public_sources"][0]
    st.write("**Page title:**", source["title"])
    st.write("**Source:**", source["url"])
    with st.expander("Read the source excerpt", expanded=True):
        st.text(source["text"][:1200])
else:
    st.warning("Dex couldn’t read this company page.")
    pasted_text = st.text_area(
        "Paste text from the company page (optional)",
        key="pasted_company_text",
        max_chars=12000,
        height=150,
        placeholder="Paste a paragraph about a project, goal, or funding priority.",
        help=(
            "Copy the passage from the company URL shown above. "
            "Dex checks its quotes against the text you supply."
        ),
        on_change=clear_report,
    ).strip()

if st.button("Build my scouting report", type="primary"):
    clear_report()
    case = dict(inputs)

    if pasted_text:
        case["public_sources"] = [{
            "title": "Company page excerpt",
            "url": inputs["company_url"],
            "text": pasted_text,
        }]

    try:
        with st.spinner("Dex is reviewing the evidence and writing your report..."):
            notes, report = generate_scouting_report(case)
    except APIError as error:
        st.error(f"Dex couldn’t complete the API request: {type(error).__name__}.")
    except ValueError as error:
        st.error(str(error))
    else:
        if pasted_text:
            notes["source_method"] = "Pasted by the rep"
            notes["rep_supplied_source_url"] = inputs["company_url"]
            report += (
                "\n\n**Source note**  \n"
                "Pasted by the rep. Dex checked quotes against the supplied passage. "
                "The rep provided the page URL."
            )
        elif case["public_sources"]:
            notes["source_method"] = "Read from the company website"

        st.session_state["dex_result"] = (notes, report)

if "dex_result" in st.session_state:
    notes, report = st.session_state["dex_result"]
    st.markdown(report)
    import json
    st.download_button("Download agent log", json.dumps(notes, indent=2), "agents.json")

    with st.expander("See Dex’s research notes"):
        st.json(notes)

    st.download_button(
        "Download scouting report",
        data=report,
        file_name="scouting-report.md",
        mime="text/markdown",
    )