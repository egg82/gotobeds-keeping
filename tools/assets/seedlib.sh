# shellcheck shell=bash
# Pure helpers for seed.sh (sourced; no cluster, no side effects). A "probe" is the text PROBE prints for a volume
# root: "tree <kind> <files> <bytes>" or "absent <kind>" per kind, then "top <name>" per top-level entry.

# Run as `sh -c "$PROBE" _ <root> <kind>...` locally or in the seed pod's shell (busybox: find, wc, awk only).
# shellcheck disable=SC2016,SC2034  # the program is for the pod's shell; seed.sh uses it
PROBE='
  root=$1; shift
  for d in "$@"; do
    if [ -d "$root/$d" ]; then
      echo "tree $d $(find "$root/$d" -type f | wc -l) $(find "$root/$d" -type f -exec wc -c {} + | awk "\$2 != \"total\" {s+=\$1} END{print s+0}")"
    else
      echo "absent $d"
    fi
  done
  for e in $(ls -A "$root"); do echo "top $e"; done'

# The kinds in a cut set: its subdirectories, one per line.
local_kinds() {
  find "$1" -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | sort
}

# refuse_downgrade <force> <volume probe> <set probe>: prints each kind whose volume holds more files than the new
# set, and returns 1 (refuse) unless force is 1. A kind absent from the volume holds none.
refuse_downgrade() {
  local force=$1 volume=$2 want=$3 kind name vf wf over=0
  local -A held
  while read -r kind name vf _; do [ "$kind" = tree ] && held[$name]=$vf; done <<<"$volume"
  while read -r kind name wf _; do
    [ "$kind" = tree ] || continue
    if [ "${held[$name]:-0}" -gt "$wf" ]; then
      echo "kind=$name volume_files=${held[$name]} set_files=$wf"
      over=1
    fi
  done <<<"$want"
  [ "$over" = 0 ] || [ "$force" = 1 ]
}

# verify_set <set probe> <volume probe>: prints one line per kind of the set and returns 1 unless every kind's file
# count and byte total on the volume equals the set's. A kind missing from the volume counts as a mismatch.
verify_set() {
  local want=$1 got=$2 kind name f b ok=0
  local -A gf gb
  while read -r kind name f b; do [ "$kind" = tree ] && { gf[$name]=$f; gb[$name]=$b; }; done <<<"$got"
  while read -r kind name f b; do
    [ "$kind" = tree ] || continue
    if [ "${gf[$name]:-}" = "$f" ] && [ "${gb[$name]:-}" = "$b" ]; then
      echo "kind=$name result=ok files=$f bytes=$b"
    else
      echo "kind=$name result=mismatch set_files=$f set_bytes=$b volume_files=${gf[$name]:-none} volume_bytes=${gb[$name]:-none}"
      ok=1
    fi
  done <<<"$want"
  return "$ok"
}

# extra_entries <set kinds, one per line> <volume probe>: top-level volume entries that are not a kind of the set.
extra_entries() {
  local kinds=$1 probe=$2 kind name
  while read -r kind name; do
    [ "$kind" = top ] || continue
    [ "$name" = manifest.json ] || grep -Fx -- "$name" <<<"$kinds" >/dev/null || echo "$name"
  done <<<"$probe"
}
