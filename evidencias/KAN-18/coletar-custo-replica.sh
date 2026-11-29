# Executado após as funções compartilhadas de medir-reuso.sh.
set -eu
export LC_ALL=C TZ=UTC

# /proc/uptime usa o relógio monotônico do kernel com resolução de 10 ms.
now() {
    awk '{split($1, a, "."); printf "%s%02d0000000\n", a[1], a[2]}' /proc/uptime
}
time_step() {
    phase=$1
    shift
    start=$(now)
    rc=0
    "$@" || rc=$?
    end=$(now)
    printf '%s,%s,%s,%s\n' "$phase" "$start" "$end" "$rc" >> /out/tempos.csv
    return "$rc"
}
startup() {
    mkdir /work &&
    cp -a /opt/dirts-maven /maven-cache
}
init_parent() (
    unpack "$parent" /work/source && cd /work/source &&
    select_dirts "$dir/pai" /maven-cache && seal_state "$parent"
)
prepare_stable() (
    work=$1
    target=$2
    first_parent=$3
    cd "$work/source" && valid_state "$first_parent" || exit 1
    cd "$work" && mkdir source-clean && unpack "$target" source-clean || exit 1
    test ! -e source-clean/.dirts && test ! -L source-clean/.dirts || exit 1
    mv source source-parent && mv source-clean source &&
    mv source-parent/.dirts source/.dirts &&
    cd source && valid_state "$first_parent"
)
materialize() {
    awk -F '\t' 'FILENAME==ARGV[1] { included[$1]=1; next }
        FNR>1 { gsub(/^"|"$/, "", $1); gsub(/^"|"$/, "", $2);
                gsub(/^"|"$/, "", $4); gsub(/^"|"$/, "", $5);
                if ($1 in included) print $2 "#" $4 "(" $5 ")" }' \
        "$dir/expanded-roots.txt" "$dir/metodos.tsv" > "$dir/selected.ids"
}

pos=$(cat /out/position)
dir=/out/$pos
parent=$(cat "/out/$pos.parent")
sha=$(cat "$dir/sha")
printf 'phase,start_ns,end_ns,rc\n' > /out/tempos.csv
time_step startup startup
if [ "$pos" = 100 ]; then
    test -f "$dir/unsupported"
    time_step arvore_fallback unpack "$pos" /work/source
    cd /work/source
    time_step inventario_jdeps discover "$dir" > "$dir/descoberta.log" 2>&1
    time_step fallback cp "$dir/classes.txt" "$dir/expanded-roots.txt"
else
    test ! -f "$dir/unsupported"
    time_step inicializacao init_parent
    time_step arvore prepare_stable /work "$pos" "$parent"
    cd /work/source
    time_step dirts select_dirts "$dir/alvo" /maven-cache
    time_step selo seal_state "$sha"
    time_step inventario_jdeps discover "$dir" > "$dir/descoberta.log" 2>&1
    time_step selecao validate_output "$dir" "$dir/alvo.excludes" "$dir/alvo.log"
    time_step expansao expand_roots "$dir"
fi
time_step materializacao materialize
