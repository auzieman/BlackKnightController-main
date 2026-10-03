#!/bin/sh
# Sourced ONLY after disk-guard.sh checks target MAC, R630 chassis and 16 GB RAM.
# Never run this file independently: fail() belongs to that hardware guard.
type fail >/dev/null 2>&1 || exit 1
perc=/bkc-perc/perccli64
jq=/bkc-perc/jq
receipt=/tmp/bkc-perc
mkdir -p "$receipt"
perc_run() {
 "$perc" "$@" J > "$receipt/last.json" 2> "$receipt/last.stderr" || fail 'PERC command failed; see /tmp/bkc-perc'
 "$jq" -e '.Controllers | length > 0 and all(.[]; ."Command Status".Status == "Success")' "$receipt/last.json" >/dev/null || fail 'PERC did not report success'
}
perc_check() {
 perc_run /call show all
 "$jq" -e -f /bkc-perc/perc-guard.jq "$receipt/last.json" >/dev/null || fail 'Expected one H730/H730P Mini with exactly one ST1200MM0088 SAS HDD; refusing RAID reset'
}
perc_check
cp "$receipt/last.json" "$receipt/before.json"
slot=$("$jq" -r '.Controllers[0]."Response Data"."PD LIST"[0]."EID:Slt"' "$receipt/before.json")
path="/c0/e${slot%:*}/s${slot#*:}"
# Record and check physical identity through configuration changes.
perc_run "$path" show all
cp "$receipt/last.json" "$receipt/drive-before.json"
serial=$("$jq" -er '[.. | objects | .SN? // empty | gsub("^ +| +$"; "")] | unique | select(length == 1 and .[0] != "") | .[0]' "$receipt/last.json") || fail 'Cannot identify physical disk serial'
vds=$("$jq" -r '.Controllers[0]."Response Data" | (."VD LIST" // []) | length' "$receipt/before.json")
if [ "$vds" -gt 0 ]; then
 perc_run /c0/vall del force
 cp "$receipt/last.json" "$receipt/delete-vds.json"
fi
perc_run /c0/fall show
foreign=$("$jq" -er '.Controllers[0]."Response Data"."Total foreign Drive Groups" | select(type == "number" and . >= 0)' "$receipt/last.json") || fail 'Cannot establish foreign configuration count'
if [ "$foreign" -gt 0 ]; then
 perc_run /c0/fall del
 cp "$receipt/last.json" "$receipt/delete-foreign.json"
fi
perc_check
state=$("$jq" -r '.Controllers[0]."Response Data"."PD LIST"[0].State' "$receipt/last.json")
case "$state" in
 JBOD) ;;
 UGood)
  perc_run /c0 set jbod=on
  perc_run "$path" set jbod
  ;;
 *) fail 'Disk is not unconfigured-good; refusing to force a bad/offline disk online';;
esac
perc_check
"$jq" -e --arg slot "$slot" '.Controllers[0]."Response Data" | (."VD LIST" // [] | length == 0) and (."PD LIST"[0] | .State == "JBOD" and ."EID:Slt" == $slot)' "$receipt/last.json" >/dev/null || fail 'Non-RAID verification failed'
cp "$receipt/last.json" "$receipt/after.json"
perc_run "$path" show all
"$jq" -e --arg sn "$serial" '[.. | objects | .SN? // empty | gsub("^ +| +$"; "")] | unique == [$sn]' "$receipt/last.json" >/dev/null || fail 'Physical disk identity changed'
printf 'PERC prepared: %s serial %s, Non-RAID/JBOD; configuration reset only, no media sanitization.\n' "$path" "$serial" > /tmp/bkc-perc.complete
udevadm settle || fail 'Device discovery failed'
sleep 3
