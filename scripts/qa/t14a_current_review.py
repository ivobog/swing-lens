"""Versioned source review for the current T14A inventory."""

from __future__ import annotations

import hashlib
import json

from scripts.qa.t14a_mutation_inventory import ROOT

REVIEW_PATH = "docs/remediation/calculation-lineage/T14_R02_current_inventory_review.json"


def load_current_inventory_review():
    return json.loads((ROOT / REVIEW_PATH).read_text(encoding="utf-8"))


def source_pin(path):
    """Hash source content consistently across Git checkout line endings."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def discovery_reviews(root):
    review = load_current_inventory_review()
    matching = {
        relative
        for relative, expected in review["source_pins"].items()
        if (root / relative).is_file() and source_pin(root / relative) == expected
    }

    def qualified(address):
        return address.split(":", 1)[0] in matching

    return {
        "scope": {
            path: row for path, row in review["scope_reviews"].items()
            if qualified(path) and set(row.get("dependencies", ())) <= matching
        },
        "fields": {site: row for site, row in review["field_reviews"].items() if qualified(site)},
        "models": {
            site: models for site, models in review["writer_models"].items() if qualified(site)
        },
        "non_edges": {
            (caller, row["call"]): row["proof"]
            for row in review["non_edge_reviews"]
            if set(row.get("dependencies", ())) <= matching
            for caller in row["callers"]
            if qualified(caller)
        },
    }
