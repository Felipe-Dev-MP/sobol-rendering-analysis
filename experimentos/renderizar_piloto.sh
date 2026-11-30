#!/usr/bin/env bash
set -euo pipefail

saida=${1:?Informe uma pasta para os PFM gerados.}
rodada=${2:-piloto}
case "$rodada" in
  piloto) sementes=(1 2 3 4) ;;
  ampliada) sementes=({101..116}) ;;
  *) printf 'Rodada inválida: %s\n' "$rodada" >&2; exit 1 ;;
esac
mkdir -p "$saida"
g++ -std=gnu++17 -O2 renderizador/smallpt_pesquisa.cpp -o "$saida/smallpt_pesquisa.exe"

renderizar() {
  local metodo=$1 spp=$2 semente=$3 nome=$4
  if ! "$saida/smallpt_pesquisa.exe" "$metodo" "$spp" "$saida/$nome.pfm" 64 48 "$semente" 2>"$saida/$nome.log"; then
    cat "$saida/$nome.log" >&2
    return 1
  fi
  printf '%s\n' "$nome"
}

pids=()
if [[ "$rodada" == piloto ]]; then
  renderizar random 32768 1001 referencia_a &
  pids+=("$!")
  renderizar random 32768 2003 referencia_b &
  pids+=("$!")
fi

metodos=()
orcamentos=()
execucoes=()
for spp in 4096 1024 256; do
  for semente in "${sementes[@]}"; do
    for metodo in sobol lp mmd; do
      metodos+=("$metodo")
      orcamentos+=("$spp")
      execucoes+=("$semente")
    done
  done
done

trabalhadores=${TRABALHADORES_PILOTO:-12}
if [[ ! "$trabalhadores" =~ ^[1-9][0-9]*$ ]]; then
  printf 'TRABALHADORES_PILOTO deve ser um inteiro positivo.\n' >&2
  exit 1
fi
for ((worker=0; worker<trabalhadores && worker<${#metodos[@]}; worker++)); do
  (
    for ((i=worker; i<${#metodos[@]}; i+=trabalhadores)); do
      metodo=${metodos[i]} spp=${orcamentos[i]} semente=${execucoes[i]}
      renderizar "$metodo" "$spp" "$semente" "${metodo}_${spp}_${semente}"
    done
  ) &
  pids+=("$!")
done

resultado=0
for pid in "${pids[@]}"; do
  wait "$pid" || resultado=1
done
exit "$resultado"
