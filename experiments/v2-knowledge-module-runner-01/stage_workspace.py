"""Remote-operable stage workspace for one knowledge work unit.

A workspace is a directory that holds, for ONE work unit:
  * a lineage of DB checkpoints (one pg dump per executed stage) plus the
    manual_control envelope that produced it, and a movable ``head``;
  * every recorded model call (Jev / embedding) keyed by the sha256 of the
    exact request body, with its stored response;
  * a content-addressed embedding vector cache;
  * per-run directories with the envelope, every model call made (hit/miss),
    captured exceptions and request diffs.

Commands (also usable as functions): init, show, log, restore, run, compare.
``run --reuse`` (default) answers model calls only from recorded responses and
fails loudly on a miss (the unexpected body and a diff against the nearest
recorded body are saved). ``run --live`` needs a host adapter live transport
and an explicit call budget. The DB and host-specific wiring come from a host
adapter module named in the manifest; this core never provisions providers.
"""
import argparse
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

STAGES = ("record", "review", "complete", "route", "digest")
RUN_OPS = ("review", "complete", "route", "digest", "search")
UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
JEV_URL = "https://openrouter.ai/api/v1/systemone"


class WorkspaceError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class ReplayMiss(RuntimeError):
    def __init__(self, sha, kind, role, nearest):
        super().__init__(f"no recorded response for {kind}/{role} body {sha[:12]}")
        self.sha, self.kind, self.role, self.nearest = sha, kind, role, nearest


def body_sha(body):
    return hashlib.sha256(json.dumps(body, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def file_sha(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def load(path):
    return json.loads(Path(path).read_text())


def dump_json(path, value, *, exclusive=True):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x" if exclusive else "w") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, default=str)
        stream.write("\n")


def append_jsonl(path, value):
    with Path(path).open("a") as stream:
        stream.write(json.dumps(value, ensure_ascii=False, default=str) + "\n")


def json_diff(a, b, path="$", out=None, limit=60):
    """Small structural diff: list of {path, a, b} (values truncated)."""
    out = [] if out is None else out
    if len(out) >= limit:
        return out
    if isinstance(a, dict) and isinstance(b, dict):
        for key in sorted(set(a) | set(b), key=str):
            if key not in a or key not in b:
                out.append({"path": f"{path}.{key}", "a": _short(a.get(key, "<absent>")), "b": _short(b.get(key, "<absent>"))})
            else:
                json_diff(a[key], b[key], f"{path}.{key}", out, limit)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append({"path": f"{path}[len]", "a": len(a), "b": len(b)})
        for index, (x, y) in enumerate(zip(a, b)):
            json_diff(x, y, f"{path}[{index}]", out, limit)
    elif a != b:
        out.append({"path": path, "a": _short(a), "b": _short(b)})
    return out


def _short(value, size=240):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    return text if len(text) <= size else text[:size] + f"...(+{len(text) - size})"


def mask_new_ids(a, b):
    """Replace UUID strings present on only one side with '<new-id>' (fresh rows)."""
    def ids(value, found):
        if isinstance(value, dict):
            for item in value.values():
                ids(item, found)
        elif isinstance(value, list):
            for item in value:
                ids(item, found)
        elif isinstance(value, str) and UUID.match(value):
            found.add(value)
        return found
    shared = ids(a, set()) & ids(b, set())
    def mask(value):
        if isinstance(value, dict):
            return {k: mask(v) for k, v in value.items()}
        if isinstance(value, list):
            return [mask(v) for v in value]
        if isinstance(value, str) and UUID.match(value) and value not in shared:
            return "<new-id>"
        return value
    return mask(a), mask(b)


def condense_call(body, response):
    """Human-sized view of one Jev/embedding call: question -> answer."""
    if response is None:
        return {"answers": None}
    if "vectors" in response:
        inputs = (body or {}).get("input", [])
        return {"inputs": [_short(t, 120) for t in inputs], "vectors": len(response["vectors"])}
    answers = (response.get("body") or {}).get("answers", {})
    view = {}
    for name, answer in answers.items():
        if not isinstance(answer, dict):
            view[name] = answer
        elif "noul" in answer:
            view[name] = {"noul": answer["noul"]}
        elif "probabilities" in answer:
            ranked = sorted(answer["probabilities"].items(), key=lambda kv: -kv[1])
            view[name] = {k: round(v, 3) for k, v in ranked[:4]}
        else:
            view[name] = {k: answer[k] for k in list(answer)[:4]}
    state = (body or {}).get("state", {})
    subject = state.get("candidate_fact") or state.get("narrative") or state.get("question")
    return {"subject": _short(subject, 160) if subject else None, "answers": view}


class Workspace:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.manifest_path = self.root / "manifest.json"
        if not self.manifest_path.is_file():
            raise WorkspaceError("E_WORKSPACE", f"not a stage workspace: {self.root}")
        self.manifest = load(self.manifest_path)
        self._calls = None

    # ---- manifest -------------------------------------------------------
    def save(self):
        tmp = self.manifest_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.manifest, ensure_ascii=False, indent=2) + "\n")
        os.replace(tmp, self.manifest_path)

    @property
    def unit_id(self):
        return self.manifest["unit_id"]

    def checkpoints(self):
        return self.manifest["checkpoints"]

    def checkpoint(self, ref):
        """Resolve a checkpoint id, or a stage name (latest successful of that stage)."""
        items = self.checkpoints()
        for item in items:
            if item["id"] == ref:
                return item
        matches = [item for item in items if item["stage"] == ref and item.get("ok", True)]
        if not matches:
            raise WorkspaceError("E_CHECKPOINT", f"unknown checkpoint or stage: {ref}")
        return matches[-1]

    def head(self):
        return self.checkpoint(self.manifest["head"])

    def dump_path(self, item):
        return self.root / item["dump"]

    def envelope(self, item):
        return load(self.root / item["envelope"]) if item.get("envelope") else None

    def add_checkpoint(self, stage, dump_src, envelope, *, parent, origin, ok=True, move=True):
        index = len(self.checkpoints())
        ident = f"c{index:03d}-{stage}"
        folder = self.root / "checkpoints" / ident
        folder.mkdir(parents=True)
        shutil.copyfile(dump_src, folder / "state.dump")
        dump_json(folder / "envelope.json", envelope)
        item = {"id": ident, "stage": stage, "parent": parent, "origin": origin, "ok": ok,
                "dump": str((folder / "state.dump").relative_to(self.root)),
                "sha256": file_sha(folder / "state.dump"),
                "envelope": str((folder / "envelope.json").relative_to(self.root)),
                "created": time.time()}
        self.manifest["checkpoints"].append(item)
        if move and ok:
            self.manifest["head"] = ident
        self.save()
        return item

    # ---- recorded model calls --------------------------------------------
    def calls(self):
        if self._calls is None:
            self._calls = {}
            index = self.root / "calls" / "index.jsonl"
            if index.exists():
                for line in index.read_text().splitlines():
                    row = json.loads(line)
                    self._calls[row["sha"]] = row
        return self._calls

    def response(self, sha):
        row = self.calls().get(sha)
        if not row:
            return None
        return load(self.root / row["response"])

    def request_body(self, sha):
        row = self.calls().get(sha)
        if not row or not row.get("body"):
            return None
        return load(self.root / row["body"])

    def store_call(self, sha, *, kind, role, body, response, stage, origin, model=None, at=None, charge=None):
        calls = self.root / "calls"
        if sha in self.calls():
            return self.calls()[sha]
        body_rel = response_rel = None
        if body is not None:
            dump_json(calls / "bodies" / f"{sha}.json", body)
            body_rel = f"calls/bodies/{sha}.json"
        dump_json(calls / "responses" / f"{sha}.json", response)
        response_rel = f"calls/responses/{sha}.json"
        row = {"sha": sha, "kind": kind, "role": role, "model": model, "stage": stage, "origin": origin,
               "at": at, "charge": charge, "body": body_rel, "response": response_rel}
        append_jsonl(calls / "index.jsonl", row)
        self.calls()[sha] = row
        return row

    def nearest(self, kind, role, body):
        """Most similar recorded body of the same kind (role preferred): sha + diff."""
        best = None
        for sha, row in self.calls().items():
            if row["kind"] != kind or not row.get("body"):
                continue
            other = self.request_body(sha)
            diff = json_diff(other, body, limit=400)
            score = (0 if row["role"] == role else 1, len(diff))
            if best is None or score < best[0]:
                best = (score, sha, diff)
        if best is None:
            return None
        return {"sha": best[1], "role": self.calls()[best[1]]["role"], "diff": best[2][:60]}

    # ---- adapter ----------------------------------------------------------
    def adapter(self):
        path = Path(self.manifest["adapter"])
        path = path if path.is_absolute() else Path(self.manifest["repo_root"]) / path
        spec = importlib.util.spec_from_file_location("stage_adapter_" + hashlib.sha1(str(path).encode()).hexdigest()[:8], path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module


class Transport:
    """Broker-shaped model port: exchange/http/encode/sdk. Replay first, live only if allowed."""

    def __init__(self, ws, run_dir, stage, *, mode="reuse", live=None, budget=None,
                 embed_model_id=None, embed_body_model=None, partition=None):
        from embedding_cache import VectorCache
        if mode not in ("reuse", "live"):
            raise WorkspaceError("E_MODE", "mode is reuse or live")
        if mode == "live" and (live is None or not budget):
            raise WorkspaceError("E_LIVE", "live mode needs a host live transport and an explicit budget")
        self.ws, self.run_dir, self.stage, self.mode = ws, Path(run_dir), stage, mode
        self.live, self.budget = live, dict(budget or {})
        self.used = {"jev": 0, "embedding": 0}
        self.cache = VectorCache(str(ws.root / "cache"))
        self.embed_model_id, self.embed_body_model = embed_model_id, embed_body_model
        # Host transport rule (e.g. split >3-question Jev bodies) must be mirrored for exact replay.
        self.partition = partition
        self.log = self.run_dir / "calls.jsonl"
        self.hits = self.misses = self.live_calls = 0

    def exchange(self, kind, body, role):
        if kind == "jev" and self.partition is not None:
            parts = self.partition(body)
            if parts:
                answers, cost, last = {}, 0.0, None
                for part in parts:
                    last = self.exchange(kind, part, role)["body"]
                    answers.update(last["answers"])
                    cost += float(last["usage"]["cost"])
                if set(answers) != set(body["questions"]):
                    raise WorkspaceError("E_PARTITION", "partitioned Jev call lost a question")
                return {"body": {"answers": answers, "model": last["model"], "provider": last["provider"],
                                 "usage": {"cost": self._sum_cost(parts, cost)}}}
        sha = body_sha(body)
        recorded = self.ws.response(sha)
        if recorded is not None:
            self.hits += 1
            append_jsonl(self.log, {"event": "hit", "kind": kind, "role": role, "sha": sha, "at": time.time()})
            return copy.deepcopy(recorded)
        self.misses += 1
        dump_json(self.run_dir / "misses" / f"{sha}.json", {"kind": kind, "role": role, "body": body}, exclusive=False)
        nearest = self.ws.nearest(kind, role, body)
        append_jsonl(self.log, {"event": "miss", "kind": kind, "role": role, "sha": sha,
                                "nearest": nearest and nearest["sha"], "diff": nearest and nearest["diff"][:12], "at": time.time()})
        if self.mode != "live":
            raise ReplayMiss(sha, kind, role, nearest)
        lane = "jev" if kind == "jev" else "embedding"
        if self.used[lane] >= int(self.budget.get(lane, 0)):
            raise WorkspaceError("E_BUDGET", f"live {lane} budget exhausted ({self.used[lane]})")
        self.used[lane] += 1
        result = self.live.exchange(kind, body, role)
        self.live_calls += 1
        self.ws.store_call(sha, kind=kind, role=role, body=body, response=result, stage=self.stage,
                           origin=str(self.run_dir.relative_to(self.ws.root)), model=body.get("model"), at=time.time())
        append_jsonl(self.log, {"event": "live", "kind": kind, "role": role, "sha": sha, "at": time.time()})
        return result

    def _sum_cost(self, parts, fallback):
        from decimal import Decimal
        total = Decimal(0)
        for part in parts:
            recorded = self.ws.response(body_sha(part))
            if recorded is None:
                return str(fallback)
            total += Decimal(str(recorded["body"]["usage"]["cost"]))
        return str(total)

    def http(self, request, **_):
        if request.full_url != JEV_URL or request.get_method() != "POST":
            raise WorkspaceError("E_HTTP", "only the typed Jev endpoint is routed")
        result = self.exchange("jev", json.loads(request.data), "active-ingestion")
        return io.BytesIO(json.dumps(result["body"], ensure_ascii=False).encode())

    def encode(self, texts, role="query"):
        unique = list(dict.fromkeys(texts))
        found = {t: self.cache.get(self.embed_model_id, role, t) for t in unique}
        missing = [t for t in unique if found[t] is None]
        if missing:
            result = self.exchange("embedding", {"model": self.embed_body_model, "input": missing}, role)
            self.cache.put_many(self.embed_model_id, role, missing, result["vectors"])
            found.update(zip(missing, result["vectors"]))
        append_jsonl(self.log, {"event": "encode", "role": role, "texts": len(unique), "cache_misses": len(missing), "at": time.time()})
        return [found[t] for t in texts]

    def sdk(self, role, packet):
        raise WorkspaceError("E_SDK", f"SDK role {role} is not replayable in a stage workspace run")

    def summary(self):
        return {"mode": self.mode, "hits": self.hits, "misses": self.misses, "live_calls": self.live_calls,
                "budget": self.budget, "used": self.used}


@contextlib.contextmanager
def no_egress():
    """Reuse runs must not reach any provider: refuse non-loopback Python sockets."""
    import socket
    real_connect, real_connect_ex = socket.socket.connect, socket.socket.connect_ex
    def allowed(sock, address):
        return sock.family == getattr(socket, "AF_UNIX", None) or (
            isinstance(address, tuple) and str(address[0]) in ("127.0.0.1", "::1", "localhost"))
    def connect(sock, address):
        if not allowed(sock, address):
            raise WorkspaceError("E_EGRESS", f"reuse run blocked network egress to {address!r}")
        return real_connect(sock, address)
    def connect_ex(sock, address):
        if not allowed(sock, address):
            raise WorkspaceError("E_EGRESS", f"reuse run blocked network egress to {address!r}")
        return real_connect_ex(sock, address)
    socket.socket.connect, socket.socket.connect_ex = connect, connect_ex
    try:
        yield
    finally:
        socket.socket.connect, socket.socket.connect_ex = real_connect, real_connect_ex


def _capture(fn, name, run_dir):
    """Record exceptions with traceback (run_step hides them) and re-raise."""
    if not callable(fn):
        return fn
    def wrapped(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except BaseException as exc:
            append_jsonl(Path(run_dir) / "errors.jsonl", {"port": name, "type": type(exc).__name__, "message": str(exc)[:2000],
                                                          "replay": getattr(exc, "nearest", None) is not None or isinstance(exc, ReplayMiss),
                                                          "traceback": traceback.format_exc()[-6000:]})
            raise
    return wrapped


# ---- commands -------------------------------------------------------------

def init(root, spec):
    """Create a workspace from existing run directories (spec dict, paths relative to repo_root)."""
    root = Path(root).resolve()
    if root.exists() and any(root.iterdir()):
        raise WorkspaceError("E_EXISTS", f"workspace already exists: {root}")
    repo = Path(spec["repo_root"]).resolve()
    resolve = lambda p: (Path(p) if Path(p).is_absolute() else repo / p)
    root.mkdir(parents=True, exist_ok=True)
    os.chmod(root, 0o700)
    manifest = {"version": 1, "name": spec["name"], "unit_id": spec["unit_id"], "repo_root": str(repo),
                "adapter": spec["adapter"], "evidence": spec.get("evidence", {}), "created": time.time(),
                "imported_from": [], "checkpoints": [], "head": None}
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    ws = Workspace(root)
    parent = None
    boundaries = []
    for item in spec["checkpoints"]:
        dump = resolve(item["dump"])
        steps = load(resolve(item["steps"]))
        envelope = [s for s in steps if s.get("stage") == item["stage"]][-1]
        added = ws.add_checkpoint(item["stage"], dump, envelope, parent=parent,
                                  origin=str(dump.relative_to(repo)), ok=bool(envelope.get("ok")))
        parent = added["id"]
        boundaries.append((dump.parent.resolve(), os.path.getmtime(dump), item["stage"]))
    imported = {"jev": 0, "embedding": 0, "bodies": 0}
    for run in spec.get("calls_from", []):
        run = resolve(run).resolve()
        rows = {}
        for line in (run / "trial-paid.jsonl").read_text().splitlines():
            row = json.loads(line)
            prev = rows.get(row["id"], {})
            rows[row["id"]] = {**prev, **row, "first_at": prev.get("first_at", row.get("at"))}
        bodies = {}
        for path in sorted(run.glob("request*.json")):
            value = load(path)
            bodies[body_sha(value["body"])] = (value["body"], value.get("role"))
        cuts = sorted((t, s) for d, t, s in boundaries if d == run)
        # Run dirs may carry a copied history prefix; calls before this run started are history.
        starts = [os.path.getmtime(run / n) for n in ("control.json", "financial-before.json") if (run / n).exists()]
        started = min(starts) if starts else None
        for row in rows.values():
            req = row.get("request") or {}
            result = run / str(row.get("result", ""))
            if row.get("state") != "done" or req.get("kind") not in ("jev", "embedding") or not result.is_file():
                continue
            at = row.get("first_at") or row.get("at")
            stage = next((s for t, s in cuts if at is not None and at <= t), "search" if cuts else "unknown")
            if started is not None and at is not None and at < started:
                stage = "history"
            if req["body_sha"] in ws.calls():
                continue
            body, role = bodies.get(req.get("body_sha"), (None, req.get("role")))
            ws.store_call(req["body_sha"], kind=req["kind"], role=role or req.get("role"), body=body,
                          response=load(result), stage=stage, origin=str(run.relative_to(repo)),
                          model=req.get("model"), at=at, charge=row.get("charge"))
            imported[req["kind"]] += 1
            imported["bodies"] += body is not None
        if (run / "cache").is_dir():
            (root / "cache").mkdir(exist_ok=True)
            for path in (run / "cache").glob("*.json"):
                target = root / "cache" / path.name
                if not target.exists():
                    shutil.copyfile(path, target)
        ws.manifest["imported_from"].append(str(run.relative_to(repo)))
    for stage, item in (spec.get("artifacts") or {}).items():
        source = resolve(item["dir"])
        for name in item["files"]:
            for path in sorted(source.glob(name)):
                if path.is_file():
                    target = root / "artifacts" / stage / path.name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(path, target)
    ws.manifest["imported_calls"] = imported
    ws.save()
    return {"workspace": str(root), "checkpoints": [c["id"] for c in ws.checkpoints()], "head": ws.manifest["head"],
            "calls": imported, "cache_vectors": len(list((root / "cache").glob("*.json"))) if (root / "cache").exists() else 0}


def _miss_body(run_dir, sha):
    path = Path(run_dir) / "misses" / f"{sha}.json"
    return load(path)["body"] if path.exists() else None


def state_summary(state):
    if not state:
        return None
    return {"status": state.get("status"), "entry_states": state.get("all_entry_states"),
            "routing": [(r["domain"], r["fact_index"]) for r in state.get("routing", [])],
            "canonicals": [{"alias": c["alias"], "text": c["text"], "revision": c["revision"], "active": c["active"]}
                           for c in state.get("canonicals", [])]}


def show(ws, target=None, *, checkpoint=None, call=None, role=None, full=False):
    calls = ws.calls()
    if call:
        matches = [sha for sha in calls if sha.startswith(call)]
        if len(matches) != 1:
            raise WorkspaceError("E_CALL", f"call prefix matches {len(matches)} calls")
        sha = matches[0]
        return {"call": calls[sha], "body": ws.request_body(sha), "response": ws.response(sha)}
    if role:
        return {"role": role, "calls": [{"sha": sha[:12], "stage": row["stage"], **condense_call(ws.request_body(sha), ws.response(sha))}
                                         for sha, row in calls.items() if row["role"] == role]}
    if target is None and checkpoint is None:
        by_stage = {}
        for row in calls.values():
            key = f"{row['stage']}:{row['kind']}:{row['role']}"
            by_stage[key] = by_stage.get(key, 0) + 1
        head = ws.head()
        return {"workspace": ws.manifest["name"], "unit_id": ws.unit_id, "head": head["id"],
                "head_state": state_summary((ws.envelope(head) or {}).get("after")),
                "checkpoints": [{"id": c["id"], "stage": c["stage"], "ok": c["ok"], "parent": c["parent"], "origin": c["origin"]}
                                for c in ws.checkpoints()],
                "recorded_calls": by_stage,
                "artifacts": {d.name: sorted(p.name for p in d.iterdir()) for d in sorted((ws.root / "artifacts").glob("*"))}
                if (ws.root / "artifacts").exists() else {},
                "runs": sorted(p.name for p in (ws.root / "runs").glob("*")) if (ws.root / "runs").exists() else []}
    item = ws.checkpoint(checkpoint or target)
    envelope = ws.envelope(item) or {}
    stage = item["stage"]
    origin_run = None
    if item["origin"].startswith("runs/"):
        origin_run = ws.root / Path(item["origin"]).parent
    if origin_run is not None and (origin_run / "calls.jsonl").exists():
        events = [json.loads(l) for l in (origin_run / "calls.jsonl").read_text().splitlines()]
        stage_calls = [{"event": e["event"], "sha": e["sha"][:12], "kind": e["kind"], "role": e["role"],
                        **condense_call(ws.request_body(e["sha"]) or _miss_body(origin_run, e["sha"]), ws.response(e["sha"]))}
                       for e in events if e["event"] in ("hit", "miss", "live")]
    else:
        stage_calls = [{"sha": sha[:12], "kind": row["kind"], "role": row["role"], **condense_call(ws.request_body(sha), ws.response(sha))}
                       for sha, row in calls.items() if row["stage"] == stage and not row["origin"].startswith("runs/")]
    view = {"checkpoint": item["id"], "stage": stage, "ok": envelope.get("ok"), "error": envelope.get("error"),
            "before": state_summary(envelope.get("before")), "after": state_summary(envelope.get("after")),
            "result": envelope.get("result") if full else _short(envelope.get("result"), 1500),
            "model_calls": stage_calls,
            "artifacts": sorted(p.name for p in (ws.root / "artifacts" / stage).glob("*")) if (ws.root / "artifacts" / stage).exists() else []}
    if origin_run is not None:
        for name in ("summary.json",):
            if (origin_run / name).exists():
                view["run"] = load(origin_run / name)
        if (origin_run / "errors.jsonl").exists():
            view["errors"] = [{k: v for k, v in json.loads(l).items() if k != "traceback" or full}
                              for l in (origin_run / "errors.jsonl").read_text().splitlines()]
    return view


def log(ws):
    head = ws.manifest["head"]
    return [{"id": c["id"], "stage": c["stage"], "ok": c["ok"], "parent": c["parent"], "head": c["id"] == head,
             "origin": c["origin"]} for c in ws.checkpoints()]


def restore(ws, ref):
    item = ws.checkpoint(ref)
    previous = ws.manifest["head"]
    ws.manifest["head"] = item["id"]
    ws.save()
    return {"head": item["id"], "previous": previous, "stage": item["stage"]}


def compare(ws, a, b, *, mask=True):
    left = (ws.envelope(ws.checkpoint(a)) or {}).get("after")
    right = (ws.envelope(ws.checkpoint(b)) or {}).get("after")
    if mask:
        left, right = mask_new_ids(left, right)
    diff = json_diff(left, right, limit=200)
    return {"a": a, "b": b, "masked_new_ids": mask, "same": not diff, "differences": diff}


def run(ws, op, *, mode="reuse", budget=None, query=None, data=None, move_head=True, live=None):
    """Restore head checkpoint into an owned DB, run one stage (or search), checkpoint the result."""
    import manual_control as mc
    if op not in RUN_OPS:
        raise WorkspaceError("E_STAGE", f"runnable operations: {RUN_OPS}")
    adapter = ws.adapter()
    head = ws.head()
    runs = ws.root / "runs"
    runs.mkdir(exist_ok=True)
    run_dir = runs / f"{len(list(runs.iterdir())):03d}-{op}"
    run_dir.mkdir()
    os.chmod(run_dir, 0o700)
    if mode == "live" and live is None:  # a trusted caller may inject an already approval-bound live transport
        live = adapter.live_transport(ws, run_dir, budget)
    transport = Transport(ws, run_dir, op, mode=mode, live=live, budget=budget,
                          embed_model_id=adapter.EMBED_MODEL_ID, embed_body_model=adapter.EMBED_BODY_MODEL,
                          partition=getattr(adapter, "partition", None))
    summary = {"op": op, "from": head["id"], "mode": mode, "started": time.time()}
    envelope = checkpoint = None
    try:
        guard = no_egress() if mode == "reuse" else contextlib.nullcontext()
        with guard, adapter.database(ws, ws.dump_path(head), run_dir) as (dsn, dump_to):
            restored = adapter.normalize(mc.inspect_state(dsn, ws.unit_id))
            expected = (ws.envelope(head) or {}).get("after")
            if expected is not None and restored != expected:
                raise WorkspaceError("E_RESTORE", "restored DB state differs from the head checkpoint envelope")
            if op == "search":
                if not query:
                    raise WorkspaceError("E_INPUT", "search needs --query")
                result = _capture(adapter.search, "search", run_dir)(ws, transport, dsn, query, run_dir)
                envelope = {"ok": True, "stage": "search", "query": query, "result": result}
            else:
                ports = adapter.bindings(ws, op, transport, dsn, run_dir)
                ports = {k: (_capture(v, k, run_dir) if callable(v) else v) for k, v in ports.items()}
                stage_data = {"work_unit_id": ws.unit_id, **(data or {})}
                envelope = adapter.normalize(mc.run_step(dsn, op, stage_data, **ports))
                dump_to(run_dir / "after.dump")
                checkpoint = ws.add_checkpoint(op, run_dir / "after.dump", envelope, parent=head["id"],
                                               origin=str((run_dir / "after.dump").relative_to(ws.root)),
                                               ok=bool(envelope.get("ok")), move=move_head)
                (run_dir / "after.dump").unlink()
    except BaseException as exc:
        summary["exception"] = {"type": type(exc).__name__, "message": str(exc)[:2000]}
        append_jsonl(run_dir / "errors.jsonl", {"port": "run", "type": type(exc).__name__, "message": str(exc)[:2000],
                                               "traceback": traceback.format_exc()[-6000:]})
        if not isinstance(exc, Exception):
            raise
    finally:
        summary.update(transport=transport.summary(), finished=time.time(),
                       checkpoint=checkpoint and checkpoint["id"], head=ws.manifest["head"])
        if envelope is not None:
            dump_json(run_dir / "envelope.json", envelope)
            summary["ok"] = bool(envelope.get("ok"))
            summary["error"] = envelope.get("error")
        else:
            summary["ok"] = False
        dump_json(run_dir / "summary.json", summary)
    view = {**summary, "run_dir": str(run_dir.relative_to(ws.root))}
    if envelope is not None and op != "search":
        view["before"] = state_summary(envelope.get("before"))
        view["after"] = state_summary(envelope.get("after"))
    elif envelope is not None:
        view["result"] = envelope["result"]
    if (run_dir / "errors.jsonl").exists():
        view["errors"] = [{k: v for k, v in json.loads(l).items() if k != "traceback"}
                          for l in (run_dir / "errors.jsonl").read_text().splitlines()]
    return view


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("init"); p.add_argument("workspace"); p.add_argument("--spec", required=True)
    p = sub.add_parser("show"); p.add_argument("workspace"); p.add_argument("target", nargs="?", help="stage name or checkpoint id")
    p.add_argument("--call"); p.add_argument("--role"); p.add_argument("--full", action="store_true")
    p = sub.add_parser("log"); p.add_argument("workspace")
    p = sub.add_parser("restore"); p.add_argument("workspace"); p.add_argument("checkpoint")
    p = sub.add_parser("compare"); p.add_argument("workspace"); p.add_argument("a"); p.add_argument("b")
    p.add_argument("--no-mask", action="store_true")
    p = sub.add_parser("run"); p.add_argument("workspace"); p.add_argument("op", choices=RUN_OPS)
    mode = p.add_mutually_exclusive_group(); mode.add_argument("--reuse", action="store_true", default=True)
    mode.add_argument("--live", action="store_true")
    p.add_argument("--max-jev", type=int, default=0); p.add_argument("--max-embedding", type=int, default=0)
    p.add_argument("--query"); p.add_argument("--keep-head", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            output = init(args.workspace, load(args.spec))
        else:
            ws = Workspace(args.workspace)
            if args.command == "show":
                output = show(ws, args.target, call=args.call, role=args.role, full=args.full)
            elif args.command == "log":
                output = log(ws)
            elif args.command == "restore":
                output = restore(ws, args.checkpoint)
            elif args.command == "compare":
                output = compare(ws, args.a, args.b, mask=not args.no_mask)
            else:
                budget = {"jev": args.max_jev, "embedding": args.max_embedding} if args.live else None
                output = run(ws, args.op, mode="live" if args.live else "reuse", budget=budget,
                             query=args.query, move_head=not args.keep_head)
        code = 0 if not isinstance(output, dict) or output.get("ok", True) else 1
    except WorkspaceError as exc:
        output, code = {"ok": False, "error": {"code": exc.code, "message": str(exc)}}, 2
    print(json.dumps(output, ensure_ascii=False, indent=2, default=str))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
