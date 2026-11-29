"""Prepara, executa sob autorização e verifica réplicas técnicas isoladas de T1."""
import argparse
import csv
import hashlib
import io
import json
import subprocess
from importlib import import_module
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PREPARE = import_module("preparar-incremento")
INVENTORY = import_module("congelar-expansao").inventory
IMAGE = PREPARE.base.IMAGE
FREEZE = "ef577158bc012d87784bbfab1b9ccb4ee80cf812"
BUNDLE = "evidencias/KAN-18/congelado-expansao-v1"
POSITIONS = (64, 75, 100, 4, 11, 26, 39, 46)
STARTUP = "linux/amd64 UTC; container novo; cache Maven semeado pela imagem; estado novo por primeiro pai"
CLOCK = "/proc/uptime; monotonic boot time; resolution 10 ms"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def blob(name):
    return subprocess.check_output(["git", "show", f"{FREEZE}:{BUNDLE}/{name}"], cwd=ROOT)


def frozen(pos):
    require(pos in POSITIONS, f"Posição fora do escopo: {pos}")
    manifest = json.loads(blob("manifesto.json"))
    revision = manifest["revisoes"][f"posicao-{pos:03d}"]
    raw = blob("rankings.csv")
    require(digest(raw) == manifest["saidas_sha256"]["rankings.csv"], "Hash do ranking diverge")
    ids = [row["test_id"] for row in csv.DictReader(io.StringIO(raw.decode()))
           if row["commit_sha"] == revision["sha"]]
    require(len(ids) == len(set(ids)) == revision["selecionados"] and
            digest("".join(method + "\n" for method in sorted(ids)).encode()) ==
            revision["sha256_conjuntos"]["t1"], "Conjunto congelado diverge")
    return revision, set(ids)


def write(path, content):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(content, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def runner_source():
    raw = (HERE / "medir-reuso.sh").read_text(encoding="utf-8-sig")
    environment = raw.split("\nmkdir /work", 1)[0]
    helpers = raw.split("\nunpack() {", 1)[1].split("\ntest_maven() (", 1)[0]
    return (environment + "\nunpack() {" + helpers + "\n" +
            (HERE / "coletar-custo-replica.sh").read_text(encoding="utf-8-sig"))


def stage(pos, upstream, out):
    revision, _ = frozen(pos)
    PREPARE.main(upstream, out, targets=(pos,), runner="coletar-custo-replica.sh",
                 reanchor=True, executar=False)
    (out / "rodar.sh").write_text(runner_source(), encoding="utf-8", newline="\n")
    (out / "position").write_text(str(pos) + "\n", encoding="utf-8")
    inputs = {p.relative_to(out).as_posix(): digest(p.read_bytes())
              for p in sorted(out.rglob("*")) if p.is_file()}
    write(out / "plano.json", {"position": pos, "sha": revision["sha"], "parent": revision["pai"],
                              "freeze": FREEZE, "image": IMAGE, "startup": STARTUP,
                              "clock": CLOCK, "inputs": inputs})


def checked_plan(out):
    raw = (out / "plano.json").read_bytes()
    plan = json.loads(raw)
    pos = plan["position"]
    revision, ids = frozen(pos)
    require((plan["sha"], plan["parent"], plan["freeze"], plan["image"],
             plan["startup"], plan["clock"]) ==
            (revision["sha"], revision["pai"], FREEZE, IMAGE, STARTUP, CLOCK),
            "Plano incompatível com o congelamento")
    require((out / "position").read_text().strip() == str(pos) and
            (out / "rodar.sh").read_bytes() == runner_source().encode("utf-8") and
            (out / str(pos) / "sha").read_text().strip() == revision["sha"] and
            (out / f"{pos}.parent").read_text().strip() == revision["pai"] and
            {"rodar.sh", "DescobertaT0.java", "position", f"{pos}.parent", f"{pos}/sha",
             f"{pos}.tar", f'{revision["pai"]}.tar'} <= plan["inputs"].keys() and
            all(digest((out / name).read_bytes()) == value for name, value in plan["inputs"].items()),
            "Entradas do plano divergentes")
    return plan, digest(raw), ids


def output_hashes(out, pos):
    names = ["tempos.csv", *(f"{pos}/{name}" for name in (
        "metodos.tsv", "jdeps.txt", "classes.txt", "expanded-roots.txt", "selected.ids"))]
    if pos != 100:
        names.extend(f"{pos}/{name}" for name in ("alvo.log", "alvo.excludes", "pai.log"))
    return {name: digest((out / name).read_bytes()) for name in names}


def execute(out):
    plan, plan_hash, _ = checked_plan(out)
    require(not (out / "tempos.csv").exists() and not (out / "recibo.json").exists(),
            "Tentativa já iniciada; prepare outro diretório")
    inspected = json.loads(subprocess.check_output(["docker", "image", "inspect", IMAGE]))[0]
    require((inspected["Id"], inspected["Os"], inspected["Architecture"]) ==
            (IMAGE, "linux", "amd64"), "Imagem local divergente")
    subprocess.run(["docker", "run", "--rm", "--pull", "never", "--platform", "linux/amd64",
                    "--mount", f"type=bind,source={out},target=/out", IMAGE, "sh", "/out/rodar.sh"],
                   check=True)
    write(out / "recibo.json", {"plan_sha256": plan_hash, "image": inspected["Id"],
                              "platform": "linux/amd64",
                              "outputs": output_hashes(out, plan["position"])})


def timing(rows, pos):
    phases = (["arvore_fallback", "inventario_jdeps", "fallback"] if pos == 100 else
              ["inicializacao", "arvore", "dirts", "selo", "inventario_jdeps", "selecao", "expansao"])
    require([r["phase"] for r in rows] == ["startup", *phases, "materializacao"],
            "Fases ausentes, duplicadas ou fora de ordem")
    intervals = [(int(r["start_ns"]), int(r["end_ns"])) for r in rows]
    previous = 0
    for (start, end), row in zip(intervals, rows):
        require(0 < start <= end and previous <= start,
                "Relógio não monotônico")
        require(start % 10000000 == end % 10000000 == 0 and row["rc"] == "0",
                "Resolução ou retorno da fase inválido")
        previous = end
    phases = {row["phase"]: {"start_ns": start, "end_ns": end, "duration_ns": end - start}
              for row, (start, end) in zip(rows, intervals)}
    elapsed = intervals[-1][1] - intervals[0][0]
    return elapsed, phases, elapsed - sum(phase["duration_ns"] for phase in phases.values())


def exact_selection(emitted, derived, expected):
    require(len(emitted) == len(set(emitted)) and set(emitted) == derived == expected,
            "IDs selecionados divergem do congelamento")


def verify(out, report):
    plan, plan_hash, expected = checked_plan(out)
    pos = plan["position"]
    receipt = json.loads((out / "recibo.json").read_bytes())
    require(receipt == {"plan_sha256": plan_hash, "image": IMAGE, "platform": "linux/amd64",
                        "outputs": output_hashes(out, pos)}, "Recibo divergente")
    with (out / "tempos.csv").open(newline="") as stream:
        elapsed, phases, between = timing(list(csv.DictReader(stream)), pos)
    target = out / str(pos)
    roots = set((target / "expanded-roots.txt").read_text().splitlines())
    catalog = INVENTORY(target / "metodos.tsv")
    emitted = (target / "selected.ids").read_text().splitlines()
    exact_selection(emitted, {method for method, root in catalog.items() if root in roots}, expected)
    write(report, {"state": "technical_replica", "historical_available_at": None,
                   "position": pos, "commit_sha": plan["sha"], "first_parent": plan["parent"],
                   "freeze": FREEZE, "image": IMAGE, "startup": STARTUP, "clock": CLOCK,
                   "phase": "selection", "duration_ns": elapsed, "phases": phases,
                   "between_phases_ns": between, "selected": len(expected),
                   "plan_sha256": plan_hash, "outputs_sha256": receipt["outputs"]})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    prep = commands.add_parser("preparar")
    prep.add_argument("position", type=int, choices=POSITIONS)
    prep.add_argument("upstream", type=Path)
    prep.add_argument("out", type=Path)
    run = commands.add_parser("executar")
    run.add_argument("out", type=Path)
    check = commands.add_parser("verificar")
    check.add_argument("out", type=Path)
    check.add_argument("report", type=Path)
    args = parser.parse_args()
    if args.action == "preparar":
        stage(args.position, args.upstream.resolve(), args.out.resolve())
    elif args.action == "executar":
        execute(args.out.resolve())
    else:
        verify(args.out.resolve(), args.report.resolve())
