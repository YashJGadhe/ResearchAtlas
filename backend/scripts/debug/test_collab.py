from app.services.collaboration_service import analyze_collaboration

# Test 1 — External collaboration
affils_1 = [
    {"name": "Author A", "affiliation": "G.H. Raisoni College of Engineering, Nagpur"},
    {"name": "Author B", "affiliation": "IIT Bombay"},
]
print("Test 1 — External:")
print(analyze_collaboration(affils_1))
print()

# Test 2 — Internal only
affils_2 = [
    {"name": "Author A", "affiliation": "G.H. Raisoni College of Engineering, Nagpur"},
    {"name": "Author B", "affiliation": "G.H. Raisoni College of Engineering, Nagpur"},
]
print("Test 2 — Internal only:")
print(analyze_collaboration(affils_2))
print()

# Test 3 — Empty
print("Test 3 — Empty:")
print(analyze_collaboration([]))