# Seleção cronológica das lacunas, com controle por âncora e registro por alvo.
printf 'fase,ns,rc\n' > /out/tempos.csv
mkdir /work/state

control_anchor() (
    pos=$1
    parent=$2
    dir=/out/$pos
    cd /work/state
    cp -a .dirts "/work/backup-estado-$pos"
    control_rc=0
    select_dirts "$dir/controle-pai" /maven-cache || control_rc=$?
    mv .dirts "/work/estado-controle-$pos"
    mv "/work/backup-estado-$pos" .dirts
    valid_state "$parent" || exit 1
    [ "$control_rc" = 0 ] && grep -Fx 'DIRTS included: []' "$dir/controle-pai.log"
)

checkpoint() (
    pos=$1
    sha=$2
    cd /work/state
    valid_state "$sha" || exit 1
    tar -cf "/out/estado-$pos.tar" .dirts
    cp /work/state.sha "/out/estado-$pos.sha"
    cp /work/state.hashes "/out/estado-$pos.hashes"
)

while IFS= read -r pos; do
    dir=/out/$pos
    sha=$(cat "$dir/sha")
    parent=$(cat "/out/$pos.parent")
    fallback=
    continuity=incremental
    if [ -e "$dir/unsupported" ]; then
        fallback=diff_nao_suportado
    fi
    if [ -z "$fallback" ] && ! (cd /work/state && valid_state "$parent"); then
        continuity=reancorado_primeiro_pai
        mv /work/state "/work/antes-da-ancora-$pos"
        if ! time_step "reconstrucao_$pos" initialize "$parent" "$dir/pai" /maven-cache ||
           ! time_step "controle_sem_diff_$pos" control_anchor "$pos" "$parent"; then
            fallback=ancora_ou_controle_invalido
        fi
    fi
    if [ -z "$fallback" ]; then
        if time_step "arvore_reuso_$pos" prepare_target "$pos"; then
            cp /work/state.hashes "$dir/estado-pai.hashes"
            cd /work/source
            if time_step "dirts_$pos" select_dirts "$dir/continuo" /maven-cache &&
               time_step "selo_$pos" seal_state "$sha"; then
                cp /work/state.hashes "$dir/continuo.hashes"
            else
                fallback=dirts_invalido
            fi
        else
            fallback=estado_invalido
        fi
    fi
    if [ ! -f /work/source/pom.xml ]; then
        time_step "arvore_fallback_$pos" unpack "$pos" /work/source
    fi
    cd /work/source
    available=true
    if ! time_step "inventario_jdeps_$pos" discover "$dir" > "$dir/descoberta.log" 2>&1; then
        fallback=inventario_ou_grafo_indisponivel
        available=false
    elif [ -z "$fallback" ]; then
        if ! time_step "selecao_$pos" validate_output "$dir" "$dir/continuo.excludes" "$dir/continuo.log" ||
           ! time_step "expansao_$pos" expand_roots "$dir"; then
            fallback=selecao_invalida
        fi
    fi
    printf '%s\n' "$fallback" > "$dir/fallback"
    if [ "$available" = false ]; then
        continuity=indisponivel
        control=coleta_incompleta
    elif [ -n "$fallback" ]; then
        continuity=fallback
        control=fallback_integral
        cp "$dir/classes.txt" "$dir/expanded-roots.txt"
    else
        control=selo_e_saida_validados
    fi
    printf '%s\n' "$continuity" > "$dir/continuidade"
    printf '%s\n' "$control" > "$dir/controle.status"
    cd /work
    mv /work/state "/work/old-state-$pos"
    mv /work/source /work/state
    if [ -n "$fallback" ]; then
        rm -f /work/state.sha
    else
        checkpoint "$pos" "$sha"
    fi
done < /out/targets.txt
