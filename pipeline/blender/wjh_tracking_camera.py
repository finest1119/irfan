"""A slow tracking arc during the Dec 1 WJH set's framing holds."""
from math import cos, dist, sin, tau

import wjh_oneshot as W


def tracking_offset(timeline, view, seconds):
    duration = timeline.t_of_G(timeline.total)
    phase = tau * max(1, round(duration / 14)) * seconds / duration
    distance = dist(view.eye, view.aim)
    return (0.055 * distance * sin(phase), 0, 0.048 * distance * (1 - cos(phase)))


def camera(ctx, timeline, views, aperture):
    cam = W.camera(ctx, timeline, views, aperture=aperture)
    route = W.Route(timeline, views)
    dolly = W.group("Curved tracking rail")
    cam.parent = dolly
    W.bake(timeline, dolly, "location",
           lambda seconds: tracking_offset(timeline, route.at(seconds), seconds))
    return cam
