"""
Guess a research domain from a paper title.

Keyword-scoring approach:
    - Each domain has a list of keywords
    - A title is scored against every domain
    - The highest-scoring domain wins
    - No match → "Other"

This is intentionally simple and tunable. If you later get OpenAlex
concepts stored on the paper, replace `guess_domain()` with a lookup.
"""

import re

# ----------------------------------------------------------------------
# Domain → keyword list
# ----------------------------------------------------------------------
DOMAIN_KEYWORDS: dict[str, list[str]] = {
    "Artificial Intelligence": [
        "deep learning", "machine learning", "neural network", "neural networks",
        "cnn", "convolutional", "lstm", "transformer", "reinforcement learning",
        "gan", "generative adversarial", "computer vision", "object detection",
        "image classification", "feature extraction", "artificial intelligence",
        "ai model", "ai-based", "federated learning",
    ],
    "Natural Language Processing": [
        "nlp", "natural language", "text classification", "sentiment analysis",
        "language model", "bert", "gpt", "speech recognition", "chatbot",
        "machine translation", "text mining", "question answering",
        "named entity", "topic modeling", "word embedding", "speech",
        "asr", "text-to-speech", "language processing",
    ],
    "Cyber Security": [
        "security", "encryption", "cryptography", "blockchain", "intrusion detection",
        "malware", "authentication", "privacy", "forensics", "phishing",
        "ransomware", "vulnerability", "zero trust", "cyber", "cybersecurity",
        "secure", "attack detection", "threat detection",
    ],
    "Internet of Things (IoT)": [
        "iot", "internet of things", "sensor network", "smart city", "smart home",
        "rfid", "embedded system", "edge computing", "mqtt", "wireless sensor",
        "smart grid", "smart agriculture", "industrial iot", "iiot",
    ],
    "Data Science & Analytics": [
        "data mining", "big data", "analytics", "clustering", "classification",
        "regression", "prediction", "recommendation system", "knowledge discovery",
        "data warehouse", "business intelligence", "predictive model",
        "data analysis", "statistical", "dataset", "feature selection",
    ],
    "Image & Signal Processing": [
        "image processing", "image segmentation", "signal processing",
        "hyperspectral", "remote sensing", "medical imaging", "eeg", "ecg",
        "speech processing", "audio processing", "video processing",
        "image enhancement", "segmentation", "image analysis",
        "digital signal", "filter design", "wavelet",
    ],
    "Healthcare & Bioinformatics": [
        "healthcare", "medical", "clinical", "cancer", "covid", "disease",
        "diagnosis", "patient", "biomedical", "drug discovery", "genomics",
        "bioinformatics", "health monitoring", "tumor", "cataract",
        "diabetes", "cardiac", "cervical", "brain", "mri",
        "e-health", "telemedicine", "epidemic",
    ],
    "Wireless & Networking": [
        "wireless", "5g", "6g", "lte", "network", "routing", "mimo", "ofdm",
        "cognitive radio", "vehicular network", "mobile ad hoc", "vanet",
        "communication system", "antenna", "spectrum", "protocol",
        "wifi", "bluetooth", "zigbee", "lora",
    ],
    "Sustainable Energy & Environment": [
        "renewable energy", "solar", "wind energy", "battery", "smart grid",
        "energy harvesting", "sustainability", "climate", "carbon",
        "power system", "electric vehicle", "green energy", "photovoltaic",
        "energy management", "environmental", "pollution", "water treatment",
    ],
    "Agriculture & Food Technology": [
        "agriculture", "crop", "farming", "yield prediction", "soil",
        "irrigation", "precision agriculture", "plant disease", "food",
        "harvesting", "agro", "agri", "horticulture", "livestock",
    ],
    "Robotics & Automation": [
        "robot", "robotic", "automation", "drone", "uav", "autonomous",
        "control system", "manipulator", "slam", "path planning",
        "self-driving", "unmanned aerial", "mechatronics",
    ],
    "Software Engineering & Systems": [
        "software engineering", "software testing", "code", "devops",
        "cloud computing", "distributed system", "microservice", "agile",
        "requirements engineering", "refactoring", "software development",
        "quality assurance", "version control", "containerization",
    ],
}

DEFAULT_DOMAIN = "Other"


def _normalize(text: str) -> str:
    """Lowercase and strip punctuation to a space-separated token stream."""
    if not text:
        return ""
    t = text.lower()
    t = re.sub(r"[^a-z0-9 ]", " ", t)
    t = re.sub(r"\s+", " ", t)
    return t.strip()


def guess_domain(title: str | None) -> str:
    """
    Return the best-guess domain for a paper title.

    Scoring:
        - +1 per keyword substring hit
        - Highest score wins
        - Ties broken alphabetically
        - No hits → "Other"
    """
    if not title:
        return DEFAULT_DOMAIN

    t = _normalize(title)
    if not t:
        return DEFAULT_DOMAIN

    scores: dict[str, int] = {}
    for domain, keywords in DOMAIN_KEYWORDS.items():
        hits = 0
        for kw in keywords:
            if kw in t:
                hits += 1
        if hits:
            scores[domain] = hits

    if not scores:
        return DEFAULT_DOMAIN

    # Highest score, ties alphabetical
    return max(scores.items(), key=lambda kv: (kv[1], -ord(kv[0][0])))[0]


# ----------------------------------------------------------------------
# Quick self-test (python -m app.utils.domain_classifier)
# ----------------------------------------------------------------------
if __name__ == "__main__":
    samples = [
        "Multilingual Profanity Detection in Video Content Using Contextual Deep Learning and ASR Techniques",
        "AI Integration in Agriculture Tools, Software, and Frameworks for Sustainable Farming",
        "Intelligent cervical cancer detection using deep learning",
        "Cataract Detection using CNN",
        "A systematic review on hyperspectral imaging technology with machine and deep learning",
        "Blockchain-based secure IoT framework for smart cities",
        "Speech emotion recognition using LSTM",
        "A Novel Approach to X",
    ]
    for s in samples:
        print(f"{guess_domain(s):<35} ← {s[:70]}")