# Personal build (Galaxy Tab S7 on a One UI 9 port, 2026-12-04, session a392d42d): ColorOS's brightness never reached
# the panel (its slider asked 4348 and 7969, panel0-backlight stayed at 50 of 462: the Android 10 composer takes no
# brightness and nothing else writes the node). The bridge copies the guest's brightness to the node, forced (no
# watch: the node never sits at 0 here, so the watch would never take over). ONEOS_GUEST_BL_BRIDGE=0: off.
if [ "${ONEOS_PROFILE:-}" = tab-s7-port ] && [ $LEDBL = 0 ] && [ -w "$BL/brightness" ] && [ "${ONEOS_GUEST_BL_BRIDGE:-1}" != 0 ]; then
    case "$BLMAX" in
        ''|*[!0-9]*) echo "[Pivoted Root] Backlight: Tab S7 port, no max_brightness on $BL; no bridge" ;;
        *) BRIDGE=1; ONEOS_GUEST_BL_BRIDGE=force; export ONEOS_GUEST_BL_BRIDGE
           echo "[Pivoted Root] Backlight: Tab S7 port, the bridge copies ColorOS's brightness to $BL (max $BLMAX)" ;;
    esac
fi
