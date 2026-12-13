"""D-131/D-133/D-143 subscription-only, brief-in/text-out Antigravity lanes.

D-143 (2026-12-13, Simon's ranking): one lane per model at the effort the ranking asks for.
Neon runs at xhigh, Carbon at high, Hydrogen at xhigh. Korean prose drafts on Neon xhigh.
"""
import re

NEON = "gemini-4-neon"
HYDROGEN = "gemini-4-hydrogen"
CARBON = "gemini-4-carbon"
PROSE_MODELS = (NEON + "-xhigh",)
ADVISORY_MODELS = {
    NEON + "-xhigh": ("PLAN_ARCHITECTURE", "REASONING_ABSTRACT", "CODE_COMPLEX", "CODE_NEW", "CODE_FIX",
                      "CODE_CLEANUP", "CODE_REVIEW", "RESEARCH", "WRITING", "VISION"),
    HYDROGEN + "-xhigh": ("CODE_SIMPLE", "BULK_LIGHT"),
    CARBON + "-high": ("PLAN_ARCHITECTURE", "REASONING_ABSTRACT", "DESIGN_UI", "CODE_REVIEW_FINAL"),
}
MODELS = frozenset((*PROSE_MODELS, *ADVISORY_MODELS))


# Families whose own quota windows agy has reported. Argon is retired from the lanes (D-133) but an
# install may still report its window; a known family's window is not an unrecognized pool.
KNOWN_FAMILIES = ("neon", "hydrogen", "carbon", "argon")


def family_bucket(bucket, family):
    return re.fullmatch(r"gemini-(?:4-)?" + family + r"(?:-wtu)?-(?:weekly|5h)", bucket) is not None


def applicable_bucket(bucket, slug):
    family = slug.split("-")[2]
    # Shared Gemini windows and the requested family's measured windows both apply.
    return isinstance(bucket, str) and (bucket in {"gemini-weekly", "gemini-5h"} or family_bucket(bucket, family))


def unknown_bucket(bucket):
    """An unrecognized Gemini or unnamed window may constrain this request."""
    if not isinstance(bucket, str) or not bucket:
        return True
    return bucket.startswith("gemini") and not (bucket in {"gemini-weekly", "gemini-5h"}
                                                or any(family_bucket(bucket, f) for f in KNOWN_FAMILIES))
