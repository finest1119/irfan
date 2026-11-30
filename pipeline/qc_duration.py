"""Duration checks shared by the master QC passes."""
import math

# House rule (Irfan, 30 Nov 2026): every reel on every Page is 40-150 s.
HOUSE_MIN_S, HOUSE_MAX_S = 40.0, 150.0


def duration_issue(episode, seconds):
    if not math.isfinite(seconds) or seconds <= 0:
        return "video duration must be positive and finite"
    if not HOUSE_MIN_S <= seconds <= HOUSE_MAX_S:
        return "duration %.1f s outside house rule %g-%g s" % (seconds, HOUSE_MIN_S, HOUSE_MAX_S)

    qc = episode.get("qc") or {}
    limits = qc.get("duration_s")
    if episode.get("page") == "everyday_decoded":
        # Old Track A templates stamped [30, 60] onto every episode. Only a
        # deliberately chosen episode brief should constrain an ED export.
        if "planned_duration_s" in qc:
            limits = qc["planned_duration_s"]
        elif limits == [30, 60]:
            limits = None
    elif limits is None:
        limits = [70, 120]

    if limits is not None:
        lo, hi = limits
        if not lo <= seconds <= hi:
            return "duration %.1f s outside %g-%g s" % (seconds, lo, hi)
    return None
