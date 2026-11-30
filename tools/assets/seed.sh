#!/usr/bin/env bash
# Copy a cut asset set (python -m assets) onto each site's assets volume and prove it arrived: per kind, the file
# count and total bytes on the volume must equal the set's, or this exits non-zero.
#
#   ASSETS_OUT=<cut dir> JOB_MANIFEST=<seed Job manifest> SITES="site-a site-b" tools/assets/seed.sh [--dry-run] [--force]
#
# Needs (env): ASSETS_OUT, the directory holding the kinds and manifest.json; JOB_MANIFEST, the cluster repo's seed Job
# (applied by hand because Flux must not run it; its pod is the volume's only writer, the app mounts it read-only);
# SITES (kubeconfig context names, space-separated) or KUBE_CONTEXT (one). Optional: NAMESPACE (gotobeds), JOB_NAME
# (seed-assets), VOLUME_PATH (the volume's mount in the Job's pod, /to). The Job's pod must stay up until /tmp/done
# exists, so the Job completes only after the check passed. Sites are seeded in order and the run stops at the first
# failure.
#
# It refuses to overwrite a volume when any kind already holds more files than the new set (the volume would be
# replaced by an older or smaller tree). --force overrides that, and then clears each kind's directory on the volume
# before copying, so the volume ends equal to the set. --dry-run runs every local check and `kubectl apply
# --dry-run=client`, and sends nothing. Reseeding without --force overwrites and never deletes, so a file left on the
# volume that the set lacks makes the check fail.
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
# shellcheck source=seedlib.sh
source "$here/seedlib.sh"

ns=${NAMESPACE:-gotobeds}
job=${JOB_NAME:-seed-assets}
vol=${VOLUME_PATH:-/to}
assets=${ASSETS_OUT:?ASSETS_OUT must name the cut set (the directory python -m assets wrote)}
manifest=${JOB_MANIFEST:?JOB_MANIFEST must name the seed Job manifest in the cluster repo}
dry=0 force=0
for arg in "$@"; do
  case "$arg" in
    --dry-run) dry=1 ;;
    --force) force=1 ;;
    *) echo "usage: seed.sh [--dry-run] [--force]" >&2; exit 2 ;;
  esac
done
read -r -a sites <<<"${SITES:-${KUBE_CONTEXT:?SITES (or KUBE_CONTEXT) must name the sites to seed}}"

ctx=
kube() { kubectl --context "$ctx" -n "$ns" "$@"; }
log() { echo "ts=$(date -u +%Y-%m-%dT%H:%M:%SZ) tool=seed_assets context=${ctx:-none} namespace=$ns $*"; }
die() { log "event=failed reason=\"$*\" duration_s=$SECONDS"; exit 1; }

command -v kubectl >/dev/null || die "kubectl not on PATH"
[ -d "$assets" ] || die "ASSETS_OUT is not a directory"
[ -f "$assets/manifest.json" ] || die "no manifest.json in the cut set: run python -m assets first"
[ -f "$manifest" ] || die "job manifest missing"
mapfile -t kinds < <(local_kinds "$assets")
[ "${#kinds[@]}" -gt 0 ] || die "the cut set has no kinds"
want=$(sh -c "$PROBE" _ "$assets" "${kinds[@]}")
files=0 bytes=0
while read -r kind name f b; do
  [ "$kind" = tree ] || continue
  [ "$f" -gt 0 ] || die "kind $name has no files"
  files=$((files + f)) bytes=$((bytes + b))
done <<<"$want"
kinds_text=$(printf '%s\n' "${kinds[@]}")

seed_site() {
  local contexts have after bad out line
  contexts=$(kubectl config get-contexts -o name)
  grep -Fx -- "$ctx" <<<"$contexts" >/dev/null || die "no kubeconfig context $ctx"
  kube get namespace "$ns" >/dev/null 2>&1 || die "cluster unreachable or no namespace $ns"
  log "event=start kinds=${#kinds[@]} files=$files bytes=$bytes dry_run=$dry force=$force"
  if [ "$dry" = 1 ]; then
    kube apply --dry-run=client -f "$manifest" >/dev/null || die "manifest does not apply"
    log "event=finish dry_run=1 duration_s=$SECONDS"
    return 0
  fi

  trap 'kube delete job "$job" --ignore-not-found --wait=false >/dev/null 2>&1 || true' EXIT
  kube delete job "$job" --ignore-not-found --wait=true >/dev/null
  kube apply -f "$manifest" >/dev/null
  kube wait --for=condition=Ready pod -l "job-name=$job" --timeout=120s >/dev/null || die "pod never became ready"

  have=$(kube exec "job/$job" -- sh -c "$PROBE" _ "$vol" "${kinds[@]}") || die "could not read the volume"
  if ! out=$(refuse_downgrade "$force" "$have" "$want"); then
    die "refusing to overwrite a fuller volume ($(tr '\n' ' ' <<<"$out")); --force clears it first"
  fi
  [ -z "$out" ] || log "event=forced $(tr '\n' ' ' <<<"$out")"
  while read -r name; do log "event=warn extra_top_level_entry=$name"; done < <(extra_entries "$kinds_text" "$have")
  if [ "$force" = 1 ]; then
    for k in "${kinds[@]}"; do kube exec "job/$job" -- rm -rf "${vol:?}/$k" || die "could not clear $k"; done
  fi

  tar -C "$assets" -cf - "${kinds[@]}" manifest.json | kube exec -i "job/$job" -- tar -C "$vol" -xf - || die "copy failed"
  after=$(kube exec "job/$job" -- sh -c "$PROBE" _ "$vol" "${kinds[@]}") || die "could not read the volume"
  bad=0
  out=$(verify_set "$want" "$after") || bad=1
  while read -r line; do log "event=verify $line"; done <<<"$out"
  [ "$bad" = 0 ] || die "a kind on the volume does not match the set"

  kube exec "job/$job" -- touch /tmp/done
  kube wait --for=condition=Complete "job/$job" --timeout=120s >/dev/null || die "job did not complete"
  log "event=finish files=$files bytes=$bytes duration_s=$SECONDS"
}

for site in "${sites[@]}"; do
  ctx=$site
  ( seed_site )
  log "event=site_result result=ok"
done
