from app.core.config import settings

print("ALLOWED_EMAIL_DOMAIN:", repr(settings.ALLOWED_EMAIL_DOMAIN))
print("MONGO_URI:", repr(settings.MONGO_URI))
print("MONGO_DB_NAME:", repr(settings.MONGO_DB_NAME))
print("SERPAPI_KEY set:", bool(settings.SERPAPI_KEY))
print("SCOPUS_API_KEY set:", bool(settings.SCOPUS_API_KEY))
print("WOS_API_KEY set:", bool(settings.WOS_API_KEY))