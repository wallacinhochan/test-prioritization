"""Run the prepared gap windows one at a time on the authorized Docker host."""
import json
import subprocess
import sys
from pathlib import Path

WINDOWS = ("5-10", "12-14", "16-25", "27-38", "40-41", "43-45")


def main(root, image, windows):
    plan = root / "execucao-lacunas.jsonl"
    assert windows == tuple(sorted(set(windows), key=WINDOWS.index))
    resolved = subprocess.check_output(["docker", "image", "inspect", "--format", "{{.Id}}", image],
                                       text=True).strip()
    for window in windows:
        stage = root / f"lacunas-{window}"
        assert (stage / "rodar.sh").is_file() and not (stage / "tempos.csv").exists(), stage
        path = stage / "image-id.txt"
        path.write_text(resolved + "\n", encoding="utf-8", newline="\n")
        command = ["docker", "run", "--rm", "--pull", "never", "--platform", "linux/amd64",
                   "--name", f"kan18-t1-lacunas-{window}",
                   "--mount", f"type=bind,source={stage.resolve()},target=/out",
                   resolved, "sh", "/out/rodar.sh"]
        print(f"Iniciando {window}", flush=True)
        with (stage / "docker.log").open("wb") as log:
            completed = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
        with plan.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps({"window": window, "image": resolved, "returncode": completed.returncode}) + "\n")
        print(f"Encerrado {window}, retorno {completed.returncode}", flush=True)
        if completed.returncode in (125, 126, 127):
            raise SystemExit(completed.returncode)


if __name__ == "__main__":
    root, image, *windows = sys.argv[1:]
    main(Path(root).resolve(), image, tuple(windows) or WINDOWS)
