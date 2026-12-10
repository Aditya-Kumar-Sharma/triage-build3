
import csv
import re
from pathlib import Path


RULES_PATH = Path("client/keyword_rules.csv")


def load_rules():
    """
    Load the client's ordered keyword rules.
    """

    rules = []

    with RULES_PATH.open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            rules.append({
                "order": int(row["order"]),
                "queue": row["queue"],
                "pattern": re.compile(row["pattern"], re.IGNORECASE)
            })

    rules.sort(key=lambda rule: rule["order"])

    return rules


def route_message(message, rules):
    """
    Route one message using the client's first-match-wins rules.
    """

    if not isinstance(message, str) or not message.strip():
        return "HUMAN"

    for rule in rules:
        if rule["pattern"].search(message):
            return rule["queue"]

    return "HUMAN"
