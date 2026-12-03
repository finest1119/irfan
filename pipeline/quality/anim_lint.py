"""Animation gate 3a. Builders are parsed, never imported or executed."""
import argparse
import ast
import json
import math
import operator
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def load_plan(path):
    plan = json.loads(Path(path).read_text()) if path else {}
    if not isinstance(plan, dict):
        raise ValueError("expected a JSON object")
    for key in ("cuts", "whips", "occluded", "process_shots"):
        rows = plan.get(key, [])
        if not isinstance(rows, list):
            raise ValueError(f"{key} must be a list")
        for row in rows:
            if key == "cuts":
                valid = type(row) is int
            else:
                length = 3 if key == "process_shots" else 2
                valid = (isinstance(row, list) and len(row) == length
                         and all(type(f) is int for f in row[:2]) and row[0] <= row[1])
                if length == 3:
                    valid = valid and isinstance(row[2], str)
            if not valid:
                raise ValueError(f"invalid {key} entry: {row!r}")
    return plan


def allowed_window(frame, plan, tolerance):
    if frame is None:
        return None
    for key in ("cuts", "whips", "occluded"):
        for row in plan.get(key, []):
            start, end = (row, row) if key == "cuts" else row
            if start - tolerance <= frame <= end + tolerance:
                return [key, start, end]
    return None


def write_report(report, path, summary):
    data = json.dumps(report, indent=2, allow_nan=False)
    if path:
        Path(path).write_text(data + "\n")
    else:
        print(data)
    print(summary, file=sys.stderr)


UNKNOWN = object()
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod}
VIS = re.compile(r"(?:^|[.\[\"'])(?:hide_render|hide_viewport|visibility|cycles_visibility|visible(?:_[a-z]+)?)(?:$|[.\]\"'])")
POP = re.compile(r"(?:^|_)pop(?:_|$)")


def src(node):
    return ast.unparse(node) if node is not None else "?"


def name(call):
    return src(call.func).split(".")[-1]


def num(v):
    return type(v) in (int, float) and math.isfinite(v)


def value(node, env):
    """Restricted evaluator for timing arithmetic and finite sequence lengths."""
    if node is None:
        return UNKNOWN
    key = src(node)
    if key in env:
        return env[key]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, (ast.Tuple, ast.List)):
        return tuple(value(n, env) for n in node.elts)
    if isinstance(node, ast.ListComp) and len(node.generators) == 1:
        gen = node.generators[0]
        seq = value(gen.iter, env)
        if isinstance(seq, tuple) and not gen.ifs:
            return (UNKNOWN,) * len(seq)
    if isinstance(node, ast.UnaryOp):
        v = value(node.operand, env)
        if num(v) and isinstance(node.op, (ast.USub, ast.UAdd)):
            return -v if isinstance(node.op, ast.USub) else v
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        a, b = value(node.left, env), value(node.right, env)
        if num(a) and num(b):
            try:
                return OPS[type(node.op)](a, b)
            except ArithmeticError:
                pass
        if isinstance(node.op, ast.Mult) and isinstance(a, tuple) and type(b) is int and 0 <= b*len(a) <= 4096:
            return a*b
    if isinstance(node, ast.Subscript):
        seq = value(node.value, env)
        if isinstance(seq, tuple):
            if isinstance(node.slice, ast.Slice):
                vals = [value(n, env) if n else None for n in
                        (node.slice.lower, node.slice.upper, node.slice.step)]
                if all(v is None or type(v) is int for v in vals) and vals[2] != 0:
                    return seq[slice(*vals)]
            index = value(node.slice, env)
            if type(index) is int and -len(seq) <= index < len(seq):
                return seq[index]
    if isinstance(node, ast.Call):
        args = [value(n, env) for n in node.args]
        fn = src(node.func)
        if fn == "range" and 1 <= len(args) <= 3 and all(type(a) is int for a in args):
            try:
                r = range(*args)
                if len(r) <= 4096:
                    return tuple(r)
            except (ValueError, OverflowError):
                pass
        if fn == "enumerate" and args and isinstance(args[0], tuple):
            if len(args) == 1 or (len(args) == 2 and type(args[1]) is int):
                return tuple(enumerate(*args))
        if fn in ("int", "round", "abs") and len(args) == 1 and num(args[0]):
            return {"int": int, "round": round, "abs": abs}[fn](args[0])
        if fn in ("max", "min") and len(args) >= 2 and all(num(a) for a in args):
            return (max if fn == "max" else min)(args)
        if fn == "len" and len(args) == 1 and isinstance(args[0], tuple):
            return len(args[0])
    return UNKNOWN


def bind(target, val, env):
    if isinstance(target, (ast.Tuple, ast.List)):
        vals = val if isinstance(val, tuple) and len(val) == len(target.elts) else [UNKNOWN]*len(target.elts)
        for n, v in zip(target.elts, vals):
            bind(n, v, env)
    else:
        env[src(target)] = val


def zero_scale(node, env):
    val = value(node, env)
    if isinstance(val, tuple):
        return bool(val) and all(num(v) and abs(v) <= 0.001 for v in val)
    if num(val):
        return abs(val) <= 0.001
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
        return zero_scale(node.left, env) or zero_scale(node.right, env)
    if isinstance(node, ast.Call) and name(node) == "Vector" and node.args:
        return zero_scale(node.args[0], env)
    return False


def argument(call, keyword, index=None):
    return next((k.value for k in call.keywords if k.arg == keyword),
                call.args[index] if index is not None and len(call.args) > index else None)


def static_keys(path):
    tree = ast.parse(Path(path).read_text(), filename=str(path))
    globals_ = {}
    functions = {n.name:n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    # Recover fixed construction-list sizes for later enumerate/slice schedules.
    for n in tree.body:
        if isinstance(n, ast.Assign):
            for target in n.targets:
                bind(target, value(n.value, globals_), globals_)
    for n in ast.walk(tree):
        if not isinstance(n, ast.Assign):
            continue
        for target in n.targets:
            targets = target.elts if isinstance(target, ast.Tuple) else [target]
            values = n.value.elts if isinstance(target, ast.Tuple) and isinstance(n.value, ast.Tuple) else [n.value]
            for member, expr in zip(targets, values):
                if isinstance(member, ast.Subscript) and isinstance(expr, (ast.List, ast.ListComp)):
                    bind(member, value(expr, globals_), globals_)
    for n in ast.walk(tree):
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                and n.func.attr == "insert" and isinstance(n.func.value, ast.Subscript)):
            key = src(n.func.value)
            if isinstance(globals_.get(key), tuple):
                globals_[key] += (UNKNOWN,)

    calls = {name(n) for n in ast.walk(tree) if isinstance(n, ast.Call)}
    wrappers = {k for k, f in functions.items() if k in calls and len(f.body) <= 12
                and any(isinstance(n, ast.Call) and name(n) in ("keyframe_insert", "hide_set")
                        or isinstance(n, ast.Attribute) and (VIS.search(n.attr) or n.attr == "interpolation")
                        for n in ast.walk(f))}
    wrappers.update(fn for fn in functions if POP.search(fn) and fn in calls)
    interval_show = "show" in functions and any(isinstance(n, ast.For)
        and isinstance(n.target, ast.Tuple) and len(n.target.elts) == 2
        for n in ast.walk(functions["show"])) and "show" in wrappers
    hits = []
    definitions = []
    def emit(node, kind, obj, timing, env, context, call_line=None):
        f = value(timing, env) if isinstance(timing, ast.AST) else timing
        hits.append(dict(line=node.lineno, kind=kind, object=obj, context=context,
                         frame=f if num(f) else None,
                         expression=src(timing) if isinstance(timing, ast.AST) else None,
                         call_line=call_line))

    def walk(body, env, context, stack=(), call_line=None):
        def hit(n, k, obj, at):
            emit(n, k, obj, at, env, context, call_line)
        def scale_key(node, owner, timing, at_zero):
            frame = value(timing, env) if isinstance(timing, ast.AST) else timing
            previous = env.get("@scale-key:" + owner)
            if at_zero:
                hit(node, "zero_scale", owner, timing)
            elif previous and previous[1] and num(frame) and num(previous[0]) and 0 < frame-previous[0] <= 2:
                hit(node, "scale_from_zero", owner, timing)
            env["@scale-key:" + owner] = (frame, at_zero)

        # A setter followed by a matching insert is one keyed event. Unpaired
        # assignments (even in setup code) require review.
        for idx, stmt in enumerate(body):
            if isinstance(stmt, (ast.FunctionDef, ast.ClassDef)):
                continue
            if isinstance(stmt, ast.For):
                seq = value(stmt.iter, env)
                items = seq if isinstance(seq, tuple) else [UNKNOWN]
                for item in items:
                    scope = env.copy()
                    bind(stmt.target, item, scope)
                    walk(stmt.body, scope, context + " / " + src(stmt.iter), stack, call_line)
                    # Keep construction-list mutations across iterations without
                    # leaking loop-local numeric bindings to sibling branches.
                    for key in env:
                        if isinstance(env[key], tuple) and scope.get(key) != env[key] and not key.startswith("@"):
                            env[key] = scope[key] if isinstance(seq, tuple) else UNKNOWN
                walk(stmt.orelse, env.copy(), context, stack, call_line)
                continue
            if isinstance(stmt, ast.If):
                scope = env.copy()
                test = stmt.test
                if isinstance(test, ast.Compare) and len(test.ops) == 1 and re.search(
                        r"\.co(?:\.x|\[0\])|\.frame_current", src(test.left)):
                    v = value(test.comparators[0], env)
                    if isinstance(test.ops[0], ast.Eq) and num(v):
                        scope["@frames"] = (v,)
                    elif isinstance(test.ops[0], ast.In) and isinstance(v, tuple):
                        scope["@frames"] = v
                walk(stmt.body, scope, context, stack, call_line)
                walk(stmt.orelse, env.copy(), context, stack, call_line)
                continue
            if isinstance(stmt, ast.Assign):
                for target in stmt.targets:
                    key = src(target)
                    near_zero = isinstance(target, ast.Attribute) and target.attr == "scale" and zero_scale(stmt.value, env)
                    bind(target, value(stmt.value, env), env)
                    if near_zero:
                        env[key] = (0, 0, 0)  # retain a known zero factor on an unknown Vector
                    # Swapping mesh/material datablocks in a frame handler
                    # changes all geometry or shading in one evaluation.
                    if isinstance(target, ast.Attribute) and target.attr in ("data", "active_material", "instance_collection"):
                        if ("@frames" in env or isinstance(stmt.value,(ast.IfExp, ast.Subscript))
                                or "frame" in context.lower()):
                            for f in env.get("@frames", (None,)):
                                hit(stmt, "stepped_state_swap", key, f)
                    if isinstance(stmt.value, ast.Call) and stmt.value.args:
                        label = value(stmt.value.args[0], env)
                        if isinstance(label, str):
                            env["@label:"+key] = label
                    if isinstance(target, ast.Attribute):
                        if target.attr == "interpolation" and value(stmt.value, env) == "CONSTANT":
                            for f in env.get("@frames", (None,)):
                                hit(stmt, "constant", key, f)
                        is_vis = VIS.search(target.attr)
                        is_zero = near_zero
                        if is_vis or is_zero:
                            # Stop at another write/branch, so a later insert cannot mask a toggle.
                            paired = False
                            for later in body[idx+1:]:
                                if not isinstance(later, (ast.Assign, ast.Expr)):
                                    break
                                if isinstance(later, ast.Assign) and any(src(t) == key for t in later.targets):
                                    break
                                c = later.value
                                if (isinstance(c, ast.Call) and name(c) == "keyframe_insert"
                                    and isinstance(c.func, ast.Attribute) and src(c.func.value) == src(target.value)
                                    and value(argument(c,"data_path",0),env) == target.attr):
                                    paired = True
                                    break
                            if not paired:
                                for f in env.get("@frames", (None,)):
                                    hit(stmt, "visibility_toggle" if is_vis else "zero_scale", key, f)
            if isinstance(stmt, (ast.With, ast.While, ast.Try)):
                walk(stmt.body, env.copy(), context, stack, call_line)
                walk(getattr(stmt,"orelse",[]), env.copy(), context, stack, call_line)
                walk(getattr(stmt,"finalbody",[]), env.copy(), context, stack, call_line)
                for handler in getattr(stmt, "handlers", []):
                    walk(handler.body, env.copy(), context, stack, call_line)
                continue
            for c in (n for n in ast.walk(stmt) if isinstance(n, ast.Call)):
                fn = name(c)
                obj = src(c.args[0]) if c.args else "?"
                label = env.get("@label:"+obj)
                if label:
                    obj += " (" + label + ")"
                if fn == "show" and (interval_show or fn not in functions) and len(c.args) >= 2:
                    spans = c.args[1]
                    if isinstance(spans, (ast.Tuple,ast.List)) and all(isinstance(s,(ast.Tuple,ast.List)) and len(s.elts)==2 for s in spans.elts):
                        for span in spans.elts:
                            for t in span.elts:
                                hit(c, "stepped_visibility", obj, t)
                    else:
                        hit(c, "visibility_toggle", obj, None)
                    continue
                if POP.search(fn):
                    hit(c, "scale_pop_helper", obj, argument(c,"f",1) or argument(c,"frame"))
                if fn in wrappers and fn not in stack:
                    f = functions[fn]
                    scope = env.copy()
                    params = f.args.args
                    for j,param in enumerate(params):
                        arg = argument(c,param.arg,j)
                        d = j - (len(params)-len(f.args.defaults))
                        scope[param.arg] = value(arg or (f.args.defaults[d] if d>=0 else None),env)
                    walk(f.body, scope, context + " / " + fn, stack+(fn,), c.lineno)
                elif fn == "keyframe_insert" and isinstance(c.func,ast.Attribute):
                    prop = value(argument(c,"data_path",0),env)
                    owner = src(c.func.value)
                    frame = argument(c,"frame")
                    times = [frame] if frame else env.get("@frames",(None,))
                    if isinstance(prop,str) and VIS.search(prop):
                        for t in times:
                            hit(c,"visibility_key",owner+"."+prop,t)
                    elif prop == "scale":
                        scale = ast.Attribute(value=c.func.value, attr="scale", ctx=ast.Load())
                        for t in times:
                            scale_key(c, owner, t, zero_scale(scale, env))
                elif fn == "setattr" and len(c.args) == 3 and isinstance(value(c.args[1],env), str) and VIS.search(value(c.args[1],env)):
                    for t in env.get("@frames",(None,)):
                        hit(c, "visibility_toggle", src(c), t)
                elif fn == "hide_set" or fn in ("hide","show","set_visibility"):
                    for t in env.get("@frames",(None,)):
                        hit(c, "visibility_toggle", src(c), t)
                elif fn == "keyv" and len(c.args)>=4 and value(c.args[1],env) == "scale":
                    scale_key(c, obj, c.args[2], zero_scale(c.args[3],env))
                elif fn in ("interp","set_interpolation") and any(value(a,env) == "CONSTANT" for a in c.args):
                    hit(c, "constant", obj, None)
                elif fn == "frame_set":
                    env["@frames"] = (value(argument(c, "frame", 0), env),)
                elif fn in ("append", "extend", "insert") and isinstance(c.func, ast.Attribute):
                    key = src(c.func.value)
                    seq = env.get(key)
                    if isinstance(seq, tuple):
                        if fn == "extend":
                            extra = value(c.args[0], env) if c.args else UNKNOWN
                            env[key] = seq + extra if isinstance(extra, tuple) else UNKNOWN
                        else:
                            env[key] = seq + (UNKNOWN,)

    walk(tree.body, globals_.copy(), "<module>")
    for fn, f in functions.items():
        if POP.search(fn):
            definitions.append(dict(line=f.lineno, helper=fn))
            if fn not in calls:
                emit(f,"scale_pop_helper",fn,None,{},fn)
        if fn not in wrappers and not (POP.search(fn) and fn in calls):
            walk(f.body, globals_.copy(), fn, (fn,))
    return hits, definitions


def runtime_keys():
    import bpy
    hits = []
    def visit(curves, context, driver=False):
        for curve in curves:
            visible = bool(VIS.search(curve.data_path))
            for key in curve.keyframe_points:
                if visible or key.interpolation == "CONSTANT":
                    hit = dict(context, path=curve.data_path, index=curve.array_index,
                               visibility=visible, interpolation=key.interpolation,
                               frame=None if driver else key.co.x)
                    if driver:
                        hit["driver_input"] = key.co.x
                    hits.append(hit)

    for action in bpy.data.actions:
        if getattr(action, "layers", None):
            for layer in action.layers:
                for index, strip in enumerate(layer.strips):
                    for bag in getattr(strip, "channelbags", ()):
                        visit(bag.fcurves, dict(action=action.name, slot=bag.slot_handle,
                                                layer=layer.name, strip=index))
        else:
            visit(getattr(action, "fcurves", ()), dict(action=action.name))

    owners = set(bpy.data.user_map())
    for owner in list(owners):
        embedded = getattr(owner, "node_tree", None)
        if embedded is not None:
            owners.add(embedded)
    for owner in owners:
        animation = getattr(owner, "animation_data", None)
        if animation is None:
            continue
        visit(animation.drivers, dict(owner=owner.name_full, source="driver"), driver=True)
        for track in animation.nla_tracks:
            pending = list(track.strips)
            while pending:
                strip = pending.pop()
                visit(strip.fcurves, dict(owner=owner.name_full, track=track.name,
                                          strip=strip.name, source="NLA control"))
                pending.extend(getattr(strip, "strips", ()))
    return hits


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("builder", nargs="?", type=Path)
    p.add_argument("--blend", type=Path)
    p.add_argument("--blender", default="/opt/homebrew/bin/blender")
    p.add_argument("--cuts", type=Path)
    p.add_argument("--tolerance", type=int, default=2)
    p.add_argument("--report", type=Path)
    args = p.parse_args(argv)
    if not (args.builder or args.blend) or args.tolerance < 0:
        p.error("supply a builder and/or --blend, with nonnegative tolerance")
    try:
        plan = load_plan(args.cuts)
        hits, definitions = static_keys(args.builder) if args.builder else ([],[])
        if args.blend:
            with tempfile.TemporaryDirectory() as tmp:
                output = Path(tmp)/"keys.json"
                cmd = [args.blender, "-b", "-Y", str(args.blend.resolve()), "--python-exit-code",
                       "2", "--python", str(Path(__file__).resolve()), "--", "--collect", str(output)]
                subprocess.run(cmd, stdout=sys.stderr, check=True)
                hits.extend(json.loads(output.read_text()))
        for h in hits:
            h["allowed"] = allowed_window(h["frame"],plan,args.tolerance)
            h["status"] = "OK" if h["allowed"] else "FAIL"
        failures = sum(h["status"] == "FAIL" for h in hits)
        report = dict(status="FAIL" if failures else "PASS", builder=str(args.builder) if args.builder else None,
                      blend=str(args.blend) if args.blend else None, tolerance=args.tolerance, plan=plan,
                      findings=hits, definitions=definitions, failed=failures, allowed=len(hits)-failures,
                      unresolved=sum(h["frame"] is None for h in hits))
        write_report(report,args.report,f"{report['status']} | {failures} failed | "
                     f"{report['allowed']} allowed | {report['unresolved']} unresolved")
        return int(bool(failures))
    except (OSError, ValueError, SyntaxError, subprocess.CalledProcessError) as exc:
        p.exit(2, f"input/runtime error: {exc}\n")


if __name__ == "__main__":
    if "--" in sys.argv and sys.argv[sys.argv.index("--")+1:][:1] == ["--collect"]:
        Path(sys.argv[-1]).write_text(json.dumps(runtime_keys()))
    else:
        sys.exit(main())
