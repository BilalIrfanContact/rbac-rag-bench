"""Focused tests for RBAC document labeling and role permissions."""

import numpy as np

from ragbench.corpus import Question
from ragbench.rbac import (
    LABELS,
    ROLES,
    classify_document,
    is_allowed,
    label_document,
    question_access,
    slack_channel,
)


def test_slack_channel_handles_plain_and_path_forms():
    assert slack_channel("eng-runtime") == "eng-runtime"
    assert slack_channel("#incidents") == "incidents"
    assert slack_channel("slack/eng-security/1234-msg.json") == "eng-security"
    assert slack_channel("sources/slack/sales/1842-aurora.json") == "sales"
    assert slack_channel("sources/slack/design/2233-ui.json") == "design"


def test_slack_rules_and_fail_closed():
    assert label_document("slack", "announcements", "hi") == "public"
    assert label_document("slack", "eng-security", "hi") == "security"
    assert label_document("slack", "eng-platform", "hi") == "engineering"
    assert label_document("slack", "sources/slack/eng/123.json", "hi") == "engineering"
    assert label_document("slack", "sales-west", "hi") == "sales"
    assert label_document("slack", "sources/slack/support/999.json", "hi") == "sales"
    assert label_document("slack", "people-ops", "hi") == "confidential"
    assert label_document("slack", "finance", "hi") == "confidential"
    assert label_document("slack", "1987654321", "hi") == "confidential"
    assert label_document("slack", "", "hi") == "confidential"


def test_fixed_source_defaults():
    assert label_document("github", "PR #12", "diff") == "engineering"
    assert label_document("linear", "ENG-44", "bug") == "engineering"
    assert label_document("hubspot", "Acme deal", "notes") == "sales"
    assert label_document("unknown_tool", "anything", "body") == "confidential"


def test_fireflies_and_gmail_rules():
    assert label_document("fireflies", "Candidate interview - Staff Eng", "summary") == "confidential"
    assert label_document("fireflies", "SOC 2 compliance review", "summary") == "security"
    assert label_document("fireflies", "Kernel triage", "summary:\nDiscussed GPU batching.") == "engineering"
    assert label_document("fireflies", "Acme sync", "summary:\nCustomer asked about SLA.") == "sales"

    assert label_document("gmail", "Q4 Exec OKRs", "From: a@redwood.com") == "confidential"
    assert label_document("gmail", "Phishing drill", "From: a@redwood.com") == "security"
    assert (
        label_document("gmail", "Cache rollout", "From: a@redwoodinference.com\nTo: b@redwood.ai")
        == "engineering"
    )
    assert (
        label_document("gmail", "Renewal", "From: a@redwood.com\nTo: buyer@acme.com") == "sales"
    )


def test_jira_confluence_and_drive_rules():
    assert label_document("jira", "Payroll export bug", "") == "confidential"
    assert label_document("jira", "Rotate KMS keys", "") == "security"
    assert label_document("jira", "Fix batcher OOM", "") == "engineering"

    assert label_document("confluence", "MSA indemnity playbook", "") == "confidential"
    assert label_document("confluence", "Enterprise Security FAQ", "") == "sales"
    assert label_document("google_drive", "RFP Guidance for Private", "") == "sales"
    assert label_document("confluence", "Zero-trust IAM spec", "") == "security"
    assert label_document("google_drive", "Redwood Release Notes v2", "") == "public"
    assert label_document("confluence", "Support SLA Tiers", "") == "sales"
    assert label_document("google_drive", "Scheduler Design", "") == "engineering"


def test_roles_and_question_access_with_duplicate_doc_id():
    assert ROLES["ceo"] == frozenset(LABELS)
    assert is_allowed("intern", "public") and not is_allowed("intern", "engineering")
    assert is_allowed("security", "public") and is_allowed("security", "security")

    q = Question("q1", "basic", "?", ["d1", "d2"], "ans", ["f1"])
    by_id = {"d1": {"public"}, "d2": {"engineering", "confidential"}}
    assert question_access(q, "ceo", by_id) == "allowed"
    assert question_access(q, "engineer", by_id) == "partly_allowed"  # d2 has a confidential row
    assert question_access(q, "sales", by_id) == "partly_allowed"
    assert question_access(Question("q2", "high_level", "?", [], "a", ["f"]), "intern", by_id) == "no_docs"
    label, rule = classify_document("slack", "sources/slack/eng-runtime/1.json", "")
    assert (label, rule) == ("engineering", "slack:engineering:eng-runtime")
    assert isinstance(np.uint8(0), np.uint8)
