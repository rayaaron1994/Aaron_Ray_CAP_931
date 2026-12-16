import requests
from bs4 import BeautifulSoup


def read_company_page(url):
    """Read a public company page and keep the source with its text."""
    response = requests.get(url, timeout=15, headers={"User-Agent": "PlaybookResearch/1.0"})
    response.raise_for_status()

    soup = BeautifulSoup(response.content, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else "Untitled page"

    for element in soup.select("script, style, nav, header, footer"):
        element.decompose()

    page_body = soup.find("main") or soup.find("article") or soup.body
    if page_body is None:
        raise ValueError("The page did not contain a readable body.")

    paragraphs = []
    for paragraph in page_body.find_all(["p", "h1", "h2", "h3", "li", "tr"]):
        text = " ".join(paragraph.stripped_strings)
        if text:
            paragraphs.append(text)

    if not paragraphs:
        raise ValueError("The page loaded, but Dex couldn’t find any paragraphs.")

    return {
        "title": title,
        "url": response.url,
        "text": "\n\n".join(paragraphs),
    }


if __name__ == "__main__":
    try:
        source = read_company_page("https://corporate.walmart.com/about")
    except (requests.RequestException, ValueError) as error:
        print(f"Couldn’t read the company page: {error}")
    else:
        print(source["title"])
        print(source["url"])
        print()
        print(source["text"][:1200])