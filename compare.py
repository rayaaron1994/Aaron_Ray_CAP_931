"""Run two paid prompt configurations against the exact same retrieved pages."""
import json
from Dex import generate_scouting_report
from web_reader import read_company_page

if __name__ == "__main__":
    url = input("Company page (full https URL): ").strip()
    case = dict(company_url=url, product_name=input("Product: "),
                value_proposition=input("Benefit: "),
                public_sources=[read_company_page(url)], extra=[])
    for role in ["Leadership", "Competition"]:
        address = input(role + " page (full https URL): ").strip()
        case["extra"].append(dict(read_company_page(address), role=role))
    for label in ["baseline", "strict"]:
        notes, report = generate_scouting_report(case, strict=label=="strict")
        with open(label+".json","w") as out:
            json.dump(notes,out,indent=2)
        with open(label+".md","w") as out:
            out.write(report)
        print(label, len(notes["findings"]), "accepted excerpts",
              sum(x["seconds"] for x in notes["calls"]), "seconds")
