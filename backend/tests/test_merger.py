"""
Test the affiliation merger with real Crossref + OpenAlex data.
"""

import asyncio
import json

from app.services.fetchers import crossref, openalex
from app.services.affiliation_merger import merge_author_data


DOI = "10.54105/ijpmh.D1071.05040525"


async def main():
    print(f"Fetching both sources for: {DOI}\n")

    cr, oa = await asyncio.gather(
        crossref.fetch_affiliations(DOI),
        openalex.fetch_affiliations(DOI),
    )

    print(f"Crossref: {cr['status']} — {len(cr['authors'])} authors")
    print(f"OpenAlex: {oa['status']} — {len(oa['authors'])} authors\n")

    merged = merge_author_data(
        crossref_result=cr,
        openalex_result=oa,
    )

    print(f"Merged: {len(merged)} unique authors\n")
    print("=" * 70)

    for a in merged:
        print(f"\nAuthor: {a['name']}")
        print(f"  ORCID: {a.get('orcid') or '(none)'}")
        if not a['affiliations']:
            print(f"  Affiliation: (none)")
            continue
        for aff in a['affiliations']:
            print(f"  Affiliation: {aff['name'] or '(empty)'}")
            print(f"    Institution: {aff.get('institution') or '(none)'}")
            print(f"    Country:     {aff.get('country') or '(none)'}")
            print(f"    ROR:         {aff.get('ror') or '(none)'}")
            print(f"    Sources:     {aff['sources']}")
            print(f"    Per-source:")
            for src, val in aff['per_source'].items():
                print(f"      {src}: {val}")


if __name__ == "__main__":
    asyncio.run(main())