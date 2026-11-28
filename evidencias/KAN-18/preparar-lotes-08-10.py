"""Stage and execute KAN-18 Lotes 08 (86..95), 09 (51..57) e 10 (97..99) na imagem local kan18-dirts."""
import subprocess
import sys
from importlib import import_module
from pathlib import Path

DEFAULT_IMAGE = "test-prioritization/commons-lang:kan18-dirts"
LOT_TARGETS = {
    "08": tuple(range(86, 96)),
    "09": tuple(range(51, 58)),
    "10": tuple(range(97, 100)),
}


def main(lote, upstream, out, image=DEFAULT_IMAGE):
    if lote not in LOT_TARGETS:
        raise SystemExit(f"Lote invalido: {lote} (esperado: 08, 09 ou 10)")
    image_id = subprocess.check_output(
        ["docker", "image", "inspect", "--format", "{{.Id}}", image],
        text=True,
    ).strip()
    base = import_module("preparar-reuso")
    base.IMAGE = image_id
    inc = import_module("preparar-incremento")
    inc.main(upstream, out, targets=LOT_TARGETS[lote], adaptar=True)
    (out / "image-id.txt").write_text(image_id + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) not in (3, 4):
        raise SystemExit("Uso: preparar-lotes-08-10.py <08|09|10> <upstream.git> <saida> [imagem]")
    lote = args[0]
    upstream, out = Path(args[1]).resolve(), Path(args[2]).resolve()
    image = args[3] if len(args) == 4 else DEFAULT_IMAGE
    main(lote, upstream, out, image=image)
