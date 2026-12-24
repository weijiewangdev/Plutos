"""Das Pixel-Zimmer auf der Startseite.

Idee aus dem ursprünglichen Konzept: Dein Vermögen steht als Möbel in deinem Zimmer.
Der Kleiderschrank hält Kleidung und Sneaker, der PC dein Depot, die Truhe dein Konto,
in der Garage steht das Auto. Klickst du ein Möbelstück an, siehst du, was drin ist.

Technik: eine Komponente über die offizielle API st.components.v2 (wie theme_sync in app.py).
- HTML: Das Bild ist eine SVG-Grafik aus lauter kleinen Rechtecken, also echte Pixel-Art.
  Ein Kästchen im viewBox (192 × 108) ist ein "Pixel". shape-rendering="crispEdges" verhindert
  weiche Kanten beim Vergrößern. Die Grafik ist selbst gezeichnet, keine fremden Bilder.
- Über jedem Möbelstück liegt ein unsichtbarer Button. Er macht die Fläche klickbar und
  per Tastatur erreichbar (Tab-Taste) und hat eine Beschriftung für Screenreader.
- JavaScript: trägt die Beträge ein und meldet einen Klick mit setTriggerValue("room", ...)
  an Python. Python öffnet dann den passenden Dialog.

Sicherheit: Die Komponente bekommt nur Zahlen als Text und feste Namen aus logic.ROOMS.
Das JavaScript setzt sie mit textContent ein, nie als HTML. Eingaben der Nutzer
(z. B. Namen von Vermögenswerten) gelangen gar nicht erst in die Komponente.
"""

import streamlit as st

import logic

# Klickflächen der Möbel in Pixeln des viewBox: (x, y, Breite, Höhe).
# Das JavaScript rechnet sie in Prozent um, damit sie bei jeder Bildschirmbreite passen.
HOTSPOTS = {
    "schrank": (3, 21, 38, 70),
    "regal": (42, 17, 37, 34),
    "pc": (95, 49, 41, 41),
    "truhe": (137, 68, 26, 25),
    "garage": (163, 27, 29, 66),
}

# Farbe als Abkürzung, damit die Grafik unten lesbar bleibt.
# Die Wand- und Bodenfarben hängen vom Theme ab und stehen deshalb im CSS.
SVG = """
<svg class="room" viewBox="0 0 192 108" shape-rendering="crispEdges" aria-hidden="true">
  <!-- Wand, Fußleiste, Holzboden -->
  <rect class="wall" x="0" y="0" width="192" height="74"/>
  <rect class="wall-stripe" x="0" y="0" width="192" height="4"/>
  <rect class="skirting" x="0" y="72" width="192" height="3"/>
  <rect class="floor" x="0" y="75" width="192" height="33"/>
  <g class="plank">
    <rect x="0" y="81" width="192" height="1"/><rect x="0" y="88" width="192" height="1"/>
    <rect x="0" y="96" width="192" height="1"/><rect x="0" y="104" width="192" height="1"/>
    <rect x="30" y="75" width="1" height="6"/><rect x="90" y="75" width="1" height="6"/>
    <rect x="150" y="75" width="1" height="6"/><rect x="60" y="82" width="1" height="6"/>
    <rect x="120" y="82" width="1" height="6"/><rect x="15" y="89" width="1" height="7"/>
    <rect x="75" y="89" width="1" height="7"/><rect x="135" y="89" width="1" height="7"/>
    <rect x="45" y="97" width="1" height="7"/><rect x="105" y="97" width="1" height="7"/>
  </g>
  <!-- Ab hier: Einrichtung, die mit dem Level dazukommt (data-min-level, siehe logic.ROOM_UPGRADES) -->
  <!-- Level 4: Teppich -->
  <g data-min-level="4">
    <rect class="rug" x="70" y="88" width="34" height="8"/>
    <rect class="rug-line" x="72" y="90" width="30" height="1"/>
    <rect class="rug-line" x="72" y="93" width="30" height="1"/>
  </g>
  <!-- Level 5: Lichterkette unter der Decke -->
  <g data-min-level="5">
    <rect fill="#475569" x="40" y="7" width="120" height="1"/>
    <g class="bulbs">
      <rect class="bulb b1" x="44" y="8" width="2" height="2"/><rect class="bulb b2" x="54" y="8" width="2" height="2"/>
      <rect class="bulb b3" x="64" y="8" width="2" height="2"/><rect class="bulb b1" x="74" y="8" width="2" height="2"/>
      <rect class="bulb b2" x="134" y="8" width="2" height="2"/><rect class="bulb b3" x="144" y="8" width="2" height="2"/>
      <rect class="bulb b1" x="154" y="8" width="2" height="2"/>
    </g>
  </g>
  <!-- Level 7: Kronleuchter -->
  <g data-min-level="7">
    <rect fill="#B45309" x="86" y="0" width="1" height="6"/>
    <rect fill="#F59E0B" x="81" y="6" width="11" height="2"/>
    <rect fill="#F59E0B" x="80" y="4" width="1" height="3"/><rect fill="#F59E0B" x="92" y="4" width="1" height="3"/>
    <rect class="flame" x="80" y="2" width="1" height="2"/><rect class="flame" x="86" y="4" width="1" height="2"/>
    <rect class="flame" x="92" y="2" width="1" height="2"/>
    <rect fill="#FDE68A" x="84" y="8" width="5" height="1"/>
  </g>

  <!-- Fenster: nachts Mond und Sterne, tagsüber Sonne und Wolke -->
  <rect fill="#7A4E25" x="98" y="9" width="30" height="27"/>
  <rect class="sky" x="100" y="11" width="26" height="23"/>
  <g class="night">
    <rect fill="#FDE68A" x="103" y="14" width="5" height="6"/><rect fill="#FDE68A" x="102" y="15" width="1" height="4"/>
    <rect class="sky" x="105" y="14" width="3" height="4"/><rect class="sky" x="107" y="18" width="1" height="1"/>
    <rect fill="#FFFFFF" x="117" y="13" width="1" height="1"/><rect fill="#FFFFFF" x="121" y="18" width="1" height="1"/>
    <rect fill="#FFFFFF" x="109" y="26" width="1" height="1"/><rect fill="#FFFFFF" x="122" y="28" width="1" height="1"/>
  </g>
  <g class="day">
    <rect fill="#FCD34D" x="117" y="13" width="5" height="5"/>
    <rect fill="#FFFFFF" x="102" y="26" width="8" height="3"/><rect fill="#FFFFFF" x="104" y="24" width="4" height="2"/>
  </g>
  <!-- Level 6: Skyline im Fenster (nachts mit erleuchteten Fenstern) -->
  <g data-min-level="6">
    <g class="skyline">
      <rect x="100" y="27" width="5" height="7"/><rect x="105" y="23" width="4" height="11"/>
      <rect x="109" y="29" width="3" height="5"/><rect x="114" y="25" width="5" height="9"/>
      <rect x="119" y="20" width="4" height="14"/><rect x="123" y="28" width="3" height="6"/>
    </g>
    <g class="night" fill="#FDE68A">
      <rect x="106" y="25" width="1" height="1"/><rect x="107" y="29" width="1" height="1"/>
      <rect x="115" y="27" width="1" height="1"/><rect x="120" y="22" width="1" height="1"/>
      <rect x="121" y="27" width="1" height="1"/><rect x="101" y="30" width="1" height="1"/>
    </g>
  </g>
  <rect fill="#7A4E25" x="112" y="11" width="2" height="23"/>
  <rect fill="#7A4E25" x="100" y="22" width="26" height="2"/>
  <rect fill="#A0693A" x="96" y="35" width="34" height="2"/>

  <!-- Level 2: Poster mit Kurve -->
  <g data-min-level="2">
  <rect fill="#5C3A1A" x="139" y="12" width="18" height="15"/>
  <rect fill="#F8FAFC" x="140" y="13" width="16" height="13"/>
  <g fill="#22C55E">
    <rect x="141" y="23" width="2" height="1"/><rect x="143" y="22" width="2" height="1"/>
    <rect x="145" y="20" width="2" height="1"/><rect x="147" y="21" width="2" height="1"/>
    <rect x="149" y="18" width="2" height="1"/><rect x="151" y="16" width="2" height="1"/>
    <rect x="153" y="14" width="2" height="1"/>
  </g>
  </g>

  <!-- Level 3: Zimmerpflanze -->
  <g data-min-level="3">
    <rect fill="#15803D" x="57" y="66" width="2" height="13"/>
    <rect fill="#16A34A" x="52" y="68" width="5" height="3"/><rect fill="#22C55E" x="52" y="68" width="2" height="1"/>
    <rect fill="#16A34A" x="59" y="70" width="6" height="3"/><rect fill="#22C55E" x="63" y="70" width="2" height="1"/>
    <rect fill="#16A34A" x="53" y="73" width="4" height="3"/>
    <rect fill="#16A34A" x="59" y="63" width="4" height="4"/><rect fill="#22C55E" x="61" y="63" width="2" height="1"/>
    <rect fill="#16A34A" x="54" y="62" width="3" height="4"/>
    <rect fill="#EA580C" x="52" y="79" width="12" height="2"/>
    <rect fill="#C2410C" x="53" y="81" width="10" height="7"/>
  </g>

  <!-- Kleiderschrank (Kleidung, Sneaker) -->
  <g class="obj" data-room="schrank">
    <rect fill="#5C3A1A" x="6" y="28" width="32" height="58"/>
    <rect fill="#8B5A2B" x="7" y="29" width="30" height="56"/>
    <rect fill="#A0693A" x="9" y="31" width="12" height="52"/>
    <rect fill="#A0693A" x="23" y="31" width="12" height="52"/>
    <rect fill="#B97D47" x="9" y="31" width="12" height="2"/>
    <rect fill="#B97D47" x="23" y="31" width="12" height="2"/>
    <rect fill="#FCD34D" x="19" y="54" width="1" height="4"/>
    <rect fill="#FCD34D" x="24" y="54" width="1" height="4"/>
    <rect fill="#5C3A1A" x="7" y="86" width="3" height="2"/>
    <rect fill="#5C3A1A" x="34" y="86" width="3" height="2"/>
    <!-- Sneaker oben drauf -->
    <g class="fill">
      <rect fill="#F8FAFC" x="9" y="25" width="8" height="3"/><rect fill="#F8FAFC" x="9" y="23" width="4" height="2"/>
      <rect fill="#EF4444" x="12" y="25" width="3" height="1"/><rect fill="#1F2937" x="9" y="27" width="8" height="1"/>
      <rect fill="#F8FAFC" x="19" y="25" width="8" height="3"/><rect fill="#F8FAFC" x="19" y="23" width="4" height="2"/>
      <rect fill="#EF4444" x="22" y="25" width="3" height="1"/><rect fill="#1F2937" x="19" y="27" width="8" height="1"/>
      <!-- Pulli hängt halb heraus -->
      <rect fill="#14B8A6" x="21" y="62" width="3" height="8"/>
    </g>
  </g>

  <!-- Sammlerregal (Sammelkarten, Collectibles) -->
  <g class="obj" data-room="regal">
    <rect fill="#5C3A1A" x="45" y="31" width="2" height="4"/><rect fill="#5C3A1A" x="74" y="31" width="2" height="4"/>
    <rect fill="#5C3A1A" x="45" y="47" width="2" height="4"/><rect fill="#5C3A1A" x="74" y="47" width="2" height="4"/>
    <rect fill="#8B5A2B" x="43" y="29" width="35" height="2"/>
    <rect fill="#8B5A2B" x="43" y="45" width="35" height="2"/>
    <g class="fill">
      <rect fill="#EC4899" x="46" y="21" width="6" height="8"/><rect fill="#FDF2F8" x="47" y="22" width="4" height="4"/>
      <rect fill="#38BDF8" x="53" y="21" width="6" height="8"/><rect fill="#F0F9FF" x="54" y="22" width="4" height="4"/>
      <rect fill="#F97316" x="64" y="23" width="6" height="6"/><rect fill="#F97316" x="64" y="21" width="2" height="2"/>
      <rect fill="#F97316" x="68" y="21" width="2" height="2"/><rect fill="#1F2937" x="65" y="25" width="1" height="1"/>
      <rect fill="#1F2937" x="68" y="25" width="1" height="1"/>
      <rect fill="#FCD34D" x="47" y="38" width="7" height="3"/><rect fill="#FCD34D" x="49" y="41" width="3" height="2"/>
      <rect fill="#D97706" x="48" y="43" width="5" height="2"/>
      <rect fill="#8B5CF6" x="58" y="37" width="9" height="8"/><rect fill="#C4B5FD" x="58" y="37" width="9" height="2"/>
      <rect fill="#22C55E" x="70" y="38" width="5" height="7"/><rect fill="#DCFCE7" x="71" y="39" width="3" height="3"/>
    </g>
  </g>

  <!-- Schreibtisch mit Trading-PC (Depot, Krypto) -->
  <g class="obj" data-room="pc">
    <rect fill="#5C3A1A" x="96" y="70" width="38" height="4"/>
    <rect fill="#A0693A" x="96" y="70" width="38" height="2"/>
    <rect fill="#5C3A1A" x="98" y="74" width="3" height="14"/>
    <rect fill="#5C3A1A" x="129" y="74" width="3" height="14"/>
    <rect fill="#1F2937" x="103" y="51" width="21" height="16"/>
    <rect class="screen" x="105" y="53" width="17" height="12"/>
    <rect fill="#1F2937" x="112" y="67" width="3" height="3"/>
    <rect fill="#475569" x="104" y="68" width="16" height="2"/>
    <rect fill="#1F2937" x="125" y="55" width="7" height="15"/>
    <rect class="rgb" x="126" y="57" width="1" height="11"/>
    <g class="fill chart">
      <rect x="106" y="62" width="2" height="1"/><rect x="108" y="61" width="2" height="1"/>
      <rect x="110" y="62" width="2" height="1"/><rect x="112" y="59" width="2" height="1"/>
      <rect x="114" y="60" width="2" height="1"/><rect x="116" y="57" width="2" height="1"/>
      <rect x="118" y="55" width="2" height="1"/><rect x="120" y="54" width="1" height="1"/>
    </g>
  </g>

  <!-- Schatztruhe (Bankkonto) -->
  <g class="obj" data-room="truhe">
    <g class="fill coins">
      <rect fill="#FCD34D" x="143" y="72" width="3" height="2"/><rect fill="#FBBF24" x="146" y="71" width="3" height="3"/>
      <rect fill="#FCD34D" x="150" y="72" width="3" height="2"/><rect fill="#FBBF24" x="153" y="71" width="3" height="3"/>
      <rect class="sparkle" fill="#FFFFFF" x="148" y="68" width="1" height="1"/>
      <rect class="sparkle s2" fill="#FFFFFF" x="156" y="69" width="1" height="1"/>
    </g>
    <rect fill="#5C3A1A" x="140" y="74" width="20" height="16"/>
    <rect fill="#A0693A" x="141" y="75" width="18" height="5"/>
    <rect fill="#8B5A2B" x="141" y="81" width="18" height="8"/>
    <rect fill="#D97706" x="144" y="74" width="2" height="16"/>
    <rect fill="#D97706" x="154" y="74" width="2" height="16"/>
    <rect fill="#FCD34D" x="149" y="78" width="3" height="4"/>
  </g>

  <!-- Garage mit Retro-Auto (Auto) -->
  <g class="obj" data-room="garage">
    <rect fill="#475569" x="164" y="29" width="28" height="61"/>
    <rect class="garage-in" x="167" y="32" width="25" height="58"/>
    <g fill="#94A3B8">
      <rect x="167" y="32" width="25" height="2"/><rect x="167" y="36" width="25" height="2"/>
      <rect x="167" y="40" width="25" height="2"/><rect x="167" y="44" width="25" height="2"/>
    </g>
    <rect fill="#64748B" x="167" y="46" width="25" height="1"/>
    <g class="fill">
      <rect fill="#B91C1C" x="168" y="72" width="22" height="10"/>
      <rect fill="#EF4444" x="168" y="72" width="22" height="7"/>
      <rect fill="#EF4444" x="172" y="64" width="13" height="8"/>
      <rect fill="#BAE6FD" x="173" y="65" width="5" height="6"/><rect fill="#BAE6FD" x="179" y="65" width="5" height="6"/>
      <rect fill="#FDE68A" x="188" y="74" width="2" height="2"/>
      <rect fill="#F8FAFC" x="168" y="78" width="22" height="1"/>
      <rect fill="#111827" x="170" y="81" width="5" height="5"/><rect fill="#9CA3AF" x="172" y="83" width="1" height="1"/>
      <rect fill="#111827" x="183" y="81" width="5" height="5"/><rect fill="#9CA3AF" x="185" y="83" width="1" height="1"/>
    </g>
  </g>

  <!-- Deine Figur -->
  <g class="hero-char">
    <rect fill="#1F2937" x="81" y="57" width="11" height="4"/>
    <rect fill="#1F2937" x="80" y="59" width="2" height="4"/>
    <rect fill="#F5C6A0" x="82" y="61" width="9" height="7"/>
    <rect fill="#1F2937" x="84" y="63" width="1" height="2"/><rect fill="#1F2937" x="88" y="63" width="1" height="2"/>
    <rect fill="#E8957A" x="85" y="66" width="3" height="1"/>
    <rect class="shirt" x="80" y="68" width="13" height="11"/>
    <rect class="shirt-dark" x="80" y="77" width="13" height="2"/>
    <rect fill="#F5C6A0" x="78" y="69" width="2" height="8"/><rect fill="#F5C6A0" x="93" y="69" width="2" height="8"/>
    <rect fill="#FCD34D" x="85" y="71" width="3" height="3"/>
    <rect fill="#334155" x="81" y="79" width="11" height="7"/>
    <rect fill="#1E293B" x="86" y="81" width="1" height="5"/>
    <rect fill="#F8FAFC" x="80" y="86" width="6" height="2"/><rect fill="#F8FAFC" x="87" y="86" width="6" height="2"/>
    <!-- Zeitreise: Mit dem Alter kommen graue Schläfen, eine Brille und graue Haare (data-min-age) -->
    <g data-min-age="45" fill="#9CA3AF">
      <rect x="80" y="60" width="2" height="3"/><rect x="90" y="58" width="2" height="3"/>
    </g>
    <g data-min-age="55" fill="#7C3AED">
      <rect x="83" y="62" width="3" height="1"/><rect x="87" y="62" width="3" height="1"/>
      <rect x="83" y="65" width="3" height="1"/><rect x="87" y="65" width="3" height="1"/>
      <rect x="86" y="63" width="1" height="1"/>
    </g>
    <g data-min-age="65" fill="#E5E7EB">
      <rect x="81" y="57" width="11" height="4"/><rect x="80" y="59" width="2" height="4"/>
    </g>
    <!-- Level 7: Krone -->
    <g data-min-level="7" fill="#F59E0B">
      <rect x="82" y="55" width="9" height="2"/>
      <rect x="82" y="53" width="1" height="2"/><rect x="86" y="52" width="1" height="3"/><rect x="90" y="53" width="1" height="2"/>
      <rect fill="#EF4444" x="86" y="55" width="1" height="1"/>
    </g>
  </g>
</svg>
"""

HOTSPOT_BUTTONS = "".join(
    f'<button class="spot" type="button" data-room="{key}" data-box="{x},{y},{w},{h}">'
    f'<span class="tag"><span class="tag-name"></span><span class="tag-value"></span></span></button>'
    for key, (x, y, w, h) in HOTSPOTS.items()
)

HTML = f"""
<div class="home" data-mode="dark">
  <div class="scene">{SVG}{HOTSPOT_BUTTONS}<div class="bubble"></div><div class="flash"></div></div>
  <div class="legend">
    {"".join(f'<button class="item" type="button" data-room="{key}"><span class="item-emoji">{room["emoji"]}</span>'
             f'<span class="item-text"><span class="item-name">{room["name"]}</span>'
             f'<span class="item-value"></span></span></button>' for key, room in logic.ROOMS.items())}
  </div>
</div>
"""

CSS = """
.home {
    /* Farben der Szene, abhängig vom Theme. Die übrigen kommen aus dem Designsystem
       (var(--color-...)); CSS-Variablen erben auch in die Komponente hinein. */
    --wall: #26274D; --wall-stripe: #2F3060; --skirting: #3A3B6E;
    --floor: #6B4423; --plank: #573619; --sky: #1E1B4B; --garage-in: #1E293B;
    font-family: var(--font-family, sans-serif);
    color: var(--color-text);
}
.home[data-mode="light"] {
    --wall: #EDE9FE; --wall-stripe: #DDD6FE; --skirting: #C4B5FD;
    --floor: #C08A5B; --plank: #A9744A; --sky: #93C5FD; --garage-in: #CBD5E1;
}
.scene {
    position: relative;
    max-width: 860px;
    margin: 0 auto;
    border-radius: var(--radius-lg, 20px);
    overflow: hidden;
    border: 1px solid var(--color-border);
    box-shadow: var(--shadow-card);
    container-type: inline-size;   /* erlaubt @container unten: Regeln nach Breite der Szene */
}
.room { display: block; width: 100%; height: auto; }
.wall { fill: var(--wall); } .wall-stripe { fill: var(--wall-stripe); }
.skirting { fill: var(--skirting); } .floor { fill: var(--floor); } .plank rect { fill: var(--plank); }
.sky { fill: var(--sky); } .garage-in { fill: var(--garage-in); }
.rug { fill: var(--color-primary); opacity: 0.55; } .rug-line { fill: var(--color-accent); opacity: 0.6; }
.home[data-mode="light"] .night, .home[data-mode="dark"] .day { display: none; }
.screen { fill: #0F172A; }
.chart rect { fill: var(--color-success); }
.rgb { fill: var(--color-accent); }
.skyline rect { fill: #3F3C8C; }
.home[data-mode="light"] .skyline rect { fill: #94A3B8; }
.bulb.b1 { fill: #FDE68A; } .bulb.b2 { fill: var(--color-accent); } .bulb.b3 { fill: var(--color-info); }
.flame { fill: #FDE68A; }
.shirt { fill: var(--color-primary); } .shirt-dark { fill: var(--color-primary-strong); }

/* Leere Möbel: blass und ohne Inhalt. So sieht man, wo noch etwas fehlt. */
.obj { transition: opacity .2s, filter .2s; }
.obj.empty { opacity: 0.45; filter: grayscale(0.7); }
.obj.empty .fill { display: none; }
.obj.active { filter: brightness(1.15) drop-shadow(0 0 2px var(--color-primary)); opacity: 1; }

/* Unsichtbare Buttons über den Möbeln */
.spot {
    position: absolute;
    background: transparent;
    border: 2px solid transparent;
    border-radius: 6px;
    padding: 0;
    cursor: pointer;
}
.spot:focus-visible { outline: 3px solid var(--color-primary); outline-offset: 2px; }
.tag {
    position: absolute;
    left: 50%; bottom: calc(100% + 4px);
    transform: translateX(-50%) translateY(4px);
    display: flex; flex-direction: column; align-items: center;
    white-space: nowrap;
    background: var(--color-surface);
    color: var(--color-text);
    border: 1px solid var(--color-border);
    border-radius: var(--radius-sm, 10px);
    box-shadow: var(--shadow-card);
    padding: 4px 10px;
    font-size: 0.8rem; line-height: 1.3;
    opacity: 0; pointer-events: none;
    transition: opacity .15s, transform .15s;
    z-index: 2;
}
.tag-name { font-weight: 600; }
.tag-value { color: var(--color-muted); font-variant-numeric: tabular-nums; }
.spot:hover .tag, .spot:focus-visible .tag { opacity: 1; transform: translateX(-50%) translateY(0); }

.home.static .spot, .home.static .item { cursor: default; }

/* Sprechblase der Figur */
.bubble {
    position: absolute;
    left: 47%; top: 41%;
    transform: translate(-50%, -100%);
    background: var(--color-surface);
    color: var(--color-text);
    border: 2px solid var(--color-text);
    border-radius: 8px;
    padding: 2px 8px;
    font-size: 0.75rem; font-weight: 600;
    white-space: nowrap;
    pointer-events: none;
    animation: float 3s ease-in-out infinite;
}
@container (max-width: 520px) { .bubble { display: none; } }

/* Zeitsprung: kurzer Lichtblitz, wenn sich in der Zeitreise das Jahr ändert */
.flash { position: absolute; inset: 0; pointer-events: none; opacity: 0;
         background: radial-gradient(circle, #FFFFFF, var(--color-primary)); }
.flash.go { animation: warp .55s ease-out; }
@keyframes warp { 0% { opacity: .75; } 100% { opacity: 0; } }

/* Kleine Bewegungen: Figur wippt, Münzen funkeln. Aus, wenn das System "weniger Bewegung" will. */
.hero-char { animation: bob 2.4s ease-in-out infinite; }
.sparkle { animation: blink 1.6s steps(2) infinite; }
.sparkle.s2 { animation-delay: .8s; }
.bulb { animation: blink 2.4s steps(2) infinite; }
.bulb.b2 { animation-delay: .8s; } .bulb.b3 { animation-delay: 1.6s; }
@keyframes bob { 50% { transform: translateY(-1px); } }
/* translate statt transform: Die Position der Blase (in %) bleibt so aus der Animation heraus.
   Sonst merkt sich der Browser die Breite der anfangs leeren Blase, und sie verrutscht. */
@keyframes float { 50% { translate: 0 -3px; } }
@keyframes blink { 50% { opacity: 0; } }
@media (prefers-reduced-motion: reduce) {
    .hero-char, .sparkle, .bubble, .bulb, .flash.go { animation: none; }
}

/* Legende unter dem Bild: dieselben Möbel als Liste mit Beträgen, gut lesbar auch am Handy */
.legend {
    max-width: 860px;
    margin: 12px auto 0;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 8px;
}
.item {
    display: flex; align-items: center; gap: 10px;
    text-align: left;
    font: inherit; color: inherit;
    background: var(--color-surface);
    border: 1px solid var(--color-border);
    border-radius: var(--radius-md, 14px);
    padding: 8px 12px;
    cursor: pointer;
    transition: border-color .15s, transform .15s;
}
.item:hover, .item.active { border-color: var(--color-primary); transform: translateY(-1px); }
.item:focus-visible { outline: 3px solid var(--color-primary); outline-offset: 2px; }
.item.empty .item-value { color: var(--color-muted); }
.item-emoji { font-size: 1.3rem; }
.item-text { display: flex; flex-direction: column; min-width: 0; }
.item-name { font-size: 0.8rem; color: var(--color-muted); }
.item-value { font-weight: 600; font-variant-numeric: tabular-nums; }
"""

# Läuft beim ersten Anzeigen und bei jeder neuen data von Python.
JS = """
export default function ({ parentElement, data, setTriggerValue }) {
    const root = parentElement.querySelector(".home");
    root.dataset.mode = data.mode;
    // Einrichtung je nach Level ein- oder ausblenden
    for (const el of root.querySelectorAll("[data-min-level]")) {
        el.style.display = data.level >= Number(el.dataset.minLevel) ? "" : "none";
    }
    for (const el of root.querySelectorAll("[data-min-age]")) {
        el.style.display = (data.age ?? 0) >= Number(el.dataset.minAge) ? "" : "none";
    }
    root.querySelector(".bubble").textContent = data.bubble;
    root.classList.toggle("static", !data.clickable);
    root._clickable = data.clickable;
    // Neues Jahr in der Zeitreise: Animation neu starten (Klasse weg, Layout lesen, Klasse dran)
    if (data.year !== null && root.dataset.year && root.dataset.year !== String(data.year)) {
        const flash = root.querySelector(".flash");
        flash.classList.remove("go");
        void flash.offsetWidth;
        flash.classList.add("go");
    }
    root.dataset.year = data.year ?? "";
    // Die neueste Funktion merken; die Klick-Handler unten werden nur einmal angelegt.
    root._send = setTriggerValue;

    for (const [key, room] of Object.entries(data.rooms)) {
        const filled = room.count > 0;
        // textContent statt innerHTML: Text wird nie als HTML ausgeführt.
        for (const spot of root.querySelectorAll(`.spot[data-room="${key}"]`)) {
            spot.querySelector(".tag-name").textContent = room.name;
            spot.querySelector(".tag-value").textContent = filled ? room.amount
                : data.clickable ? "leer · hier klicken" : "leer";
            spot.setAttribute("aria-label", `${room.name}: ${filled ? room.amount : "noch leer"}`);
        }
        root.querySelector(`.obj[data-room="${key}"]`).classList.toggle("empty", !filled);
        const item = root.querySelector(`.item[data-room="${key}"]`);
        item.classList.toggle("empty", !filled);
        item.querySelector(".item-value").textContent = filled ? room.amount : "noch leer";
    }

    if (!root.dataset.ready) {
        root.dataset.ready = "1";
        // Klickflächen aus Pixel-Koordinaten in Prozent umrechnen
        for (const spot of root.querySelectorAll(".spot")) {
            const [x, y, w, h] = spot.dataset.box.split(",").map(Number);
            Object.assign(spot.style, {
                left: `${x / 192 * 100}%`, top: `${y / 108 * 100}%`,
                width: `${w / 192 * 100}%`, height: `${h / 108 * 100}%`,
            });
        }
        // Hover über Bild oder Legende hebt das Möbelstück an beiden Stellen hervor
        const highlight = (key, on) => {
            for (const el of root.querySelectorAll(`[data-room="${key}"]`)) {
                if (!el.classList.contains("spot")) el.classList.toggle("active", on);
            }
        };
        for (const el of root.querySelectorAll(".spot, .item")) {
            const key = el.dataset.room;
            el.addEventListener("mouseenter", () => highlight(key, true));
            el.addEventListener("mouseleave", () => highlight(key, false));
            el.addEventListener("focus", () => highlight(key, true));
            el.addEventListener("blur", () => highlight(key, false));
            el.addEventListener("click", () => { if (root._clickable) root._send("room", key); });
        }
    }
}
"""

_component = st.components.v2.component("home_scene", html=HTML, css=CSS, js=JS)


def home_scene(assets, theme_mode, level_number, key="home_scene", bubble="Klick auf ein Möbel!",
               year=None, age=None, decimals=2, clickable=True):
    """Zeigt das Zimmer und gibt den Schlüssel des angeklickten Möbelstücks zurück (sonst None).

    Den Wert gibt es nur in dem einen Durchlauf direkt nach dem Klick (ein "Trigger"),
    danach ist er wieder None. So öffnet sich der Dialog genau einmal.

    Für die Zeitreise: year löst beim Wechsel den Zeitsprung aus, age lässt die Figur altern,
    bubble ist ihr Text. Mit clickable=False zeigen die Möbel nur ihre Werte.
    """
    totals = logic.room_totals(assets)
    rooms = {
        room_key: {
            "name": room["name"],
            "amount": logic.format_eur(totals[room_key]["total"], decimals),
            "count": totals[room_key]["count"],
        }
        for room_key, room in logic.ROOMS.items()
    }
    result = _component(data={"mode": theme_mode, "rooms": rooms, "level": level_number,
                              "bubble": bubble, "year": year, "age": age,
                              "clickable": clickable}, key=key,
                        on_room_change=lambda: None)
    return result.room
