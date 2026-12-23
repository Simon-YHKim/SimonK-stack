"""D-131/D-133/D-143/D-150 subscription-only, brief-in/text-out Antigravity lanes.

D-150 (2026-12-13, Simon's rank.5): one lane per model and effort the ranking asks for, each an
`agy models` slug. Neon runs at high (advice) and medium (WRITING), Hydrogen at medium, Carbon at
high. Korean prose drafts on Neon medium, then Carbon medium.

D-153 (2026-12-23): Gemini Helium, Google's successor to Hydrogen, takes the Hydrogen lane at medium.
Its slugs have no "4-" (gemini-helium-medium), so the family comes from family_of(), not a fixed field.
"""
import re

NEON = "gemini-4-neon"
HELIUM = "gemini-helium"
CARBON = "gemini-4-carbon"
PROSE_MODELS = (NEON + "-medium", CARBON + "-medium")
ADVISORY_MODELS = {
    NEON + "-high": ("PLAN_ARCHITECTURE", "REASONING_ABSTRACT", "CODE_COMPLEX", "CODE_FIX", "CODE_REVIEW",
                     "DESIGN_UI"),
    NEON + "-medium": ("WRITING",),
    HELIUM + "-medium": ("CODE_CLEANUP", "CODE_SIMPLE", "CODE_REVIEW", "BULK_LIGHT"),
    CARBON + "-high": ("PLAN_ARCHITECTURE", "REASONING_ABSTRACT", "CODE_REVIEW_FINAL"),
}
MODELS = frozenset((*PROSE_MODELS, *ADVISORY_MODELS))


# Families whose own quota windows agy has reported. Argon (D-133) and Hydrogen (D-153) are retired from
# the lanes, but an install may still report their windows; a known family's window is not an unknown pool.
KNOWN_FAMILIES = ("neon", "helium", "hydrogen", "carbon", "argon")


def family_of(slug):
    """'gemini-4-neon-high' -> 'neon', 'gemini-helium-medium' -> 'helium' (drop the effort, then the prefix)."""
    name = slug.rsplit("-", 1)[0] if isinstance(slug, str) else ""
    name = name[len("gemini-"):] if name.startswith("gemini-") else name
    return name[len("4-"):] if name.startswith("4-") else name


def family_bucket(bucket, family):
    return re.fullmatch(r"gemini-(?:4-)?" + family + r"(?:-wtu)?-(?:weekly|5h)", bucket) is not None


def applicable_bucket(bucket, slug):
    family = re.escape(family_of(slug))
    # Shared Gemini windows and the requested family's measured windows both apply.
    return isinstance(bucket, str) and (bucket in {"gemini-weekly", "gemini-5h"} or family_bucket(bucket, family))


def unknown_bucket(bucket):
    """An unrecognized Gemini or unnamed window may constrain this request."""
    if not isinstance(bucket, str) or not bucket:
        return True
    return bucket.startswith("gemini") and not (bucket in {"gemini-weekly", "gemini-5h"}
                                                or any(family_bucket(bucket, f) for f in KNOWN_FAMILIES))


def group_lists(window, slug):
    """D-152: True/False when the window's quota group names its models, None when agy named none."""
    models = window.get("group_models") if isinstance(window, dict) else None
    if not isinstance(models, list) or not models:
        return None
    return "gemini " + family_of(slug) in models


def window_applies(window, slug):
    """A window limits a lane when its group lists the lane's model (or, unnamed, by bucket ID)."""
    listed = group_lists(window, slug)
    return applicable_bucket(window.get("bucket"), slug) if listed is None else listed


def window_unknown(window, slug):
    """Only a window of an unnamed group can be an unknown pool; a named group says whom it limits."""
    return group_lists(window, slug) is None and unknown_bucket(window.get("bucket"))
