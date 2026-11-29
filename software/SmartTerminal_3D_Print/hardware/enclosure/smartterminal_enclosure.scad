// ============================================================================
// SmartTerminal 3D-Print — Simples, parametrisches Gehäuse (Pilot-Version v2)
// ============================================================================
// Kabel-Layout (wie am Tisch aufgebaut):
//   - Stromversorgung über Display-USB-C -> Kabel geht gerade NACH UNTEN
//     (Richtung LAN/USB-Ports, hinter dem HW-147 NFC-Modul vorbei)
//   - Display um 180° gedreht (breites Flex-Kinn OBEN, dünner Rand UNTEN)
//   - HW-147 NFC-Modul direkt UNTER dem Display (vor dem USB-C-Kabelkanal)
//   - 30x30 mm Lüfter im Rückdeckel (bläst direkt auf die Pi-5-CPU)
//   - Rechte Seitenwand komplett frei für modulare, anschraubbare Skådis-Halterung!
//
// Koordinatensystem (Blick von VORNE auf das Display):
//   +X = RECHTS  (Skådis-Halterung)
//   +Y = OBEN    (Waveshare 5" DSI Display oben, HW-147 NFC-Modul unten)
//   +Z = VORNE   (Frontfläche = shell_d, Rückseite = 0)
//
// Alle Einzelteile ("front", "back", "skadis_*") werden beim Export
// automatisch flach & ohne Support auf Z = 0 gelegt.
// ============================================================================

// Auswahl: "open_assembly" | "open_assembly_60deg" | "open_backplate" | "assembly" | "front" | "back" | "skadis_parallel" | "skadis_side" | "skadis_60deg"
part = "open_assembly";

$fn = 36;

// ============================================================================
// 1. MESSWERTE (Messschieber — hier bei Bedarf feinjustieren)
// ============================================================================

// Waveshare 5" DSI LCD (D) — exakt nach Datenblatt (Hochkant, 180° gedreht)
disp_w           = 70.70;   // Außenmaß Glas Breite (Datenblatt: 70.70 mm)
disp_h           = 126.90;  // Außenmaß Glas Höhe (Datenblatt: 126.90 mm, R3.00)
disp_tol         = 0.6;     // Umlaufendes Spiel für Glastasche
disp_vis_w       = 62.28;   // Sichtbares Bild Breite (Datenblatt: 62.28 mm, Rand li/re 4.21 mm)
disp_vis_h       = 110.32;  // Sichtbares Bild Höhe (Datenblatt: 110.32 mm)
disp_vis_margin  = 1.2;     // Fenster +1.2 mm größer (bleibt sicher im schwarzen Glasrand)
disp_bezel_top   = 8.29;    // Datenblatt: oben UND unten exakt 8.29 mm symmetrisch!

// Gesamttiefe Display-Front bis Pi-5-Platinen-Rückseite (gemessen: 36.6 mm)
stack_depth      = 36.6;
extra_clearance  = 10.4;    // Platz für 30x30x10-mm-Lüfter innen im Rückdeckel (ohne Lüfter innen: 4.0)
inner_depth      = stack_depth + extra_clearance; // 47.0 mm

// Feste 4x M2.5-H8 Pi-/Display-Schraubpunkte (Datenblatt: 49.00 x 58.00 mm, exakt mittig in X)
pi_pitch_x       = 49.00;
pi_pitch_y       = 58.00;
pi_bottom_inset  = 12.90;   // Datenblatt: (126.90 - 29.50 - 88.00) + 3.50 = 12.90 mm ab unterer Glaskante!
pi_m25_hole_d    = 2.8;     // Durchgangsloch M2.5 (Schraube 2.45 mm)
pi_m25_head_d    = 5.8;     // Kopfsenkung für M2.5-Schraubenkopf (mit M2.5x12 mm erreichbar!)
pi_boss_d        = 9.0;     // Stabiler Distanzstutzen innen am Rückdeckel (1.6 mm Wand um Senkung)

// HW-147 / PN532 NFC-Modul (sitzt unter dem Display, VOR dem USB-C-Kabel)
nfc_w            = 40.5;
nfc_h            = 43.0;
nfc_tol          = 0.6;
nfc_hole_inset   = 7.7;     // Lochmitte von Kante (unten links & oben rechts von vorne gesehen)
nfc_standoff_h   = 2.6;     // Abstand zur Frontwand (Platz für DIP-Schalter & Quarz)
nfc_front_wall   = 1.6;     // Dünne Kunststoffwand für volle 13.56-MHz-Reichweite
nfc_gap_to_disp  = 18.0;    // Luft zwischen Display-Unterkante & NFC für USB-C-Stecker (+10 mm nach unten)

// 30x30 mm Lüfter (Rückdeckel, exakt mittig im 49x58-mm-Pi-Bohrbild!)
fan_size         = 30.0;
fan_hole_pitch   = 24.0;    // Standard 30x30 mm Lüfter
fan_hole_d       = 3.2;     // M3 Durchgangsloch
fan_cutout_d     = 27.5;
fan_offset_x     = 0.0;

// Kabelauslass UNTEN (USB-C-Stromkabel + optional Ethernet)
bottom_cable_w   = 36.0;    // Breite des Kabelauslasses unten (rechts/mittig bei USB-C & LAN)
bottom_cable_d   = 22.0;    // Tiefe von der Rückseite her (hinter dem NFC-Modul!)

// Offener Rahmen ("open_backplate") — spart ~75% Filament & druckt ohne Support!
open_plate_t     = 3.6;     // Etwas steifere Grundplatte ohne Frontschale
nfc_stilt_h      = 34.0;    // Höhe der 2 NFC-Stelzen ab Platten-Innenseite (Platz für Dupont & USB-C dahinter)
open_flange_t    = 5.0;     // Dicke des rechten 90°-Winkels für Skådis-Adapter
open_flange_h    = 22.0;    // Höhe des rechten Winkels nach vorne (+Z)

// Gehäuse-Parameter (geschlossene Version)
wall             = 3.0;     // Seitenwandstärke
front_wall       = 2.4;     // Frontwandstärke um das Display
back_wall        = 2.4;     // Dicke Rückdeckel
corner_r         = 5.0;     // Außenradius
lip_depth        = 1.8;     // Deckel-Einlegerand
screw_m3_pilot   = 2.85;    // Direktes Einschneiden M3 (für Ruthex M3 Insert: 4.0)

// Rechte M4-Anschraubpunkte (mittig ZWISCHEN den Skådis-Haken -> Haken bleiben 100% massiv!)
mount_m4_d       = 4.2;
mount_m4_nut_af  = 7.2;     // M4-Mutter Schlüsselweite (innen)
mount_ys         = [-20.0, 20.0]; // 2x M4-Schrauben (40 mm Abstand, frei zwischen den 3 Haken)
skadis_hook_ys   = [-40.0, 0.0, 40.0]; // 3x IKEA Skådis-Haken im exakten 40-mm-Raster!

// IKEA Skådis Standardmaße + Standoff rechts (hier direkt anpassbar!)
skadis_standoff  = 16.0;    // Abstand rechts zur Skådis-Wand (frei anpassbar!)
skadis_pitch_y   = 40.0;    // Vertikaler Schlitzabstand (selbe Spalte)
skadis_hook_w    = 4.5;     // Schlitzbreite = 5.0 mm
skadis_hook_t    = 4.6;     // Haken-Dicke
skadis_board_t   = 5.4;     // Brettstärke 5.0 mm + 0.4 mm Spiel
skadis_hook_drop = 8.0;     // Einrast-Zunge nach unten hinter der Platte

// ============================================================================
// Abgeleitete Maße
// ============================================================================
inner_w = max(disp_w + disp_tol, 72.0) + 4.0;                       // 75.2 mm
inner_h = disp_h + disp_tol + nfc_gap_to_disp + nfc_h + nfc_tol + 6.0; // 185.2 mm
outer_w = inner_w + 2 * wall;                                       // 81.2 mm
outer_h = inner_h + 2 * wall;                                       // 191.2 mm
shell_d = front_wall + inner_depth;                                 // 44.4 mm

// Display-Position (oben ausgerichtet)
disp_center_y = outer_h / 2 - wall - 3.0 - (disp_h + disp_tol) / 2;
disp_bottom_y = disp_center_y - disp_h / 2;
disp_win_w    = disp_vis_w + disp_vis_margin;
disp_win_h    = disp_vis_h + disp_vis_margin;
// Fenster-Mitte relativ zur Glas-Mitte (oben breites Flex-Kinn 12.5 mm, unten 4.5 mm)
disp_win_y    = disp_center_y + (disp_h / 2 - disp_bezel_top - disp_vis_h / 2);

// Zentrum der 4x M2.5 Pi-/Display-Schraubpunkte (14 mm über unterer Glaskante + 29 mm)
pi_center_y   = disp_bottom_y + pi_bottom_inset + pi_pitch_y / 2;
fan_offset_y  = pi_center_y; // 30x30-Lüfter exakt mittig im 49x58-mm-Bohrbild

// NFC-Position (zentriert unter dem Display)
nfc_center_y  = disp_center_y - (disp_h + disp_tol) / 2 - nfc_gap_to_disp - (nfc_h + nfc_tol) / 2;

// 4 Eck-Schraubdome für Rückdeckel
boss_x = inner_w / 2 - 4.4;
boss_y = inner_h / 2 - 4.4;

// ============================================================================
// Hilfsmodule
// ============================================================================
module rrect2d(w, h, r) {
    offset(r = r) offset(delta = -r) square([w, h], center = true);
}

module rbox(w, h, d, r) {
    linear_extrude(height = d) rrect2d(w, h, r);
}

// ============================================================================
// TEIL 1: FRONTSCHALE (Z = shell_d ist VORNE, Z = 0 ist HINTEN)
// ============================================================================
module front_shell_upright() {
    difference() {
        // Außenkörper
        rbox(outer_w, outer_h, shell_d, corner_r);

        // Haupt-Innenraum (offen nach hinten bei Z = 0 bis Z = inner_depth)
        translate([0, 0, -0.5])
            rbox(inner_w, inner_h, inner_depth + 0.5, max(1.5, corner_r - wall));

        // Display-Sichtfenster (durchgehend durch Frontwand bei Z = shell_d)
        translate([0, disp_win_y, inner_depth - 1])
            rbox(disp_win_w, disp_win_h, front_wall + 2, 1.5);

        // Display-Glastasche (1.2 mm von innen in Frontwand eingelassen, R3.0 wie Glas)
        translate([0, disp_center_y, inner_depth - 0.5])
            rbox(disp_w + disp_tol, disp_h + disp_tol, 1.7, 3.0);

        // NFC-Tasche: Frontwand von innen auf dünne 1.6 mm abtragen
        translate([0, nfc_center_y, inner_depth - 0.5])
            rbox(nfc_w + nfc_tol, nfc_h + nfc_tol, (front_wall - nfc_front_wall) + 0.5, 1.5);

        // Dezentes NFC-Symbol außen auf der Front (0.5 mm vertieft, ohne Support druckbar)
        translate([0, nfc_center_y, shell_d - 0.5])
            linear_extrude(height = 0.6) {
                difference() { circle(r = 11.0); circle(r = 9.4); }
                difference() { circle(r = 7.0);  circle(r = 5.4); }
                circle(r = 2.5);
            }

        // Kabelauslass UNTEN (-Y-Wand, offen nach hinten zum Einlegen des USB-C-Kabels)
        translate([-bottom_cable_w / 2, -outer_h / 2 - 1, -0.5])
            cube([bottom_cable_w, wall + 3, bottom_cable_d + 0.5]);

        // Lüftungsschlitze in der Oberseite (Warmluft-Auslass)
        for (ix = [-24 : 8 : 24]) {
            translate([ix, outer_h / 2 - wall / 2, inner_depth / 2])
                cube([3.2, wall + 2, inner_depth - 14], center = true);
        }

        // Einlegerand hinten (Z = 0..lip_depth) für bündigen Rückdeckel
        translate([0, 0, -0.5])
            rbox(inner_w + 2.2, inner_h + 2.2, lip_depth + 0.5, max(2.0, corner_r - wall + 1.0));

        // 3x M4-Löcher rechts (+X) im 40-mm-Raster für modulare Skådis-Halterung
        for (my = mount_ys) {
            translate([outer_w / 2 - wall - 1, my, shell_d / 2])
                rotate([0, 90, 0])
                    cylinder(d = mount_m4_d, h = wall + 3);
        }
    }

    // --- Innen-Strukturen (alle hängen direkt an Z = inner_depth -> 0 Support beim Druck!) ---

    // 4x Eck-Schraubdome für Rückdeckel (M3)
    for (sx = [-1, 1], sy = [-1, 1]) {
        difference() {
            translate([sx * boss_x, sy * boss_y, lip_depth])
                cylinder(d = 7.6, h = inner_depth - lip_depth);
            translate([sx * boss_x, sy * boss_y, lip_depth - 0.5])
                cylinder(d = screw_m3_pilot, h = 13.0);
        }
    }

    // Führungsstege rund um das Waveshare-Display-Glas
    disp_guide_h = 3.5;
    for (sx = [-1, 1]) {
        translate([sx * ((disp_w + disp_tol) / 2 + 1.1), disp_center_y, inner_depth - disp_guide_h / 2])
            cube([2.2, disp_h - 16, disp_guide_h], center = true);
    }
    translate([0, disp_center_y - (disp_h + disp_tol) / 2 - 1.3, inner_depth - disp_guide_h / 2])
        cube([disp_w - 12, 2.6, disp_guide_h], center = true);

    // 2x Diagonale HW-147 NFC-Befestigungsdome (unten links & oben rechts von VORNE!)
    nfc_holes = [
        [-(nfc_w / 2 - nfc_hole_inset), -(nfc_h / 2 - nfc_hole_inset)], // unten links (-X, -Y)
        [ +(nfc_w / 2 - nfc_hole_inset), +(nfc_h / 2 - nfc_hole_inset)], // oben rechts (+X, +Y)
    ];
    nfc_boss_h = nfc_standoff_h + 4.5;
    nfc_inner_z = shell_d - nfc_front_wall;
    for (h = nfc_holes) {
        translate([h[0], nfc_center_y + h[1], nfc_inner_z - nfc_boss_h]) {
            difference() {
                cylinder(d = 6.4, h = nfc_boss_h);
                translate([0, 0, -0.5])
                    cylinder(d = 2.6, h = nfc_boss_h - 0.8); // M3 selbstschneidend / M2.5
            }
        }
    }
    // Kleine seitliche Führungsnasen für HW-147 Platine
    for (sx = [-1, 1]) {
        translate([sx * ((nfc_w + nfc_tol) / 2 + 1.0), nfc_center_y, nfc_inner_z - 2.5])
            cube([2.0, 24, 5.0], center = true);
    }

    // Verstärkung + Sechskant-Mutterntaschen innen für die 3 M4-Skådis-Punkte rechts
    for (my = mount_ys) {
        difference() {
            translate([inner_w / 2 - 2.2, my, shell_d / 2])
                cube([4.4, 13.0, 13.0], center = true);
            translate([inner_w / 2 - 5.0, my, shell_d / 2])
                rotate([0, 90, 0])
                    cylinder(d = mount_m4_d, h = 10);
            translate([inner_w / 2 - 4.5, my, shell_d / 2])
                rotate([0, 90, 0])
                    cylinder(d = mount_m4_nut_af / cos(30), h = 4.2, $fn = 6);
        }
    }
}

// ============================================================================
// TEIL 2: RÜCKDECKEL MIT 4x M2.5 PI-/DISPLAY-VERSCHRAUBUNG & 30x30 mm LÜFTER
// ============================================================================
module back_lid_upright() {
    lid_w      = inner_w + 1.8;
    lid_h      = inner_h + 1.8;
    lid_r      = max(1.8, corner_r - wall + 0.8);
    // Abstand Deckel-Innenseite -> Pi-5-Platine (mit 0.4 mm Sicherheitsluft zur Glasfront)
    pi_boss_h  = max(1.0, inner_depth - stack_depth - back_wall + lip_depth + 0.4);
    // Tiefe Kopfsenkung von außen, damit normale M2.5x12-Schrauben bis in die Messingbolzen greifen
    cbore_d    = max(1.5, (back_wall + pi_boss_h) - 5.0);

    difference() {
        union() {
            // Grundplatte (Z = 0 außen, Z = back_wall innen)
            rbox(lid_w, lid_h, back_wall, lid_r);

            // 4x M2.5 Distanzstutzen für Pi 5 + Display (49 x 58 mm Raster, null Druck aufs Glas!)
            for (px = [-1, 1], py = [-1, 1]) {
                translate([px * pi_pitch_x / 2, pi_center_y + py * pi_pitch_y / 2, back_wall])
                    cylinder(d = pi_boss_d, h = pi_boss_h);
            }

            // Zentrier-Rahmen innen für 30x30 mm Lüfter (exakt mittig zwischen den 4 M2.5-Stutzen)
            translate([fan_offset_x, fan_offset_y, back_wall + 1.0])
                difference() {
                    cube([fan_size + 4.4, fan_size + 4.4, 2.0], center = true);
                    cube([fan_size + 0.6, fan_size + 0.6, 3.0], center = true);
                }
        }

        // 4x M2.5 Durchgangslöcher + tiefe Kopfsenkung von außen (greifen in 25-mm-Messingbolzen)
        for (px = [-1, 1], py = [-1, 1]) {
            translate([px * pi_pitch_x / 2, pi_center_y + py * pi_pitch_y / 2, -0.5])
                cylinder(d = pi_m25_hole_d, h = back_wall + pi_boss_h + 2);
            translate([px * pi_pitch_x / 2, pi_center_y + py * pi_pitch_y / 2, -0.2])
                cylinder(d = pi_m25_head_d, h = cbore_d + 0.2);
        }

        // 4x M3-Senklöcher für Deckelbefestigung an Frontschale
        for (sx = [-1, 1], sy = [-1, 1]) {
            translate([sx * boss_x, sy * boss_y, -0.5])
                cylinder(d = 3.4, h = back_wall + 2);
            translate([sx * boss_x, sy * boss_y, -0.1])
                cylinder(d1 = 6.4, d2 = 3.4, h = 1.6);
        }

        // 30x30 mm Lüfter-Bohrungen (24x24 mm) + geschütztes Luftgitter
        translate([fan_offset_x, fan_offset_y, -0.5]) {
            for (fx = [-1, 1], fy = [-1, 1]) {
                translate([fx * fan_hole_pitch / 2, fy * fan_hole_pitch / 2, 0])
                    cylinder(d = fan_hole_d, h = back_wall + 4);
            }
            intersection() {
                cylinder(d = fan_cutout_d, h = back_wall + 4);
                union() {
                    for (sy = [-10 : 5 : 10]) {
                        translate([0, sy, (back_wall + 4) / 2])
                            cube([fan_cutout_d + 2, 2.8, back_wall + 4], center = true);
                    }
                }
            }
        }

        // Abluftschlitze im unteren Bereich
        for (iy = [-64 : 7 : -36]) {
            translate([0, iy, -0.5])
                rbox(36, 3.0, back_wall + 2, 1.2);
        }
    }
}

// ============================================================================
// TEIL 3A & 3B: KOMPAKTE SKÅDIS-HALTERUNGEN RECHTS (3x M4, 40-mm-Raster)
// ============================================================================
module skadis_hook_back() {
    // Haken geht in -Z (in die Skådis-Platte) und rastet nach -Y (unten) ein
    translate([-skadis_hook_w / 2, 0, -(skadis_board_t + skadis_hook_t)]) {
        cube([skadis_hook_w, skadis_hook_t, skadis_board_t + skadis_hook_t + 0.5]);
        translate([0, -skadis_hook_drop, 0])
            cube([skadis_hook_w, skadis_hook_drop + skadis_hook_t, skadis_hook_t]);
    }
}

// Variante A: Skådis-Wand PARALLEL hinter dem Display (mit `skadis_standoff` rechts versetzt)
module skadis_mount_parallel_upright() {
    flange_t = 5.0;
    flange_d = 18.0;
    z0       = shell_d / 2 - flange_d / 2;
    arm_len  = skadis_standoff + 12.0;
    y_bot    = -52.0;
    y_top    =  52.0;

    difference() {
        union() {
            // Linker Anschraubflansch an rechter Gehäusewand
            translate([0, y_bot, z0])
                cube([flange_t, y_top - y_bot, flange_d]);
            // Auslegerplatte nach rechts (+X)
            translate([0, y_bot, z0])
                cube([arm_len, y_top - y_bot, 6.0]);
            // Versteifungsrippen oben & unten
            for (ry = [y_bot, y_top - 4.0]) {
                translate([flange_t, ry, z0 + 6.0])
                    cube([arm_len - flange_t, 4.0, 8.0]);
            }
            // 3x IKEA Skådis-Haken im exakten 40-mm-Raster (-40, 0, +40)
            for (hy = skadis_hook_ys) {
                translate([skadis_standoff + 6.0, hy, z0])
                    skadis_hook_back();
            }
        }

        // 2x M4-Löcher (-20, +20)
        for (my = mount_ys) {
            translate([-1, my, shell_d / 2])
                rotate([0, 90, 0])
                    cylinder(d = mount_m4_d, h = flange_t + 2);
        }
    }
}

// Variante B: Skådis-Wand 90° SEITLICH rechts (mit `skadis_standoff` Abstand)
module skadis_mount_side_upright() {
    flange_t = 5.0;
    arm_d    = 18.0;
    z0       = shell_d / 2 - arm_d / 2;
    y_bot    = -52.0;
    y_top    =  52.0;

    difference() {
        union() {
            // Kompakter Standoff-Block zwischen Gehäusewand und Skådis-Wand
            translate([0, y_bot, z0])
                cube([skadis_standoff, y_top - y_bot, arm_d]);
            // 3x IKEA Skådis-Haken nach rechts (+X) im 40-mm-Raster (-40, 0, +40)
            for (hy = skadis_hook_ys) {
                translate([skadis_standoff, hy, shell_d / 2])
                    rotate([0, -90, 0])
                        skadis_hook_back();
            }
        }

        // 2x M4-Durchgangslöcher + Kopfsenkung von rechts (genau zwischen den Haken -> kein Konflikt!)
        for (my = mount_ys) {
            translate([-1, my, shell_d / 2])
                rotate([0, 90, 0])
                    cylinder(d = mount_m4_d, h = skadis_standoff + 2);
            translate([flange_t, my, shell_d / 2])
                rotate([0, 90, 0])
                    cylinder(d = 8.4, h = skadis_standoff);
        }
    }
}

// Variante C: Skådis-Wand im 60°-Winkel zur Display-Rückseite (60° offen hinter dem Display,
// Display schaut nach vorne-links/weg von der Wand; druckt flach auf Haken-Unterkante mit 0 Support!)
skadis_60_angle = 60.0; // Winkel zwischen Display-Rückseite (-X) und Skådis-Wand

module skadis_mount_60deg_upright() {
    flange_t = 5.0;
    arm_d    = 18.0;
    y_bot    = -52.0;
    y_top    =  52.0;
    ang      = skadis_60_angle;      // 60° (display back to wall)
    tilt     = 90.0 - ang;           // 30° rotation from upright (X,Z) into wall frame (u,w)

    // Im Wand-Koordinatensystem (u = in die Wand, v = Y, w = entlang Wand nach vorne-rechts):
    // Flansch-Kanten (x = 0, dz = ±arm_d/2):
    u_A =  (arm_d / 2) * sin(tilt);  // +4.50 mm (hintere Flanschkante)
    w_A = -(arm_d / 2) * cos(tilt);  // -7.794 mm (Druckbett-Auflagefläche!)
    u_B = -(arm_d / 2) * sin(tilt);  // -4.50 mm (vordere Flanschkante)
    w_B = +(arm_d / 2) * cos(tilt);  // +7.794 mm

    // Wand-Abstand so gewählt, dass die hintere rechte Ecke der open_backplate
    // exakt `skadis_standoff` (16 mm) Abstand zur Skådis-Wand hat (geschlossenes Gehäuse ~11 mm).
    open_z_back_offset = open_plate_t + open_flange_h / 2; // 14.6 mm
    u_wall = open_z_back_offset * sin(tilt) + skadis_standoff; // 23.3 mm

    difference() {
        translate([0, 0, shell_d / 2])
            rotate([0, tilt, 0]) {
                // Keil-Körper (Trapez A-D-C-B in u-w, extrudiert entlang Y; 30°-Flanke druckt ohne Support!)
                translate([0, y_top, 0])
                    rotate([90, 0, 0])
                        linear_extrude(height = y_top - y_bot)
                            polygon([
                                [u_A,    w_A],
                                [u_wall, w_A],
                                [u_wall, w_B],
                                [u_B,    w_B],
                            ]);

                // 3x IKEA Skådis-Haken im 40-mm-Raster (-40, 0, +40), bündig mit w = w_A (flach auf Druckbett!)
                for (hy = skadis_hook_ys) {
                    translate([u_wall, hy, w_A + skadis_hook_w / 2])
                        rotate([0, -90, 0])
                            skadis_hook_back();
                }
            }

        // 2x M4-Durchgangslöcher + Ø 8.4 mm Kopfsenkung von +X (frei zugänglich zwischen den Haken!)
        for (my = mount_ys) {
            translate([-1, my, shell_d / 2])
                rotate([0, 90, 0])
                    cylinder(d = mount_m4_d, h = u_wall / cos(tilt) + 12);
            translate([flange_t, my, shell_d / 2])
                rotate([0, 90, 0])
                    cylinder(d = 8.4, h = u_wall / cos(tilt) + 12);
        }
    }
}

// ============================================================================
// TEIL 0: OFFENE RÜCKPLATTE ("open_backplate") — MATERIALSPARENDE PILOT-VARIANTE
// - Hält Display + Pi 5 über 4x M2.5-Stutzen (49x58 mm, 0 Druck aufs Glas)
// - 30x30 mm Lüfter mittig im 49x58-mm-Bohrbild
// - 2x stabile Stelzen unten fürs HW-147 NFC-Modul (unten links & oben rechts)
// - Rechter 90°-Winkel mit Rippen & 2x M4-Mutterntaschen für Skådis-Adapter!
// - Druckt flach auf Z = 0 KOMPLETT OHNE SUPPORT!
// ============================================================================
module open_backplate_upright() {
    bp_w      = 82.0;    // Genug Luft rechts zur Pi-5-Platine (+28 mm) + stabiler 5-mm-Winkel
    bp_h      = inner_h + 1.0; // Wächst automatisch mit nfc_gap_to_disp mit (196.1 mm bei 18 mm Abstand)
    bp_r      = 5.0;
    pi_boss_h = extra_clearance; // 10.4 mm -> 30x30x10-mm-Lüfter passt direkt zwischen Platte & Pi 5!
    cbore_d   = max(1.5, (open_plate_t + pi_boss_h) - 5.0);
    flange_y0 = -52.0;
    flange_y1 =  52.0;
    flange_z_mid = open_plate_t + open_flange_h / 2;

    nfc_holes = [
        [-(nfc_w / 2 - nfc_hole_inset), -(nfc_h / 2 - nfc_hole_inset)], // unten links (-X, -Y)
        [ +(nfc_w / 2 - nfc_hole_inset), +(nfc_h / 2 - nfc_hole_inset)], // oben rechts (+X, +Y)
    ];

    difference() {
        union() {
            // 1. Stabile Grundplatte (Z = 0 außen -> flach auf Druckbett!)
            rbox(bp_w, bp_h, open_plate_t, bp_r);

            // 2. 4x M2.5 Pi-/Display-Distanzstutzen (49 x 58 mm, Ø 9.5 mm)
            for (px = [-1, 1], py = [-1, 1]) {
                translate([px * pi_pitch_x / 2, pi_center_y + py * pi_pitch_y / 2, open_plate_t])
                    cylinder(d1 = 10.5, d2 = 9.0, h = pi_boss_h);
            }

            // 3. Zentrier-Rahmen für 30x30 mm Lüfter (mittig über Pi-5-CPU)
            translate([fan_offset_x, fan_offset_y, open_plate_t + 1.0])
                difference() {
                    cube([fan_size + 4.4, fan_size + 4.4, 2.0], center = true);
                    cube([fan_size + 0.6, fan_size + 0.6, 3.0], center = true);
                }

            // 4. 2x stabile NFC-Stelzen (konisch von Ø 11.5 mm auf Ø 7.6 mm -> knicksteif!)
            for (h = nfc_holes) {
                translate([h[0], nfc_center_y + h[1], open_plate_t])
                    cylinder(d1 = 11.5, d2 = 7.6, h = nfc_stilt_h);
            }
            // Diagonal-Versteifungssteg auf der Grundplatte zwischen den 2 Stelzen
            hull() {
                for (h = nfc_holes) {
                    translate([h[0], nfc_center_y + h[1], open_plate_t])
                        cylinder(d = 5.0, h = 5.0);
                }
            }

            // 5. Rechter 90°-Montagewinkel für die anschraubbare Skådis-Halterung (+X-Kante)
            translate([bp_w / 2 - open_flange_t, flange_y0, 0])
                cube([open_flange_t, flange_y1 - flange_y0, open_plate_t + open_flange_h]);

            // 3x dreieckige Versteifungsrippen am rechten Winkel (oben, Mitte, unten — frei von M4 & Pi 5!)
            for (ry = [flange_y0 + 3, 0, flange_y1 - 3]) {
                translate([bp_w / 2 - open_flange_t, ry, open_plate_t])
                    rotate([90, 0, 0])
                        linear_extrude(height = 3.2, center = true)
                            polygon([[0, 0], [-7.5, 0], [0, open_flange_h - 1]]);
            }
        }

        // 4x M2.5 Durchgangslöcher + Kopfsenkung von hinten (normale M2.5x12 mm Schrauben)
        for (px = [-1, 1], py = [-1, 1]) {
            translate([px * pi_pitch_x / 2, pi_center_y + py * pi_pitch_y / 2, -0.5])
                cylinder(d = pi_m25_hole_d, h = open_plate_t + pi_boss_h + 2);
            translate([px * pi_pitch_x / 2, pi_center_y + py * pi_pitch_y / 2, -0.2])
                cylinder(d = pi_m25_head_d, h = cbore_d + 0.2);
        }

        // 2x Schrauben-Kernlöcher oben in den NFC-Stelzen (M2.5 / M3 selbstschneidend, 11 mm tief)
        for (h = nfc_holes) {
            translate([h[0], nfc_center_y + h[1], open_plate_t + nfc_stilt_h - 11.0])
                cylinder(d = 2.6, h = 12.0);
        }

        // 30x30 mm Lüfter-Bohrungen + Schutzgitter
        translate([fan_offset_x, fan_offset_y, -0.5]) {
            for (fx = [-1, 1], fy = [-1, 1]) {
                translate([fx * fan_hole_pitch / 2, fy * fan_hole_pitch / 2, 0])
                    cylinder(d = fan_hole_d, h = open_plate_t + 4);
            }
            intersection() {
                cylinder(d = fan_cutout_d, h = open_plate_t + 4);
                union() {
                    for (sy = [-10 : 5 : 10]) {
                        translate([0, sy, (open_plate_t + 4) / 2])
                            cube([fan_cutout_d + 2, 2.8, open_plate_t + 4], center = true);
                    }
                }
            }
        }

        // 2x M4-Löcher + Sechskant-Mutterntaschen im rechten Winkel (-20, +20 = 40 mm Abstand)
        for (my = mount_ys) {
            translate([bp_w / 2 - open_flange_t - 1, my, flange_z_mid])
                rotate([0, 90, 0])
                    cylinder(d = mount_m4_d, h = open_flange_t + 3);
            translate([bp_w / 2 - open_flange_t - 0.5, my, flange_z_mid])
                rotate([0, 90, 0])
                    cylinder(d = mount_m4_nut_af / cos(30), h = 2.6, $fn = 6);
        }

        // Kabelbinder-Schlitze unten (saubere Zugentlastung für USB-C-Kabel, frei vom linken NFC-Pylon!)
        for (sx = [0, 14]) {
            translate([sx, nfc_center_y - 16, -0.5])
                rbox(4.0, 9.0, open_plate_t + 2, 1.5);
        }
    }
}

// ============================================================================
// AUSGABE (Einzelteile automatisch flach & ohne Support auf Z = 0!)
// ============================================================================
if (part == "open_backplate") {
    open_backplate_upright();
} else if (part == "open_assembly") {
    color("LightSteelBlue") open_backplate_upright();
    color("DarkOrange")
        translate([82.0 / 2 + 1.5, 0, (open_plate_t + open_flange_h / 2) - shell_d / 2])
            skadis_mount_side_upright();
} else if (part == "open_assembly_60deg") {
    color("LightSteelBlue") open_backplate_upright();
    color("DarkOrange")
        translate([82.0 / 2 + 1.5, 0, (open_plate_t + open_flange_h / 2) - shell_d / 2])
            skadis_mount_60deg_upright();
} else if (part == "front") {
    translate([0, 0, shell_d]) rotate([0, 180, 0]) front_shell_upright();
} else if (part == "back") {
    back_lid_upright();
} else if (part == "skadis_parallel") {
    translate([0, 0, 0]) rotate([0, 90, 0]) skadis_mount_parallel_upright();
} else if (part == "skadis_side") {
    translate([0, 0, -(shell_d / 2 - 9.0)]) skadis_mount_side_upright();
} else if (part == "skadis_60deg") {
    // Flach auf Haken-Unterkante (w = w_A) auf Z = 0 gelegt -> 0 Support, maximale Hakenfestigkeit!
    translate([0, 0, 9.0 * cos(90.0 - skadis_60_angle)])
        rotate([0, -(90.0 - skadis_60_angle), 0])
            translate([0, 0, -shell_d / 2])
                skadis_mount_60deg_upright();
} else {
    color("SlateGray") front_shell_upright();
    color("LightSteelBlue") translate([0, 0, -18]) back_lid_upright();
    color("DarkOrange") translate([outer_w / 2 + 1.5, 0, 0]) skadis_mount_side_upright();
}
