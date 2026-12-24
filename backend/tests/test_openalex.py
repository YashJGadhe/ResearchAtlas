"""
Standalone test for the OpenAlex affiliation fetcher.
Run: python test_openalex.py
"""

import asyncio
import json

from app.services.fetchers import openalex


async def main():
    # The DOI from your screenshot
    doi = "10.54105/ijpmh.D1071.05040525"

    print(f"Fetching OpenAlex for: {doi}\n")
    result = await openalex.fetch_affiliations(doi)

    print(f"Status: {result['status']}")
    print(f"Error:  {result.get('error')}")
    print(f"Authors: {len(result['authors'])}\n")

    for a in result["authors"]:
        print(f"  • {a['name']}")
        print(f"      Affiliation : {a['affiliation'] or '(none)'}")
        print(f"      Institution : {a['institution'] or '(none)'}")
        print(f"      Country     : {a['country'] or '(none)'}")
        print(f"      ROR         : {a['ror'] or '(none)'}")
        print(f"      ORCID       : {a['orcid'] or '(none)'}")
        print()

    print("Full JSON:")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())