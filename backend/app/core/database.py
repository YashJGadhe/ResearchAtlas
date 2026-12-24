"""
MongoDB connection using Motor (async driver).

Exposes:
    - `client` : AsyncIOMotorClient
    - `db`     : AsyncIOMotorDatabase
    - `connect_to_mongo()` / `close_mongo_connection()`
    - `get_collection(name)` helper
"""

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo.errors import OperationFailure

from app.core.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

_client: AsyncIOMotorClient | None = None
_db: AsyncIOMotorDatabase | None = None


# ----------------------------------------------------------------------
# Lifecycle
# ----------------------------------------------------------------------
async def connect_to_mongo() -> None:
    """Initialize the MongoDB client and verify connection."""
    global _client, _db
    try:
        _client = AsyncIOMotorClient(
            settings.MONGO_URI,
            serverSelectionTimeoutMS=5000,
            uuidRepresentation="standard",
        )
        _db = _client[settings.MONGO_DB_NAME]

        # Ping to verify
        await _client.admin.command("ping")
        logger.info(f"✅ Connected to MongoDB: {settings.MONGO_DB_NAME}")

        await _ensure_indexes()
    except Exception as e:
        logger.error(f"❌ MongoDB connection failed: {e}")
        raise


async def close_mongo_connection() -> None:
    """Gracefully close MongoDB connection on shutdown."""
    global _client
    if _client:
        _client.close()
        logger.info("🔌 MongoDB connection closed.")


# ----------------------------------------------------------------------
# Accessors
# ----------------------------------------------------------------------
def get_db() -> AsyncIOMotorDatabase:
    """Return the database instance. Raises if not connected."""
    if _db is None:
        raise RuntimeError("MongoDB is not initialized. Call connect_to_mongo() first.")
    return _db


def get_collection(name: str):
    """Shortcut to fetch a collection by name."""
    return get_db()[name]


# ----------------------------------------------------------------------
# Index management
#
# Behavior:
#   - For each (collection, keys, kwargs) below, we check whether an
#     index already exists on the same keys. If yes, we SKIP creating
#     it — this prevents "IndexKeySpecsConflict" errors on restart.
#   - If no index exists on those keys, we create it with the requested
#     spec.
#   - Uses `partialFilterExpression` for email so nulls/missing values
#     are not indexed (stricter than `sparse` and works for `null`).
# ----------------------------------------------------------------------
INDEX_SPECS = [
    # ================================================================
    # users
    # ================================================================
    {
        "collection": "users",
        "keys": [("email", 1)],
        "options": {"unique": True, "name": "users_email_unique"},
    },
    {
        "collection": "users",
        "keys": [("is_service_account", 1)],
        "options": {"name": "users_service_account", "sparse": True},
    },
    {
        "collection": "users",
        "keys": [("atlas_id", 1)],
        "options": {
            "unique": True,
            "sparse": True,
            "name": "users_atlas_id_unique",
        },
    },
    {
        "collection": "users",
        "keys": [("faculty_id", 1)],
        "options": {"name": "users_faculty_id", "sparse": True},
    },

    # ================================================================
    # faculty
    # ================================================================
    {
        "collection": "faculty",
        "keys": [("email", 1)],
        "options": {
            "unique": True,
            "name": "faculty_email_unique_if_string",
            # Only enforce uniqueness when email is a real string
            "partialFilterExpression": {"email": {"$type": "string"}},
        },
    },
    {
        "collection": "faculty",
        "keys": [("name", 1)],
        "options": {"unique": True, "name": "faculty_name_unique"},
    },

    # ================================================================
    # faculty_metrics
    # ================================================================
    {
        "collection": "faculty_metrics",
        "keys": [("faculty_id", 1)],
        "options": {"unique": True, "name": "faculty_metrics_faculty_id_unique"},
    },

    # ================================================================
    # faculty_metrics_history
    # ================================================================
    {
        "collection": "faculty_metrics_history",
        "keys": [("faculty_id", 1), ("fetched_at", -1)],
        "options": {"name": "history_faculty_fetched"},
    },

    # ================================================================
    # publications
    # ================================================================
    {
        "collection": "publications",
        "keys": [("faculty_id", 1), ("year", -1)],
        "options": {"name": "publications_faculty_year"},
    },
    {
        "collection": "publications",
        "keys": [("faculty_id", 1), ("doi", 1)],
        "options": {"name": "publications_faculty_doi", "sparse": True},
    },
    {
        "collection": "publications",
        "keys": [("faculty_id", 1), ("normalized_doi", 1)],
        "options": {"name": "publications_faculty_normdoi", "sparse": True},
    },
    {
        "collection": "publications",
        "keys": [("faculty_id", 1), ("normalized_title", 1), ("year", 1)],
        "options": {"name": "publications_faculty_normtitle_year"},
    },
    {
        "collection": "publications",
        "keys": [("faculty_id", 1), ("quartile", 1)],
        "options": {"name": "publications_faculty_quartile"},
    },

    # ================================================================
    # sjr_journals (SCImago quartiles)
    # ================================================================
    {
        "collection": "sjr_journals",
        "keys": [("title_normalized", 1), ("year", 1)],
        "options": {"name": "sjr_title_year"},
    },
    {
        "collection": "sjr_journals",
        "keys": [("issn", 1)],
        "options": {"name": "sjr_issn"},
    },

    # ================================================================
    # pending_registrations (faculty module)
    # ================================================================
    {
        "collection": "pending_registrations",
        "keys": [("email", 1)],
        "options": {"unique": True, "name": "pending_email_unique"},
    },
    {
        "collection": "pending_registrations",
        "keys": [("status", 1), ("created_at", -1)],
        "options": {"name": "pending_status_created"},
    },
]


async def _ensure_indexes() -> None:
    """
    Idempotently ensure all required indexes exist.

    Safe on:
        - First run (creates all indexes)
        - Restart (skips existing ones)
        - Schema drift (logs and continues — never crashes the app)
    """
    db = get_db()

    for spec in INDEX_SPECS:
        coll_name = spec["collection"]
        keys = spec["keys"]
        options = spec["options"]

        try:
            existing = await db[coll_name].index_information()

            key_names = [k for k, _ in keys]
            key_directions = [d for _, d in keys]

            conflict = _find_index_on_same_keys(existing, key_names, key_directions)

            if conflict is not None:
                logger.debug(
                    f"ℹ️  Index on {coll_name}.{key_names} already exists "
                    f"(name='{conflict}') — skipping."
                )
                continue

            await db[coll_name].create_index(keys, **options)
            logger.info(f"➕ Created index '{options.get('name')}' on {coll_name}")

        except OperationFailure as e:
            # Schema drift: same name, different spec. Log and continue.
            logger.warning(
                f"⚠️  Could not create index on {coll_name}.{keys}: {e}"
            )
        except Exception as e:
            logger.warning(
                f"⚠️  Unexpected error ensuring index on {coll_name}.{keys}: {e}"
            )

    logger.info("📇 MongoDB indexes ensured.")


def _find_index_on_same_keys(
    existing_indexes: dict,
    key_names: list[str],
    key_directions: list[int],
) -> str | None:
    """
    Return the name of an existing index whose key names+directions
    match, or None if no match. Used to avoid duplicate index creation.
    """
    for name, info in existing_indexes.items():
        if name == "_id_":
            continue

        existing_keys = info.get("key", [])
        existing_names = [k for k, _ in existing_keys]
        existing_dirs = [d for _, d in existing_keys]

        if existing_names == key_names and existing_dirs == key_directions:
            return name

    return None