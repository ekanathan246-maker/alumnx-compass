"""Deterministic requirement coverage. No LLM can create or alter a job URL."""

import re
from urllib.parse import parse_qsl, urlsplit

SKILLS = {
    s: [s]
    for s in "Python Java JavaScript TypeScript React Angular Vue Next.js Node.js FastAPI Flask Django PostgreSQL SQLite MySQL MongoDB Redis Docker Kubernetes AWS Azure GCP Git TensorFlow PyTorch Pandas NumPy Excel NLP RAG LangChain LangGraph C++ C# Linux SQL Spark Hadoop Tableau Airflow Kafka PowerShell Scala Figma GraphQL LlamaIndex Streamlit Supabase Gemini OpenAI MCP HuggingFace".split()
    + [
        "machine learning",
        "data science",
        "Power BI",
        "deep learning",
        "computer vision",
        "data analysis",
        "REST API",
        "scikit-learn",
        "vector databases",
        "prompt engineering",
        "LLM",
        "GenAI",
        "CI/CD",
        "Spring Boot",
    ]
}
for key, aliases in {
    "JavaScript": ["JS"],
    "TypeScript": ["TS"],
    "React": ["React.js", "ReactJS"],
    "Node.js": ["NodeJS", "Node JS"],
    "PostgreSQL": ["Postgres"],
    "Kubernetes": ["K8s"],
    "AWS": ["Amazon Web Services"],
    "GCP": ["Google Cloud"],
    "machine learning": ["ML"],
    "GenAI": ["generative AI"],
    "LLM": ["large language models", "LLMs"],
    "NLP": ["natural language processing"],
    "RAG": ["retrieval augmented generation", "retrieval-augmented generation"],
    "scikit-learn": ["sklearn"],
    "Power BI": ["PowerBI"],
    "HuggingFace": ["Hugging Face"],
    "Next.js": ["NextJS", "Next JS"],
    "FastAPI": ["Fast API"],
    "LangChain": ["Lang Chain"],
    "LangGraph": ["Lang Graph"],
    "CI/CD": ["CICD", "CI-CD"],
    "vector databases": ["vector database", "vector DB", "vector DBs"],
    "REST API": ["REST APIs", "RESTful APIs", "RESTful API"],
    "data analysis": ["data analytics"],
    "pytest": [], "HTML": ["HTML5"], "CSS": ["CSS3"], "Tailwind CSS": ["Tailwind"],
    "Statistics": [], "Golang": [], "DAX": [], "dbt": [],
    "OpenCV": [], "n8n": [], "Google ADK": [], "Agentic AI": [],
}.items():
    SKILLS.setdefault(key, [key]).extend(aliases)


def contains(text, word):
    return bool(
        word.strip()
        and re.search(r"(?<!\w)" + re.escape(word.strip()) + r"(?!\w)", text, re.I)
    )


def skills(text):
    return [
        key for key, names in SKILLS.items() if any(contains(text, n) for n in names)
    ]


def clean(text):
    text = re.sub(
        r"\S+@\S+|(?:https?://|www\.|linkedin\.com/|github\.com/)\S+|(?<!\w)\+?\d(?:[\s().-]*\d){8,}(?!\w)",
        " ",
        text,
        flags=re.I,
    )
    return " ".join(text.split())


def years(text):
    match = re.search(
        r"\b(\d{1,2}(?:\.\d+)?)\s*\+?\s*(?:[-–to]+\s*\d+\+?\s*)?(?:years?|yrs?)\b",
        text,
        re.I,
    )
    if match:
        return float(match[1])
    if re.search(r"\bfreshers?\b|no experience required", text, re.I):
        return 0
    return None


def strings(value):
    if isinstance(value, str):
        value = re.split("[,;|\n]", value)
    if not isinstance(value, list):
        return []
    return list(
        dict.fromkeys(v.strip() for v in value if isinstance(v, str) and v.strip())
    )[:50]


def first(row, *keys):
    return next(
        (
            row[k].strip()
            for k in keys
            if isinstance(row.get(k), str) and row[k].strip()
        ),
        "",
    )



# Treat an explicit alternative as one requirement. Never split CI/CD or AI/ML.
ALIASES = {alias.casefold():name for name,values in SKILLS.items() for alias in values}


def alternatives(need):
    parts = re.split(r"\s+or\s+|\s*/\s*", need, flags=re.I)
    if len(parts)>1 and all(p.casefold() in ALIASES for p in parts):
        return parts
    return [need]


def proof(need, lookup):
    for line, known in lookup:
        for choice in alternatives(need):
            key = ALIASES.get(choice.casefold())
            if (key and key in known) or (not key and contains(line, choice)):
                return line
    return None


def evidence_lines(profile):
    # Prefer examples of actual implementation to a skills list.
    return [(line,set(skills(line))) for field in ("projects","experience","skills","education")
            for line in profile.get(field,[]) if line.strip()]


def score(row, profile, lookup=None):
    desc = first(
        row,
        "description",
        "job_description",
        "jobDescription",
        "summary",
        "requirements",
    )
    req = strings(
        row.get("required_skills")
        or row.get("skills")
        or row.get("requiredSkills")
        or row.get("skills_required")
    )
    explicit = bool(req)
    if not req:
        req = skills(desc)
    evidence = []
    missing = []
    groups = {}

    def add(group, weight, items):
        if not items:
            return
        matched = 0
        for need, line in items:
            if line:
                evidence.append(
                    dict(group=group, requirement=need, evidence=line[:240])
                )
                matched += 1
            else:
                missing.append(need)
        groups[group] = dict(weight=weight, matched=matched, listed=len(items))

    if lookup is None:
        lookup = evidence_lines(profile)
    items = [(need, proof(need,lookup)) for need in req]
    add("skills", 40, items)
    exp = first(
        row,
        "required_experience",
        "experience",
        "experience_required",
        "experienceRequired",
    )
    minimum = years(exp or desc)
    for key in (
        "min_experience",
        "minExperience",
        "experience_min",
        "min_years_experience",
    ):
        if re.fullmatch(r"\d{1,2}(\.\d+)?", str(row.get(key))):
            minimum = float(row[key])
            break
    actual = profile.get("years_experience")
    if actual is None:
        actual = max(
            (y for s in profile.get("experience", []) if (y := years(s)) is not None),
            default=None,
        )
    if minimum is not None and minimum > 0:
        add(
            "experience",
            30,
            [
                (
                    f"{minimum:g}+ years",
                    f"{actual:g} years reported"
                    if actual is not None and actual >= minimum
                    else None,
                )
            ],
        )
    elif minimum is None and exp:
        add(
            "experience",
            30,
            [
                (
                    exp,
                    next(
                        (s for s in profile.get("experience", []) if contains(s, exp)),
                        None,
                    ),
                )
            ],
        )
    for group, w in [("projects", 20), ("education", 10)]:
        needs = strings(row.get("required_" + group) or row.get(group))
        add(
            group,
            w,
            [
                (n, next((s for s in profile.get(group, []) if contains(s, n)), None))
                for n in needs
            ],
        )
    total = sum(g["weight"] for g in groups.values())
    coverage = (
        round(
            100
            * sum(g["weight"] * g["matched"] / g["listed"] for g in groups.values())
            / total
        )
        if total and set(groups) != {"experience"} and (lookup or actual is not None)
        else None
    )
    return dict(
        coverage=coverage,
        matched=[e["requirement"] for e in evidence],
        unverified=missing,
        evidence=evidence,
        breakdown=groups,
        skill_source="listed"
        if explicit
        else "description mentions"
        if req
        else "unknown",
        experience_gap=minimum - actual
        if minimum is not None and actual is not None and minimum > actual
        else None,
    )



# Role signals affect ordering only. They never satisfy a listed requirement.
FAMILIES = [
    ({"React","JavaScript","Next.js","TypeScript","HTML","CSS","Angular","Vue"},
     r"front[ -]?end|web (?:app|developer)|react|full[ -]?stack|ui engineer"),
    ({"Tableau","Power BI","Pandas","Excel","DAX","data analysis","dbt"},
     r"data (?:scientist|analyst|engineer|science)|analytics|business intelligence|bi analyst"),
    ({"RAG","LangChain","LangGraph","LLM","GenAI","machine learning","PyTorch","Agentic AI"},
     r"\b(?:ai|ml|genai|llm|rag)\b|agentic|machine learning"),
    ({"Django","FastAPI","Flask","Node.js","Spring Boot","PostgreSQL","REST API"},
     r"back[ -]?end|api engineer|platform engineer"),
]


def prioritize(card, profile, known):
    title = card["title"]
    fit = max((len(known & family) for family,pattern in FAMILIES
               if re.search(pattern,title,re.I)),default=0)
    years_reported = profile.get("years_experience")
    junior = years_reported is not None and years_reported < 3
    conflict = junior and bool(re.search(r"\b(senior|sr|lead|principal|director|head|manager|staff)\b",title,re.I))
    entry = bool(re.search(r"\b(intern|trainee|junior|graduate|associate|fresher)\b",title,re.I))
    demonstrated = sum(e["group"]=="skills" and any(e["evidence"] in profile.get(group,[])
                       for group in ("experience","projects")) for e in card["evidence"])
    notes = []
    if card["experience_gap"]:
        notes.append("Experience below the listed minimum")
    if conflict:
        notes.append("Senior title - check eligibility")
    if fit >= 2:
        notes.append("Role aligns with your skill set")
    if demonstrated:
        notes.append("Evidence in projects or work history")
    if junior and entry and not conflict:
        notes.append("Early-career title")
    if card["coverage"] == 0:
        notes.append("No verified overlap")
    card["ranking_notes"]=notes
    # Explicit experience gaps take precedence. Soft signals break close matches.
    priority=(card["coverage"] or 0) + min(8,fit*2) + min(5,demonstrated*2) + 3*(junior and entry) - 10*conflict
    return (card["coverage"] is not None, not card["experience_gap"],
            bool(card["matched"]), priority, len(card["matched"]))


def rank(rows, profile, *, recommendations=False):
    lookup = evidence_lines(profile)
    known = set().union(*(k for _,k in lookup))
    found = {}
    for row in rows[:150]:
        if not isinstance(row, dict):
            continue
        url = first(
            row,
            "job_link",
            "jobLink",
            "job_url",
            "jobUrl",
            "url",
            "link",
            "apply_url",
            "applyUrl",
            "application_link",
        )
        title = first(row, "title", "job_title", "jobTitle", "role", "position")
        if not title or not url or re.search(r"[\s\\]", url):
            continue
        try:
            u = urlsplit(url)
        except ValueError:
            continue
        if u.scheme != "https" or not u.hostname or u.username is not None:
            continue
        ident = (
            u.netloc.lower(),
            u.path.rstrip("/"),
            tuple(
                sorted(
                    (k, v) for k, v in parse_qsl(u.query) if not k.startswith("utm_")
                )
            ),
            u.fragment,
        )
        card = dict(
            title=title,
            url=url,
            company=first(row, "company", "company_name", "companyName"),
            mode=first(row, "mode"),
            experience=first(row, "experience", "required_experience"),
            location=first(row, "location", "job_location", "jobLocation"),
            **score(row, profile, lookup),
        )
        if ident not in found or len(card["breakdown"]) > len(
            found[ident]["breakdown"]
        ):
            found[ident] = card

    cards = list(found.values())
    if recommendations and lookup:
        cards = [c for c in cards if c["coverage"] and any(
            e["group"]!="experience" for e in c["evidence"])]
    return sorted(cards,key=lambda c:prioritize(c,profile,known),reverse=True)[:10]


def insights(cards):
    """Only count distinct vacancies and recognized technical terms."""
    from collections import Counter

    counts = Counter()
    for card in cards:
        missing = {name for term in card.get("unverified", []) for name in skills(term)}
        counts.update(sorted(missing))
    return dict(
        jobs=len(cards),
        scored=sum(card.get("coverage") is not None for card in cards),
        recurring_skills=[
            dict(skill=k, jobs=n) for k, n in counts.most_common() if n >= 2
        ],
        experience_gaps=sum(bool(card.get("experience_gap")) for card in cards),
    )
