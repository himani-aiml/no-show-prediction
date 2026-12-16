"""The talking front-desk scene.

`stage_html(...)` returns one self-contained HTML page (CSS + JS) that the app
shows with streamlit.components.v1.html. Inside it:

  * Nurse Maya "speaks" the question: her mouth changes shape with every letter
    that appears (a simple lip-sync), she blinks, and her head bobs a little.
  * The same words are typed into the dialogue box at the same time.
  * The greeting follows the visitor's own clock (morning / afternoon / evening).
  * Click the dialogue box to skip the typing.

There is no audio at all. Everything is CSS and a small script.
The text "%GREETING%" is replaced in the browser with the right greeting.
"""
import html as _html
import json

SVG = """
<svg class="nurse" width="260" height="295" viewBox="0 0 260 295" xmlns="http://www.w3.org/2000/svg">
<path d="M68 115 C58 175, 62 235, 76 268 L184 268 C198 235, 202 175, 192 115 Z" fill="#3b261d"/>
<path d="M52 295 C56 232, 86 206, 130 206 C174 206, 204 232, 208 295 Z" fill="#f8fafc" stroke="#cbd5e1" stroke-width="2.5"/>
<path d="M104 208 L130 258 L156 208 Z" fill="#2a6f68"/>
<path d="M96 212 C92 248, 108 268, 130 268 C152 268, 168 248, 164 212" fill="none" stroke="#334155" stroke-width="5" stroke-linecap="round"/>
<circle cx="130" cy="272" r="9" fill="#94a3b8" stroke="#334155" stroke-width="3"/>
<rect x="116" y="176" width="28" height="34" rx="10" fill="#f6c7a9"/>
<path d="M84 114 C84 74, 176 74, 176 114 C176 158, 156 184, 130 184 C104 184, 84 158, 84 114 Z" fill="#fde0cc"/>
<ellipse cx="101" cy="144" rx="10" ry="5" fill="#f4978e" opacity="0.55"/>
<ellipse cx="159" cy="144" rx="10" ry="5" fill="#f4978e" opacity="0.55"/>
<g class="eye"><ellipse cx="109" cy="128" rx="7.5" ry="9" fill="#1e293b"/><circle cx="111.5" cy="125" r="2.6" fill="#ffffff"/></g>
<g class="eye"><ellipse cx="151" cy="128" rx="7.5" ry="9" fill="#1e293b"/><circle cx="153.5" cy="125" r="2.6" fill="#ffffff"/></g>
<path d="M98 114 Q109 109 119 114" fill="none" stroke="#3b261d" stroke-width="2.6" stroke-linecap="round"/>
<path d="M141 114 Q151 109 162 114" fill="none" stroke="#3b261d" stroke-width="2.6" stroke-linecap="round"/>
<path id="smile" d="M120 154 Q130 163 140 154" fill="none" stroke="#b5524c" stroke-width="3" stroke-linecap="round"/>
<g id="mouth" style="opacity:0">
<ellipse cx="130" cy="158" rx="9" ry="6" fill="#7a2e2c"/>
<ellipse cx="130" cy="161.5" rx="5" ry="2.4" fill="#e58b86"/>
<rect x="123.5" y="153.4" width="13" height="3.2" rx="1.2" fill="#ffffff"/>
</g>
<path d="M80 118 C82 72, 178 72, 180 118 C168 96, 152 94, 138 112 C128 96, 114 96, 102 114 C94 100, 86 104, 80 118 Z" fill="#4a3025"/>
<path d="M94 76 L104 48 L156 48 L166 76 Z" fill="#ffffff" stroke="#cbd5e1" stroke-width="2"/>
<rect x="126" y="55" width="8" height="16" rx="1.5" fill="#c85a32"/>
<rect x="122" y="59" width="16" height="8" rx="1.5" fill="#c85a32"/>
</svg>
"""

TEMPLATE = """<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<style>
html, body {margin: 0; padding: 0; background: transparent; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;}
.vn-scene {position: relative; width: 100%; height: 360px; border-radius: 18px 18px 0 0; border: 3px solid #6b4c35;
  border-bottom: none; box-sizing: border-box;
  background: radial-gradient(circle at 22% 28%, rgba(255,248,231,0.9) 0%, rgba(255,248,231,0) 42%),
              linear-gradient(180deg, #dce8e4 0%, #efe6d8 64%, #c9b59c 64%, #b39b7d 100%);
  overflow: hidden; box-shadow: 0 12px 32px rgba(0,0,0,0.45);}
.clinic-window {position: absolute; top: 34px; left: 54px; width: 210px; height: 135px;
  background: linear-gradient(180deg, #b8dce8 0%, #e4f1f5 100%); border: 5px solid #7c5c43; border-radius: 8px;
  box-shadow: inset 0 0 18px rgba(255,255,255,0.7);}
.clinic-window::after {content: ""; position: absolute; left: 50%; top: 0; width: 4px; height: 100%; background: #7c5c43;}
.clinic-board {position: absolute; top: 44px; right: 54px; width: 250px; background: #faf3e8; border: 3px solid #7c5c43;
  border-radius: 10px; padding: 10px 14px; color: #2c211b; font-size: 0.84rem; box-shadow: 0 6px 14px rgba(0,0,0,0.12);}
.hud-bar {position: absolute; top: 14px; left: 18px; display: flex; gap: 10px; z-index: 5; flex-wrap: wrap; max-width: 80%;}
.hud-chip {background: rgba(35,25,20,0.86); color: #fdf6ec; border: 1.5px solid #d4a373; padding: 5px 12px;
  border-radius: 999px; font-size: 0.8rem; font-weight: 600;}
.character-stage {position: absolute; bottom: -6px; left: 50%; transform: translateX(-50%); z-index: 3;}
.nurse {display: block; transform-origin: 50% 100%; animation: breathe 4s ease-in-out infinite;}
.speaking .nurse {animation: talk .42s ease-in-out infinite alternate;}
@keyframes breathe {0%,100% {transform: translateY(0);} 50% {transform: translateY(-2px);}}
@keyframes talk {from {transform: translateY(0) rotate(-0.5deg);} to {transform: translateY(-3px) rotate(0.6deg);}}
.eye {transform-box: fill-box; transform-origin: center; animation: blink 4.6s infinite;}
@keyframes blink {0%, 93%, 100% {transform: scaleY(1);} 96% {transform: scaleY(0.08);}}
#mouth {transform-box: fill-box; transform-origin: center; transition: transform .06s linear, opacity .06s linear;}
.vn-dialogue {background: linear-gradient(180deg, #fdf8f0 0%, #f4eadc 100%); border: 3px solid #6b4c35;
  border-radius: 0 0 18px 18px; padding: 20px 28px 18px 28px; color: #231914; box-shadow: 0 16px 36px rgba(0,0,0,0.5);
  cursor: pointer; position: relative; box-sizing: border-box;}
.vn-nameplate {display: inline-block; background: #2a6f68; color: #fff; font-weight: 700; font-size: 0.92rem;
  padding: 4px 16px; border-radius: 8px; margin-bottom: 10px;}
.vn-text {font-size: 1.15rem; line-height: 1.55; color: #231914; font-weight: 500; margin: 0;}
.hid {visibility: hidden;}
.hint {position: absolute; right: 18px; bottom: 8px; font-size: 0.72rem; color: #8a7663;}
.next-arrow {position: absolute; right: 22px; bottom: 6px; color: #c85a32; font-size: 1.1rem; display: none;
  animation: bounce 1s ease-in-out infinite;}
@keyframes bounce {0%,100% {transform: translateY(0);} 50% {transform: translateY(4px);}}
.follow {margin-top: 12px; padding: 10px 14px; border-radius: 8px; font-size: 0.98rem; font-weight: 600; visibility: hidden;
  opacity: 0; transition: opacity .4s;}
.follow.on {visibility: visible; opacity: 1;}
.follow.safe {background: #d9efe9; border-left: 5px solid #2a6f68; color: #103834;}
.follow.warn {background: #f9e3d4; border-left: 5px solid #c85a32; color: #4a1c0b;}
.sr {position: absolute; left: -9999px;}
</style></head>
<body>
<div id="root" class="">
  <div class="vn-scene">
    <div class="hud-bar">__CHIPS__</div>
    <div class="clinic-window"></div>
    <div class="clinic-board">__BOARD__<br>Time: <span id="clock"></span></div>
    <div class="character-stage" id="stage">__SVG__</div>
  </div>
  <div class="vn-dialogue" id="dlg" title="Click to skip">
    <div class="vn-nameplate">__PLATE__</div>
    <p class="vn-text" aria-live="polite"><span id="shown"></span><span id="rest" class="hid"></span></p>
    __FOLLOW__
    <span class="hint" id="hint">click to skip</span><span class="next-arrow" id="arrow">&#9660;</span>
  </div>
</div>
<script>
(function () {
  var PLAIN = __PLAIN__;
  var RICH = __RICH__;
  var ANIMATE = __ANIMATE__;
  var SPEED = 30;                       // milliseconds per letter

  // ---- greeting follows the visitor's clock
  var now = new Date(), h = now.getHours();
  var greeting = h >= 5 && h < 12 ? "Good morning" : h >= 12 && h < 17 ? "Good afternoon" : h >= 17 && h < 21 ? "Good evening" : "Hello";
  var t = PLAIN.split("%GREETING%").join(greeting);
  var rich = RICH === null ? null : RICH.split("%GREETING%").join(greeting);
  var mm = now.getMinutes();
  document.getElementById("clock").textContent = ((h % 12) || 12) + ":" + (mm < 10 ? "0" : "") + mm + (h < 12 ? " AM" : " PM");

  var shown = document.getElementById("shown"), rest = document.getElementById("rest");
  var stage = document.getElementById("stage"), mouth = document.getElementById("mouth"), smile = document.getElementById("smile");
  var follow = document.getElementById("follow"), hint = document.getElementById("hint"), arrow = document.getElementById("arrow");
  var full = '"' + t + '"';
  var idx = 0, timer = null, done = false;

  // ---- lip-sync: mouth shape from the letter being typed
  var SHAPES = {
    closed: null,
    half:   "scale(1.1,0.65)",
    wide:   "scale(1.35,1.3)",
    ee:     "scale(1.45,0.7)",
    oo:     "scale(0.75,1.15)",
    fv:     "scale(1.0,0.3)"
  };
  function shapeFor(c) {
    c = (c || " ").toLowerCase();
    if ("a".indexOf(c) === 0) return "wide";
    if ("ei".indexOf(c) >= 0 && c !== "") return "ee";
    if ("ou".indexOf(c) >= 0 && c !== "") return "oo";
    if ("bmp".indexOf(c) >= 0 && c !== "") return "closed";
    if ("fv".indexOf(c) >= 0 && c !== "") return "fv";
    if (/[a-z]/.test(c)) return "half";
    return "closed";                   // space, comma, full stop, digits...
  }
  function setMouth(name) {
    if (name === "closed" || !SHAPES[name]) {
      mouth.style.opacity = 0; smile.style.opacity = 1; mouth.style.transform = "scale(0.6,0.3)";
    } else {
      mouth.style.opacity = 1; smile.style.opacity = 0; mouth.style.transform = SHAPES[name];
    }
  }

  function fit() {                      // ask the page to make this frame exactly as tall as the content
    try {
      var hgt = Math.ceil(document.getElementById("root").getBoundingClientRect().height) + 4;
      if (window.frameElement) { window.frameElement.style.height = hgt + "px"; window.frameElement.setAttribute("height", hgt); }
    } catch (e) {}
  }

  function finish() {
    if (done) return;
    done = true;
    clearInterval(timer);
    document.getElementById("root").classList.remove("speaking");
    stage.classList.remove("speaking");
    setMouth("closed");
    if (rich !== null) { shown.innerHTML = rich; } else { shown.textContent = full; }
    rest.textContent = "";
    if (follow) follow.classList.add("on");
    hint.style.display = "none";
    arrow.style.display = "block";
    fit();
  }

  function tick() {
    idx++;
    shown.textContent = full.slice(0, idx);
    rest.textContent = full.slice(idx);
    setMouth(shapeFor(full.charAt(idx - 1)));
    if (idx >= full.length) finish();
  }

  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  rest.textContent = full;              // reserve the final layout so the box never jumps
  fit();
  window.addEventListener("resize", fit);
  document.getElementById("dlg").addEventListener("click", finish);

  if (!ANIMATE || reduce) {
    finish();
  } else {
    stage.classList.add("speaking");
    timer = setInterval(tick, SPEED);
  }
  window.__nurse = {finish: finish, state: function () {return {done: done, idx: idx, text: t, greeting: greeting};}};
})();
</script>
</body></html>
"""


def _js(value):
    """JSON for embedding inside a <script>: safe against </script> and line separators."""
    return (json.dumps(value, ensure_ascii=False)
            .replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def stage_html(chips, board, plate, speech, rich=None, follow="", follow_kind="safe", animate=True):
    """
    chips      list of short strings for the little labels at the top
    board      HTML for the patient-log board (the caller escapes any dynamic text)
    plate      name label above the dialogue, plain text
    speech     what Maya says, plain text. "%GREETING%" is swapped for the right greeting in the browser.
    rich       the same sentence with <strong> etc. (shown when typing ends), or None
    follow     optional text for the coloured box under the sentence
    animate    False = show the finished text at once (used when only another field changed)
    """
    chips_html = "".join(f'<span class="hud-chip">{_html.escape(c)}</span>' for c in chips)
    follow_html = (f'<div class="follow {follow_kind}" id="follow">{_html.escape(follow)}</div>' if follow else "")
    out = TEMPLATE
    for key, val in (("__CHIPS__", chips_html), ("__BOARD__", board), ("__SVG__", SVG),
                     ("__PLATE__", _html.escape(plate)), ("__FOLLOW__", follow_html)):
        out = out.replace(key, val)
    out = out.replace("__PLAIN__", _js(speech))
    out = out.replace("__RICH__", _js(rich))
    out = out.replace("__ANIMATE__", "true" if animate else "false")
    return out
