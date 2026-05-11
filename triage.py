#!/usr/bin/env python3
"""CLI version of the WhatsApp-style lead triage prototype."""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass


SAMPLE_MESSAGES = [
    "hi, need price for 20 office chairs + 6 desks. opening branch next monday, can someone call today? - Ali",
    "saw your ad. just checking if you do monthly plans maybe later this year, no rush",
    "URGENT: our AC maintenance contract expired and reception is boiling. Need service tomorrow morning if possible.",
    "Can u send catalog for bulk corporate gifting? budget around 12k AED, decision this week",
    "wrong number? I keep getting your promo msgs, remove me pls",
]

CATEGORY_RULES = [
    {
        "category": "Hot sales lead",
        "keywords": ["price", "quote", "budget", "bulk", "decision", "buy", "order"],
        "next_action": "Route to sales and request missing purchase details.",
    },
    {
        "category": "Service request",
        "keywords": ["maintenance", "service", "expired", "broken", "repair", "support"],
        "next_action": "Create a service ticket and offer the earliest appointment.",
    },
    {
        "category": "Nurture lead",
        "keywords": ["maybe", "later", "checking", "monthly", "plans", "no rush"],
        "next_action": "Send a short info pack and schedule a light follow-up.",
    },
    {
        "category": "Opt-out / not a lead",
        "keywords": ["wrong number", "remove", "unsubscribe", "stop", "promo"],
        "next_action": "Suppress contact from campaigns and confirm opt-out.",
    },
]

URGENCY_RULES = [
    {"urgency": "High", "keywords": ["urgent", "today", "tomorrow", "asap", "next monday", "boiling"]},
    {"urgency": "Medium", "keywords": ["decision this week", "this week", "budget", "opening"]},
    {"urgency": "Low", "keywords": ["no rush", "later", "maybe"]},
]


@dataclass
class Classification:
    category: str
    next_action: str
    score: int


@dataclass
class Urgency:
    urgency: str
    reason: str


@dataclass
class LeadResult:
    original_message: str
    category: str
    urgency: str
    next_action: str
    reason: str
    draft_reply: str


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def split_messages(raw_text: str) -> list[str]:
    return [line.strip() for line in raw_text.splitlines() if line.strip()][:5]


def score_rule(message: str, rule: dict[str, object]) -> int:
    return sum(1 for keyword in rule["keywords"] if keyword in message)


def classify(message: str) -> Classification:
    scored_rules = sorted(
        (
            {
                "category": rule["category"],
                "next_action": rule["next_action"],
                "score": score_rule(message, rule),
            }
            for rule in CATEGORY_RULES
        ),
        key=lambda rule: rule["score"],
        reverse=True,
    )

    winner = scored_rules[0]
    if winner["score"] > 0:
        return Classification(
            category=str(winner["category"]),
            next_action=str(winner["next_action"]),
            score=int(winner["score"]),
        )

    return Classification(
        category="Needs manual review",
        next_action="Ask one clarifying question before routing.",
        score=0,
    )


def detect_urgency(message: str, category: str) -> Urgency:
    if category == "Opt-out / not a lead":
        return Urgency("Low", "Compliance task, not a revenue or service escalation.")

    for rule in URGENCY_RULES:
        for keyword in rule["keywords"]:
            if keyword in message:
                return Urgency(str(rule["urgency"]), f'Matched "{keyword}" urgency signal.')

    return Urgency("Medium", "No explicit deadline; handle in normal business queue.")


def extract_name(original_message: str) -> str:
    match = re.search(r"-\s*([A-Z][a-z]+)", original_message)
    return match.group(1) if match else ""


def ai_assisted_reply(original_message: str, category: str) -> str:
    name = extract_name(original_message)
    greeting = f"Hi {name}," if name else "Hi,"

    if category == "Opt-out / not a lead":
        return (
            f"{greeting} thanks for letting us know. We will remove this number from "
            "promotional messages. Sorry for the inconvenience."
        )

    if category == "Service request":
        return (
            f"{greeting} sorry about the disruption. We can help with this. Please share "
            "your location and preferred time window, and I will check the earliest available service slot."
        )

    if category == "Hot sales lead":
        return (
            f"{greeting} thanks for reaching out. I can help with pricing and availability. "
            "Could you confirm the delivery location and any preferred specs so we can send the right quote quickly?"
        )

    if category == "Nurture lead":
        return (
            f"{greeting} happy to share the monthly plan options. I will send a short overview now, "
            "and we can follow up closer to your timing."
        )

    return (
        f"{greeting} thanks for the message. Could you share a little more detail so we can "
        "route this to the right person?"
    )


def triage_message(original_message: str) -> LeadResult:
    normalized = normalize(original_message)
    classification = classify(normalized)
    urgency = detect_urgency(normalized, classification.category)
    reason = (
        f"{urgency.reason} Category chosen by deterministic keyword score."
        if classification.score > 0
        else f"{urgency.reason} No category rule crossed the threshold."
    )

    return LeadResult(
        original_message=original_message,
        category=classification.category,
        urgency=urgency.urgency,
        next_action=classification.next_action,
        reason=reason,
        draft_reply=ai_assisted_reply(original_message, classification.category),
    )


def print_table(results: list[LeadResult]) -> None:
    for index, result in enumerate(results, start=1):
        print(f"\nLead {index}")
        print(f"Message: {result.original_message}")
        print(f"Category: {result.category}")
        print(f"Urgency: {result.urgency}")
        print(f"Next action: {result.next_action}")
        print(f"Why: {result.reason}")
        print(f"Draft reply (AI-assisted): {result.draft_reply}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Triage up to five WhatsApp-style inbound messages.")
    parser.add_argument(
        "file",
        nargs="?",
        help="Optional text file with one inbound message per line. Defaults to sample messages.",
    )
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    raw_text = "\n".join(SAMPLE_MESSAGES)

    if args.file:
        with open(args.file, encoding="utf-8") as message_file:
            raw_text = message_file.read()

    results = [triage_message(message) for message in split_messages(raw_text)]

    if args.json:
        print(json.dumps([asdict(result) for result in results], indent=2))
        return

    print("AI vs deterministic split")
    print("- Deterministic: keyword scoring, category routing, urgency, and opt-out handling.")
    print("- AI-assisted/mock: draft reply wording and tone.")
    print_table(results)


if __name__ == "__main__":
    main()
