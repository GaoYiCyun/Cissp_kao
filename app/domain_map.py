from __future__ import annotations

import re


DOMAINS = [
    {
        "slug": "security-and-risk-management",
        "name": "1. Security and Risk Management",
        "keywords": [
            "risk",
            "governance",
            "policy",
            "compliance",
            "regulation",
            "law",
            "ethic",
            "business continuity",
            "disaster recovery plan",
            "due diligence",
            "due care",
            "privacy",
            "awareness",
        ],
    },
    {
        "slug": "asset-security",
        "name": "2. Asset Security",
        "keywords": [
            "asset",
            "classification",
            "retention",
            "handling",
            "data owner",
            "data custodian",
            "media",
            "labeling",
            "destruction",
            "sanitization",
        ],
    },
    {
        "slug": "security-architecture-and-engineering",
        "name": "3. Security Architecture and Engineering",
        "keywords": [
            "architecture",
            "engineering",
            "kernel",
            "reference monitor",
            "trusted",
            "tcb",
            "crypt",
            "cipher",
            "hardware",
            "processor",
            "memory",
            "secure design",
            "assurance",
        ],
    },
    {
        "slug": "communication-and-network-security",
        "name": "4. Communication and Network Security",
        "keywords": [
            "network",
            "protocol",
            "routing",
            "switch",
            "router",
            "wireless",
            "wifi",
            "tcp",
            "udp",
            "dns",
            "firewall",
            "vpn",
            "osi",
        ],
    },
    {
        "slug": "identity-and-access-management",
        "name": "5. Identity and Access Management",
        "keywords": [
            "identity",
            "access control",
            "authentication",
            "authorization",
            "federation",
            "provisioning",
            "account",
            "sso",
            "password",
            "privilege",
            "role based",
            "abac",
            "rbac",
            "biometric",
        ],
    },
    {
        "slug": "security-assessment-and-testing",
        "name": "6. Security Assessment and Testing",
        "keywords": [
            "assessment",
            "test",
            "testing",
            "audit",
            "assurance",
            "review",
            "verification",
            "validation",
            "penetration",
            "vulnerability",
            "scan",
        ],
    },
    {
        "slug": "security-operations",
        "name": "7. Security Operations",
        "keywords": [
            "incident",
            "monitoring",
            "logging",
            "backup",
            "recovery",
            "forensic",
            "operations",
            "soc",
            "event",
            "containment",
            "restoration",
            "evidence",
        ],
    },
    {
        "slug": "software-development-security",
        "name": "8. Software Development Security",
        "keywords": [
            "software",
            "application",
            "code",
            "coding",
            "sdlc",
            "devsecops",
            "api",
            "database",
            "query",
            "sql injection",
            "source code",
            "repository",
        ],
    },
]

DOMAIN_NAME_BY_SLUG = {item["slug"]: item["name"] for item in DOMAINS}


def classify_term(term: str, definition: str) -> str:
    haystack = f"{term} {definition}".lower()
    haystack = re.sub(r"\s+", " ", haystack)
    scores: dict[str, int] = {}

    for domain in DOMAINS:
        score = 0
        for keyword in domain["keywords"]:
            if keyword in haystack:
                score += 3 if " " in keyword else 1
        if score:
            scores[domain["slug"]] = score

    if not scores:
        return "security-and-risk-management"
    return max(scores, key=scores.get)
