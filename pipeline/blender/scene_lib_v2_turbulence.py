"""One aircraft, viewed through a real opening in its fuselage, then from outside the wing.

The dated report stays at the tray. The three explanatory exhibits sit beyond the port
wing. They use the same aircraft-relative space, sun and horizon throughout.
"""
from math import cos, exp, pi, sin, tau
from random import Random

import scene_lib as L
import scene_lib_v2 as S
import wjh_oneshot as W

V = W.View
WINDOW = V((0.28, -1.36, 10.84), (-0.10, 1.25, 10.70), 39)
TRAY = V((0.49, -2.24, 11.14), (-0.10, 0.56, 10.62), 37)
WING = V((-19, -66, 30), (-.7, -.1, 11.9), 35)
WAVES = V((-6.8, -33, 14.3), (-5.8, -17.1, 13.3), 37)
CURL = V((-4.8, -26.3, 13.7), (-5.2, -17.3, 13.26), 39)
RADAR = (-24, -13, 13.0)
CHART = (-43, -13, 13.0)
VIEWS = {
    "window": [(0, WINDOW), (0.42, V((0.18, -1.50, 10.84), (-0.05, 0.65, 10.69), 42))],
    "real_flight": [(0, TRAY), (0.44, V((0.38, -2.66, 11.14), (0, 0.36, 10.61), 39)),
                    (0.89, WING)],
    "two_winds": [(0, WAVES), (0.34, V((-9.2, -31, 14.6), (-7.4, -17.1, 13.1), 38)),
                  (0.62, CURL), (0.85, V((-4, -32, 15.1), (-4.3, -16.3, 13.15), 36))],
    "radar_screen": [(0, V((-24, -25.8, 14), (-24, -13, 13.5), 40)),
                     (0.48, V((-24.8, -23.1, 13.9), (-24.3, -13, 13.43), 38)),
                     (0.81, V((-23, -24.4, 14.2), (-23.6, -13, 13.52), 39))],
    "atlantic": [(0, V((-43.4, -27.4, 14.8), (-43, -13, 13.45), 38)),
                 (0.37, V((-43.6, -24.1, 13.9), (-43.1, -13, 13.44), 37)),
                 (0.72, V((-42.5, -25.5, 14.1), (-42.8, -13, 13.45), 39))],
    "changing_wind": [(0, WAVES), (0.44, CURL), (0.87, WING)],
    "back_at_window": [(0, V((1.04, -2.93, 11.05), (.94, .47, 9.75), 39)),
                       (0.32, V((.30, -5.0, 12.17), (.25, .43, 10.20), 40)),
                       (0.57, V((0.01, -1.98, 10.76), (-0.31, 0.41, 10.26), 38)),
                       (0.83, V((0.15, -1.17, 10.82), (-0.07, 0.72, 10.68), 39))],
}


def fuselage(paint, trim):
    # Loft the skin and its inner lining together. Omitted faces become genuine openings.
    # Closing the exposed edges gives the window and the cutaway visible gauge/thickness.
    stations = [(-17, .08), (-15.6, .62), (-13, 1.22), (-9, 1.77), (-5, 1.93),
                (-2.8, 1.96), (-0.94, 1.96), (0.64, 1.96), (2.65, 1.96), (7.5, 1.96),
                (10.8, 1.9), (13, 1.65), (15.1, 1.12), (16.4, .54), (16.8, .09)]
    steps = 64
    verts, faces = [], []
    for inset in (0.0, 0.045):
        for x, r in stations:
            for j in range(steps):
                a = tau*j/steps
                verts.append((x, (r-inset)*cos(a), 10+(r-inset)*1.04*sin(a)))
    layer = steps*len(stations)
    boundary = set()
    for i, (x, r) in enumerate(stations[:-1]):
        for j in range(steps):
            a = tau*(j+0.5)/steps
            cut = -2.8 <= x < 2.65 and cos(a) < 0.18 and sin(a) > -0.53
            window = x == -0.94 and cos(a) > 0 and 0.08 < sin(a) < 0.80
            if cut or window:
                continue
            v = i*steps+j
            n = i*steps+(j+1)%steps
            face = (v, n, n+steps, v+steps)
            faces.extend((face, tuple(layer+k for k in reversed(face))))
            for a0, b0 in zip(face, face[1:]+face[:1]):
                if (b0, a0) in boundary:
                    boundary.remove((b0, a0))
                else:
                    boundary.add((a0, b0))
    faces.extend((b, a, a+layer, b+layer) for a, b in sorted(boundary))
    W.mesh("Pearl aluminium cutaway shell", verts, faces, paint, smooth=True)
    for x in (-2.77, 2.62):
        pts = [(x, 1.95*cos(a), 10+2.02*sin(a)) for a in [1.43+i*1.97/40 for i in range(41)]]
        W.stroke("Exposed frame flange", pts, .039, trim)
    # A rounded liner sits immediately inside the real starboard aperture.
    for y, radius, mat in ((1.79, .060, trim), (1.75, .037, paint)):
        pts = []
        for cx, cz, start in ((.40, 11.39, 0), (-.70, 11.39, 90), (-.70, 10.43, 180), (.40, 10.43, 270)):
            for j in range(9):
                a = (start + 90*j/8)*pi/180
                z = cz+.17*sin(a)
                wall_y = y * (max(0.15, 1-((z-10)/2.03)**2))**0.5
                pts.append((cx+.17*cos(a), wall_y, z))
        W.stroke("Window return and rubber seal", pts, radius, mat, cyclic=True)


def aircraft(m):
    fuselage(m["pearl"], m["trim"])
    for side in (-1, 1):
        # Thick swept airfoils. Each has a rounded nose, tapered tip, and two slat seams.
        rings = []
        for s, lead, chord, z, thick in ((1.3, 2.0, 6.0, 9.20, .46), (6, .8, 4.8, 9.52, .34),
                                          (13, -2.3, 2.8, 10.20, .18), (18, -4.6, 1.05, 10.86, .075)):
            rings.append([(lead-chord*(1-cos(tau*j/24))/2, side*s, z+thick*sin(tau*j/24))
                          for j in range(24)])
        faces = [(i*24+j, i*24+(j+1)%24, (i+1)*24+(j+1)%24, (i+1)*24+j)
                 for i in range(3) for j in range(24)]
        faces += [tuple(reversed(range(24))), tuple(range(72, 96))]
        if side > 0:
            faces = [tuple(reversed(f)) for f in faces]
        W.mesh("Swept alloy wing", sum(rings, []), faces, m["alloy"], smooth=True)
        for j in (3, 9):
            W.stroke("Slat and flap joint", [r[j] for r in rings], .020, m["trim"])
        W.prism("Wingtip fence", [(-5.63, side*18, 10.81), (-4.62, side*18, 10.84),
                                  (-5.62, side*18, 12.05), (-5.85, side*18, 12.03)],
                (0, .10, 0), m["teal"], bevel=.045)
        W.prism("Tailplane", [(-15.3, side*0.7, 10.45), (-11.2, side*.7, 10.45),
                              (-13.7, side*6.2, 10.96), (-15.4, side*6.2, 10.96)],
                (0, 0, .15), m["alloy"], bevel=.06)
        W.oval("Engine nacelle", (1.7, side*5.4, 8.33), (2.0, .86, .88), m["pearl"])
        W.oval("Intake lip", (3.28, side*5.4, 8.32), (.30, .71, .72), m["alloy"])
        W.oval("Intake and fan shadow", (3.48, side*5.4, 8.32), (.15, .60, .61), m["trim"])
        W.box("Engine pylon", (1.24, side*5.4, 9.05), (1.8, .22, .78), m["alloy"], .08)
        for x in list(range(-10, -3)) + list(range(4, 11)):
            r = 1.93 if abs(x) < 9 else 1.78
            W.oval("Flush cabin glazing", (x, side*r*.958, 10.62), (.20, .07, .30), m["pane"])
        W.oval("Cockpit quarter light", (13.1, side*1.34, 10.82), (1.05, .12, .32), m["pane"])
    W.prism("Unmarked tail fin", [(-15.2, -.12, 10.55), (-10.1, -.12, 10.67),
                                  (-13.5, -.12, 16.1), (-14.7, -.12, 16.18)],
            (0, .24, 0), m["teal"], bevel=.10)


def cabin(tl, m):
    W.box("Cabin floor sandwich", (-.1, 0, 9.03), (5.6, 3.21, .19), m["trim"], .05)
    for x, y in ((-1.82, .47), (.99, .47), (-1.82, -.54)):
        W.box("Seat pedestal", (x, y, 9.29), (.34, .45, .42), m["alloy"], .055)
        W.box("Woven cushion", (x, y, 9.57), (.73, .70, .19), m["cloth"], .085)
        o = W.box("Upholstered back", (x-.35, y, 10.02), (.17, .72, .93), m["cloth"], .075)
        o.rotation_euler.y = -.085
        W.box("Stitched headrest", (x-.39, y, 10.46), (.19, .59, .24), m["teal"], .07)
    W.box("Tray hinge", (.49, .38, 10.10), (.08, .50, .48), m["alloy"], .035)
    W.box("Fold down tray", (.18, .38, 10.30), (.76, .72, .071), m["tray"], .033)
    # The lap belt lies across the nearest cushion; its brushed buckle closes over the webbing.
    for y in (.15, .79):
        W.stroke("Seat belt webbing edge", [(.92, y, 9.64), (.94, .47, 9.69)], .039, m["belt"])
    W.box("Latched lap buckle", (.94, .47, 9.718), (.13, .18, .052), m["alloy"], .017)
    W.box("Buckle release flap", (.948, .47, 9.752), (.092, .13, .018), m["tray"], .006)
    cup = W.group("Cup on tray", (.035, .35, 10.336))
    W.lathe("Blown glass tumbler", (0, 0, 0), [(.094, 0), (.102, .013), (.14, .32),
             (.138, .328), (.129, .328), (.127, .316), (.091, .028)], m["glass"], cup, 64)
    W.lathe("Water and concave meniscus", (0, 0, 0), [(.088, .029), (.120, .250),
             (.121, .267), (.111, .255)], m["water"], cup, 56)
    beat = tl.cue("window", "suddenly", 0.64)
    def jolt(t):
        return exp(-((t - beat - .16) / .29)**2)
    W.bake(tl, cup, "location", lambda t: (.035, .35, 10.336+.023*jolt(t)))
    for i, (dx, dy, r, height) in enumerate(((-.012, .02, .071, .25), (.054, .0, .034, .20),
                                               (-.057, -.012, .022, .28))):
        drop = W.oval("Lifted water", (dx, dy, .21), (r, r, r), m["water"], cup)
        def level(t, i=i):
            return jolt(t - i*.042)
        W.bake(tl, drop, "location", lambda t, dx=dx, dy=dy, h=height: (dx, dy, .195+h*level(t)))
        W.bake(tl, drop, "scale", lambda t, r=r: (r*(1-.22*level(t)), r, r*(1+.48*level(t))))
    W.light("Cabin window bounce", (-.4, -1.55, 12.4), (0, .4, 10.3), 120, "fff0d4", 2.8)
    W.light("Water edge light", (-.4, 1.32, 11.7), (0, .35, 10.5), 55, "d5f3ff", 1.0)


def winds(tl, m):
    origin = W.group("Jet stream illustration", (-5.6, -17.3, 13.2))
    # Keep the explanatory ribbons out of the real-flight card and the ending cabin view.
    start, end = tl.bstart("two_winds"), tl.bstart("back_at_window")
    W.bake(tl, origin, "scale", lambda t: (W.ramp(t, start-1.5, .8)*(1-W.ramp(t, end-1.3, 1.2)),)*3)
    for k, (z, material, speed) in enumerate(((-.90, m["aqua"], .094), (.91, m["gold"], .19))):
        def wave(u, z=z):
            return (-7.2+14.4*u, .18*sin(tau*u), z+.26*sin(1.6*tau*u))
        verts = [(x, y+dy, h+dz) for j in range(85) for x, y, h in [wave(j/84)]
                 for dy, dz in ((-.28,-.054), (.28,.054))]
        faces = [(2*j, 2*j+1, 2*j+3, 2*j+2) for j in range(84)]
        W.mesh("Sheet of flowing air", verts, faces, material, parent=origin)
        for n in range(7):
            tracer = W.oval("Flow pulse", (0, 0, z), (.32, .072, .080), m["foam"], origin)
            def phase(t, n=n, speed=speed):
                return (n/7 + t*speed) % 1
            W.bake(tl, tracer, "location", lambda t: wave(phase(t)))
            def pulse(t):
                u = phase(t)
                f = W.ramp(u, 0, .045)*(1-W.ramp(u, .955, .045))
                return (.33*f, .066*f, .074*f)
            W.bake(tl, tracer, "scale", pulse)
        arrow = W.group("Wind speed arrow", (.5, -.42, z+.25), origin)
        W.stroke("Arrow shaft", [(-2, 0, 0), (0, 0, 0)], .074, material, arrow)
        W.prism("Arrow head", [(0, -.07, -.21), (.58, -.07, 0), (0, -.07, .21)],
                (0, .14, 0), material, parent=arrow, bevel=.02)
        change = tl.cue("changing_wind", "widen", .50)
        W.bake(tl, arrow, "scale", lambda t: (1+(0.88 if k else -.16)*W.ramp(t, change, 1.35), 1, 1))
    for centre in (-3.3, .30, 3.9):
        pts = [(centre-1.7, -.18, -.30), (centre-1.2, -.22, .10)]
        for j in range(85):
            a = pi*.88 - j/84*tau*1.18
            r = 1.05 - .84*j/84
            pts.append((centre+r*cos(a), -.23-j*.0012, .04+.68*r*sin(a)))
        W.stroke("Rolling shear interface", pts, .066, m["mix"], origin)
        bead = W.oval("Billow tracer", pts[0], (.11, .11, .11), m["foam"], origin)
        def travel(t, pts=pts, centre=centre):
            u = ((.19*t+centre) % 1)*(len(pts)-1)
            j = min(len(pts)-2, int(u))
            return W.mix(pts[j], pts[j+1], u-j)
        W.bake(tl, bead, "location", travel)
        W.bake(tl, bead, "scale", lambda t, c=centre: (.11*sin(pi*((.19*t+c)%1))**2,)*3)


def instruments(tl, m):
    root = W.group("Weather scope", RADAR)
    for x in (-2.46, 2.46):
        W.box("Anodized scope bezel", (x, .02, .39), (.13, .19, 3.60), m["trim"], .045, root)
    for z in (-1.37, 2.15):
        W.box("Anodized scope bezel", (0, .02, z), (4.93, .19, .13), m["trim"], .045, root)
    W.box("Smoked glass face", (0, -.09, .39), (4.79, .06, 3.43), m["screen"], .07, root)
    for r in (.64, 1.28, 1.94, 2.55):
        pts = [(r*sin(a), -.147, -1.0+r*cos(a)) for a in [(-.98+i*1.96/56) for i in range(57)]]
        W.stroke("Dry radar range arc", pts, .013, m["grid"], root)
    report = W.group("Reported patch and requested climb", (0, -.23, -.30), root)
    W.oval("Pilot report marker", (.08, 0, .70), (.14, .045, .14), m["gold"], report)
    W.stroke("Following route", [(-2.0, 0, .15), (-.8, 0, .18), (.20, 0, .79), (1.14, 0, 1.13),
                                  (1.91, 0, 1.13)], .052, m["aqua"], report)
    W.bake(tl, report, "scale", lambda t: (W.ramp(t, tl.cue("radar_screen", "radio", .59), .65),)*3)
    chart = W.group("North Atlantic estimate", CHART)
    W.box("Atlantic ocean field", (0, .10, .4), (5.65, .22, 3.75), m["ocean"], .15, chart)
    for x in (-2, -1, 0, 1, 2):
        W.stroke("Meridian", [(x, -.03, -1.38), (x, -.03, 2.14)], .009, m["grid"], chart)
    for z in (-1, 0, 1, 2):
        W.stroke("Parallel", [(-2.71, -.03, z), (2.71, -.03, z)], .009, m["grid"], chart)
    outlines = [[(-2.70,1.98),(-1.70,1.76),(-1.45,1.33),(-1.65,1.13),(-1.34,.95),(-1.56,.72),
                 (-2.02,.55),(-2.22,.25),(-2.51,.08),(-2.70,-.36)],
                [(-1.45,1.99),(-.57,2.10),(-.68,1.74),(-1.02,1.48),(-1.22,1.64)],
                [(2.64,2.02),(1.87,1.88),(1.62,1.52),(1.90,1.34),(1.56,1.08),(1.34,.85),
                 (1.36,.62),(1.73,.57),(1.53,.31),(1.43,-.25),(1.76,-.72),(2.65,-1.18)]]
    for outline in outlines:
        W.prism("North Atlantic coastline", [(x, -.063, z) for x, z in outline],
                (0, -.045, 0), m["land"], parent=chart)
    W.oval("Single ocean location", (-.33, -.16, .94), (.105, .052, .105), m["gold"], chart)
    W.stroke("Annual hours baseline", [(-.99, -.29, -1.15), (1.05, -.29, -1.15)], .021, m["foam"], chart)
    for x, hours, word, frac, mat in ((-.45, 17.7, "eighteen", .42, m["aqua"]),
                                       (.45, 27.4, "twenty", .63, m["gold"])):
        foot = W.group("Annual hours from a common zero", (x, -.30, -1.15), chart)
        height = .076*hours
        W.box("Estimated hours", (0, 0, height/2), (.36, .16, height), mat, .038, foot)
        on = tl.cue("atlantic", word, frac)
        W.bake(tl, foot, "scale", lambda t: (1, 1, W.ramp(t, on, .70)))


def b_turbulence(ctx, params):
    tl = W.TL(ctx)
    S.daylight(ctx, sun_az=-36, sun_elev=43, hdri=False, cloud_gain=1.0, aerosol=.30)
    L.fog(.002, L.hexc("bed9e8"), start=145)
    m = {k: W.material("Flight "+k, c, r, metal, coat) for k, c, r, metal, coat in (
        ("pearl","e5edeb",.32,.34,.45), ("alloy","a9b9c3",.30,.56,.32), ("trim","344957",.43,.36,.16),
        ("teal","276b72",.44,.12,.30), ("cloth","31566e",.84,0,0), ("belt","263c49",.88,0,0),
        ("tray","e5d8ba",.52,0,.14), ("pane","254353",.14,.39,.7), 
        ("ocean","34788d",.50,.19,.18), ("land","b4bfa3",.72,0,0))}
    m.update(screen=W.glass("Translucent weather display", "285368", 1.5, .78),
             glass=W.glass("Clear cup", "d5ecf0", 1.50, .24),
             water=W.glass("Water", "66cfe6", 1.333, .82),
             aqua=W.glow("Cool stream", "28c9da", 1.22), gold=W.glow("Fast stream", "ffa53c", 1.4),
             mix=W.glow("Shear billows", "47b5ad", 1.15), foam=W.glow("Sunlit crest", "f0f9de", 1.45),
             grid=W.glow("Instrument etching", "68a9b2", .86))
    W.box("Sea below the flight level", (0, 0, -213), (15000, 15000, 6), m["ocean"])
    rng = Random(29)
    cloud = W.material("Distant marine cloud", "ecf1ed", .94)
    for i in range(65):
        x, y = rng.uniform(-1700, 1700), rng.uniform(180, 2400)
        W.oval("Low cloud bank", (x, y, rng.uniform(-185,-82)), (rng.uniform(35,108), 33, rng.uniform(8,18)), cloud)
    aircraft(m)
    cabin(tl, m)
    winds(tl, m)
    instruments(tl, m)
    W.camera(ctx, tl, VIEWS, aperture=22)


S.V2_BUILDERS["turbulence_oneshot"] = b_turbulence
