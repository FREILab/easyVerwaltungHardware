#!/usr/bin/env bash
# Erzeugt die Antennen-Footprints fuer das RFID-Board mit KiCoil,
# wendet die notwendigen KiCad-Nachbearbeitungen (net_tie, exclude_from_bom,
# Keepout-Notch, 4-Layer-Via) automatisch an und verifiziert Induktivitaet
# (3D-Neumann) sowie Matching (NXP AN11246).
#
# KiCoil braucht Python >= 3.13. KiCads mitgelieferter Interpreter ist 3.9,
# deshalb laeuft das hier in einer eigenen Umgebung ausserhalb von KiCad.
# Beim ersten Aufruf wird sie angelegt, danach wiederverwendet.
set -euo pipefail
cd "$(dirname "$0")"

VENV="${KICOIL_VENV:-$HOME/.cache/kicoil-venv}"
PY313="${PYTHON313:-/opt/homebrew/bin/python3.13}"

if [ ! -x "$VENV/bin/kicoil" ]; then
    echo "== Richte KiCoil-Umgebung in $VENV ein"
    "$PY313" -m venv "$VENV"
    "$VENV/bin/pip" install -q --disable-pip-version-check kicoil
fi
KICOIL="$VENV/bin/kicoil"
PY="$VENV/bin/python"
export MPLCONFIGDIR="${MPLCONFIGDIR:-/tmp/mpl_cache_kicoil}"
mkdir -p "$MPLCONFIGDIR"

# Freie Flaeche auf dem RFID-Board und Randabstand des Kupfers zur
# Platinenkante. Daraus folgt die Kontur; alles Weitere haengt daran.
AREA_W=50
AREA_H=50
EDGE=0.5
RADIUS=5           # Eckradius der Kontur
START=right-bottom # Lage des Abgriffs: bottom, bottom-right, right-bottom, ...

# Wicklungsparameter. Die Steigung trace+clearance gilt KiCoil als
# Mindestabstand: die Ringbreite muss turns * (trace + clearance) sein.
TRACE=1.0
CLEAR=0.5
TURNS=(3 4 5)

# Konturmass ist die Mittellinie der aeussersten Windung, deshalb halbe
# Leiterbreite und Randabstand abziehen.
read -r SHAPE_W SHAPE_H < <("$PY" -c "
print($AREA_W - 2*$EDGE - $TRACE, $AREA_H - 2*$EDGE - $TRACE)")

COMMON=(--trace-width "$TRACE" --clearance "$CLEAR" --single-layer
        --keepout-margin 3)

# KiCoils SVG-Import versteht nur Polygone, die Rundungen werden deshalb
# hier schon aufgeloest (siehe shape_svg.py).
"$PY" shape_svg.py rounded-rect contour.svg \
    --width "$SHAPE_W" --height "$SHAPE_H" --radius "$RADIUS" --start "$START"

gen() {           # gen <windungen>
    local turns="$1"
    local name="${AREA_W}x${AREA_H}_${turns}T"
    local annular
    annular=$("$PY" -c "print($turns * ($TRACE + $CLEAR))")
    echo "== NFC_Loop_$name  ($turns Windungen, Ringbreite $annular mm)"
    "$KICOIL" --turns "$turns" "${COMMON[@]}" --footprint-name "NFC_Loop_$name" \
        svg --annular-width "$annular" contour.svg "NFC_Loop_$name.kicad_mod" 2>/dev/null
    "$PY" postprocess_and_verify.py "NFC_Loop_$name.kicad_mod" \
        --area-w "$AREA_W" --area-h "$AREA_H" --turns "$turns" \
        --radius "$RADIUS" --trace "$TRACE" --clearance "$CLEAR"
    "$KICOIL" --turns "$turns" "${COMMON[@]}" --format svg \
        svg --annular-width "$annular" contour.svg "render_$name.svg" 2>/dev/null
    if command -v rsvg-convert >/dev/null; then
        rsvg-convert -w 430 -b white "render_$name.svg" -o "render_$name.png"
        rm -f "render_$name.svg"
    fi
}

echo "== Flaeche ${AREA_W} x ${AREA_H} mm, Kontur ${SHAPE_W} x ${SHAPE_H} mm (Mittellinie), R=${RADIUS} mm, Abgriff $START"
for t in "${TURNS[@]}"; do
    gen "$t"
done

# Vergleichsbild aus den Einzelrendern. Pillow kommt mit KiCoil mit.
"$PY" - "$AREA_W" "$AREA_H" "${TURNS[@]}" <<'PYEOF'
import sys
try:
    from PIL import Image, ImageDraw
except ImportError:
    sys.exit(0)
aw, ah, turns = sys.argv[1], sys.argv[2], sys.argv[3:]
names = [f"render_{aw}x{ah}_{t}T.png" for t in turns]
imgs = [Image.open(n).convert("RGB") for n in names]
w, h, pad, head = imgs[0].width, imgs[0].height, 12, 22
cols = min(3, len(imgs))
rows = -(-len(imgs) // cols)
sheet = Image.new("RGB", (cols * w + (cols + 1) * pad,
                          rows * (h + head) + (rows + 1) * pad), "white")
d = ImageDraw.Draw(sheet)
for i, (img, t) in enumerate(zip(imgs, turns)):
    x = pad + (i % cols) * (w + pad)
    y = pad + (i // cols) * (h + head + pad)
    d.text((x, y + 4), f"{aw}x{ah} mm, {t} Windungen", fill="black")
    sheet.paste(img, (x, y + head))
sheet.save("vergleich.png")
print("vergleich.png")
PYEOF

echo
echo "Fertig. Footprints: NFC_Loop_${AREA_W}x${AREA_H}_*.kicad_mod"
