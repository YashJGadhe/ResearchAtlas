"""
Set the correct designation for specific faculty.

Run from backend/:
    python -m app.scripts.set_faculty_designations --dry-run
    python -m app.scripts.set_faculty_designations --apply
"""

import argparse
import asyncio
import sys

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings


# Map: faculty name (substring match) → new designation
DESIGNATIONS = {
    "Mangala Madankar": "HOD",
    "Prasad Lokulwar": "Professor",
    "Sarika Khandelwal": "Associate Professor",
    "Sonia Bajaj": "Associate Professor",
    # Everyone else → Assistant Professor (set in a bulk step below)
}

DEFAULT_FOR_REST = "Assistant Professor"


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true",
                        help="Write changes (default: dry-run).")
    args = parser.parse_args()

    client = AsyncIOMotorClient(settings.MONGO_URI)
    db = client[settings.MONGO_DB_NAME]

    faculty = await db.faculty.find({"deleted_at": None}).sort("name", 1).to_list(None)
    print(f"{'APPLYING' if args.apply else 'DRY RUN'} — {len(faculty)} faculty\n")

    for f in faculty:
        name = f.get("name", "")
        current = f.get("designation") or "(none)"

        # Check if the name matches a specific override
        new = None
        for key, value in DESIGNATIONS.items():
            if key.lower() in name.lower():
                new = value
                break

        # Otherwise, if no designation set, use the default
        if new is None:
            new = DEFAULT_FOR_REST

        marker = "→" if current != new else "="
        print(f"  {name:<40} {current:<25} {marker} {new}")

        if args.apply and current != new:
            await db.faculty.update_one(
                {"_id": f["_id"]},
                {"$set": {"designation": new}},
            )

    if not args.apply:
        print("\n⚠️  DRY RUN — no changes written.")
        print("   Re-run with --apply to update the DB.")
    else:
        print("\n✅ Done.")

    client.close()


if __name__ == "__main__":
    asyncio.run(main())