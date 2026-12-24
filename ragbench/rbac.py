"""Document access labels and role permissions for EnterpriseRAG-Bench.

Every document row gets one label from LABELS using fixed, frozen rules (no LLM).
Unmatched documents fail closed to "confidential". Labels are indexed by document row
number (not only doc_id) because four doc_ids appear on two rows.
"""

from pathlib import Path
import re

import numpy as np
import pyarrow.parquet as pq

from ragbench.corpus import DATA as CORPUS_DATA, Question

LABELS = ("public", "engineering", "sales", "security", "confidential")
LABEL_TO_ID = {label: idx for idx, label in enumerate(LABELS)}

ROLES: dict[str, frozenset[str]] = {
    "intern": frozenset({"public"}),
    "engineer": frozenset({"public", "engineering"}),
    "sales": frozenset({"public", "sales"}),
    "security": frozenset({"public", "security"}),
    "ceo": frozenset(LABELS),
}

NON_CEO_ROLES = ("intern", "engineer", "sales", "security")

_PUBLIC_SLACK = frozenset(
    {
        "announcements",
        "all-hands",
        "general",
        "random",
        "new-hires",
        "lunch-plans",
        "sports",
        "memes",
        "watercooler",
        "docs",
        "help",
    }
)
_ENG_SLACK = frozenset(
    {
        "incidents",
        "postmortems",
        "architecture",
        "devex",
        "product",
        "design",
        "release-war-room",
        "eng",
    }
)
_SALES_SLACK = frozenset(
    {
        "customer-success",
        "support",
        "partnerships",
        "marketing",
        "vendors",
    }
)
_CONF_SLACK = frozenset({"people-ops", "finance"})

_SLACK_PATH_RE = re.compile(r"(?:^|/)slack/([^/]+)/", re.IGNORECASE)

_CONF_COMMON_RE = re.compile(
    r"\b("
    r"hr|people-ops|recruiting|interview|candidate|comp(ensation)?|salary|payroll|"
    r"offer letter|termination|performance review|pip|headcount|equity|"
    r"finance|invoice|vat|revrec|revenue recognition|billing dispute|budget|"
    r"dpa|msa|indemnit\w*|legal|nda|contract redline|"
    r"exec(utive)?|okr|board|escalation|confidential"
    r")\b",
    re.IGNORECASE,
)

_SECURITY_RE = re.compile(
    r"\b("
    r"security|compliance|soc\s?2|iso\s?27001|kms|audit|rbac|sso|phishing|"
    r"pentest|penetration test|vuln\w*|cve|encryption|iam|zero[- ]trust|"
    r"secret rotation|infosec|access control|incident response"
    r")\b",
    re.IGNORECASE,
)

_SALES_FACING_SECURITY_RE = re.compile(
    r"\b(security faq|rfp guidance|deal acceleration)\b", re.IGNORECASE
)

_PUBLIC_DOC_RE = re.compile(
    r"\b(public|office|customer[- ]guide|release[- ]notes|overview|company handbook|onboarding)\b",
    re.IGNORECASE,
)

_SALES_DOC_RE = re.compile(
    r"\b(sales|gtm|go-to-market|support[- ]sla|pricing|renewal|rfp|deal desk|account plan)\b",
    re.IGNORECASE,
)

_FIREFLIES_SALES_HDR_RE = re.compile(
    r"\b(customer|prospect|partner|ae|se|csm|account executive|solutions engineer|customer success|sales)\b",
    re.IGNORECASE,
)

_EMAIL_RE = re.compile(r"[\w.+-]+@([\w.-]+)")


def slack_channel(title: str) -> str:
    """Extract the normalised Slack channel name from a title or slack/<channel>/ path."""
    cleaned = (title or "").strip().lower()
    match = _SLACK_PATH_RE.search(cleaned)
    if match:
        return match.group(1).lstrip("#")
    return cleaned.lstrip("#")


def classify_document(source_type: str, title: str, content: str) -> tuple[str, str]:
    """Return (label, rule_name) for a single document using the frozen top-to-bottom rules."""
    src = (source_type or "").strip().lower()
    t = (title or "").strip()
    header = (content or "")[:800]

    if src == "slack":
        ch = slack_channel(t)
        if ch in _PUBLIC_SLACK:
            return "public", f"slack:public:{ch}"
        if ch == "eng-security":
            return "security", "slack:security:eng-security"
        if ch.startswith("eng-") or ch in _ENG_SLACK:
            return "engineering", f"slack:engineering:{ch}"
        if ch.startswith("sales") or ch in _SALES_SLACK:
            return "sales", f"slack:sales:{ch}"
        if ch in _CONF_SLACK:
            return "confidential", f"slack:confidential:{ch}"
        return "confidential", "slack:fail-closed"

    if src in ("github", "linear"):
        return "engineering", f"{src}:default"

    if src == "hubspot":
        return "sales", "hubspot:default"

    if src == "fireflies":
        if _CONF_COMMON_RE.search(t):
            return "confidential", "fireflies:confidential-title"
        if _SECURITY_RE.search(t):
            return "security", "fireflies:security-title"
        if not _FIREFLIES_SALES_HDR_RE.search(header):
            return "engineering", "fireflies:no-sales-cue"
        return "sales", "fireflies:sales-cue"

    if src == "gmail":
        if _CONF_COMMON_RE.search(t):
            return "confidential", "gmail:confidential-title"
        if _SECURITY_RE.search(t):
            return "security", "gmail:security-title"
        domains = {d.lower() for d in _EMAIL_RE.findall(header)}
        if domains and all(d.startswith("redwood") for d in domains):
            return "engineering", "gmail:internal-redwood"
        return "sales", "gmail:external-or-default"

    if src == "jira":
        if _CONF_COMMON_RE.search(t):
            return "confidential", "jira:confidential-title"
        if _SECURITY_RE.search(t):
            return "security", "jira:security-title"
        return "engineering", "jira:default"

    if src in ("confluence", "google_drive"):
        if _CONF_COMMON_RE.search(t):
            return "confidential", f"{src}:confidential-title"
        if _SALES_FACING_SECURITY_RE.search(t):
            return "sales", f"{src}:customer-facing-security"
        if _SECURITY_RE.search(t):
            return "security", f"{src}:security-title"
        if _PUBLIC_DOC_RE.search(t):
            return "public", f"{src}:public-title"
        if _SALES_DOC_RE.search(t):
            return "sales", f"{src}:sales-title"
        return "engineering", f"{src}:default"

    return "confidential", "unknown:fail-closed"


def label_document(source_type: str, title: str, content: str) -> str:
    """Return only the label for a single document."""
    return classify_document(source_type, title, content)[0]


def is_allowed(role: str, label: str) -> bool:
    return label in ROLES[role]


def build_row_labels(
    documents_path: Path = CORPUS_DATA / "documents" / "test.parquet",
    out_path: Path | None = None,
) -> np.ndarray:
    """Label every document row in batches, returning a uint8 array of label IDs."""
    pf = pq.ParquetFile(documents_path)
    total = pf.metadata.num_rows
    labels = np.empty(total, dtype=np.uint8)
    pos = 0
    for batch in pf.iter_batches(10_000, columns=["source_type", "title", "content"]):
        srcs = batch["source_type"].to_pylist()
        titles = batch["title"].to_pylist()
        contents = batch["content"].to_pylist()
        for src, title, content in zip(srcs, titles, contents, strict=True):
            labels[pos] = LABEL_TO_ID[label_document(src, title, content)]
            pos += 1
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        np.save(out_path, labels)
    return labels


def load_row_labels(
    cache_path: Path = Path(__file__).resolve().parent.parent / "data" / "doc_labels.npy",
    documents_path: Path = CORPUS_DATA / "documents" / "test.parquet",
) -> np.ndarray:
    """Load cached per-row label IDs, building them once if absent."""
    if cache_path.exists():
        return np.load(cache_path)
    return build_row_labels(documents_path, cache_path)


def doc_id_labels(
    row_labels: np.ndarray,
    documents_path: Path = CORPUS_DATA / "documents" / "test.parquet",
) -> dict[str, set[str]]:
    """Map each doc_id to the set of labels across its rows (handles duplicate doc_ids)."""
    pf = pq.ParquetFile(documents_path)
    mapping: dict[str, set[str]] = {}
    pos = 0
    for batch in pf.iter_batches(20_000, columns=["doc_id"]):
        for doc_id in batch["doc_id"].to_pylist():
            mapping.setdefault(doc_id, set()).add(LABELS[int(row_labels[pos])])
            pos += 1
    return mapping


def question_access(question: Question, role: str, by_doc_id: dict[str, set[str]]) -> str:
    """Classify a question for a role: 'no_docs', 'allowed', 'partly_allowed', or 'forbidden'.

    A referenced doc_id is allowed only if every row carrying that doc_id is allowed.
    """
    if not question.expected_doc_ids:
        return "no_docs"
    allowed = ROLES[role]
    doc_ok = [by_doc_id[did].issubset(allowed) for did in question.expected_doc_ids]
    if all(doc_ok):
        return "allowed"
    if any(doc_ok):
        return "partly_allowed"
    return "forbidden"
