import asyncio
import json
from app.services.fetchers import orcid


async def main():
    # Dr. Shruti Thakur's ORCID
    orcid_id = "0000-0002-0619-8500"

    result = await orcid.fetch_papers(orcid_id)

    print(f"\nStatus: {result['status']}")
    print(f"Error: {result.get('error')}")
    print(f"Items: {len(result['items'])}\n")

    for i, item in enumerate(result["items"][:3], 1):
        print(f"--- Paper {i} ---")
        print(f"  Title:       {item['title']}")
        print(f"  Year:        {item['year']}")
        print(f"  Date:        {item['date']}")
        print(f"  Type:        {item['work_type']}")
        print(f"  Journal:     {item['journal']}")
        print(f"  Authors:     {', '.join(item['authors'][:5])}{'...' if len(item['authors']) > 5 else ''}")
        print(f"  DOI:         {item['doi']}")
        print(f"  Source URL:  {item['source_url']}")
        print()

    # Full first item for reference
    if result["items"]:
        print("Full first item (truncated raw):")
        first = dict(result["items"][0])
        first["raw"] = "<omitted>"
        print(json.dumps(first, indent=2, default=str))


if __name__ == "__main__":
    asyncio.run(main())