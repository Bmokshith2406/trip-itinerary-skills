"""Print to PDF, check that every page fits, and make preview images, using headless Chrome only (no Node)."""
import json, os, re, subprocess, tempfile, urllib.parse

CANDIDATES = [os.environ.get("CHROME", ""), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium",
              "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe"]

CHECK_JS = """<script>document.fonts.ready.then(()=>setTimeout(()=>{const out=[];
document.querySelectorAll('.page').forEach((p,i)=>{const box=(p.querySelector('.inner')||p).getBoundingClientRect();
 const name=e=>'<'+e.tagName.toLowerCase()+(e.className&&e.className.baseVal===undefined?' class="'+e.className+'"':'')+'>';
 for(const e of p.querySelectorAll('.days,.day,.db,.cbody,.cside,.cmap,.two,.tk,.obody,.left,.right,.list,.list li,.sharebox,.staygrid .stay,.route li,.pax'))
  if(e.scrollHeight>e.clientHeight+1||e.scrollWidth>e.clientWidth+1)out.push('page '+(i+1)+': '+name(e)+' overflows by '+(e.scrollHeight-e.clientHeight)+'px down, '+(e.scrollWidth-e.clientWidth)+'px across');
 for(const e of p.querySelectorAll('.inner *,.cbody *,.obody *')){if(e.closest('svg')&&e.tagName!=='svg')continue;const b=e.getBoundingClientRect();if(!b.width)continue;
  if(b.bottom>box.bottom+1.5||b.right>box.right+1.5){out.push('page '+(i+1)+': '+name(e)+' runs '+Math.round(Math.max(b.bottom-box.bottom,b.right-box.right))+'px past the page area');break;}}
 for(const d of p.querySelectorAll('.db')){const t=d.querySelector('.tl');if(t&&t.getBoundingClientRect().bottom>d.getBoundingClientRect().bottom+1)out.push('page '+(i+1)+': a day\\'s stop list is taller than its space');}
});
document.documentElement.setAttribute('data-fit',encodeURIComponent(JSON.stringify({pages:document.querySelectorAll('.page').length,problems:out,fonts:[...new Set([...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family))]})));},300));</script>"""


def find():
    for c in CANDIDATES:
        if c and os.path.exists(c):
            return c
    raise SystemExit("No Chrome found. Install Google Chrome, or set the CHROME environment variable to a Chromium-based browser.")


def _run(args, timeout=180):
    return subprocess.run([find(), "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars", "--virtual-time-budget=20000"] + args, capture_output=True, text=True, timeout=timeout)


def _url(path):
    return "file://" + urllib.parse.quote(os.path.abspath(path))


def pdf(html_path, pdf_path):
    _run(["--no-pdf-header-footer", f"--print-to-pdf={pdf_path}", _url(html_path)])
    data = open(pdf_path, "rb").read().decode("latin1")
    return len(re.findall(r"/Type\s*/Page[^s]", data))


def check(html_path):
    """Lay the page out in Chrome and report anything that spills past its box or its page."""
    src = open(html_path).read().replace("</body>", CHECK_JS + "</body>")
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, dir=os.path.dirname(html_path)) as f:
        f.write(src)
    try:
        dom = _run(["--dump-dom", _url(f.name)]).stdout
    finally:
        os.unlink(f.name)
    m = re.search(r'data-fit="([^"]+)"', dom)
    if not m:
        return {"pages": 0, "problems": ["the fit check did not run (Chrome returned no result)"], "fonts": []}
    return json.loads(urllib.parse.unquote(m.group(1)))


def previews(html_path, out_prefix, pages, scale=2):
    """One PNG per page, so the result can be looked at before it is sent to anyone."""
    src = open(html_path).read()
    made = []
    for n in range(1, pages + 1):
        css = f"<style>html,body{{background:#fff!important;padding:0!important;margin:0!important}}.toolbar{{display:none!important}}.page{{display:none!important;margin:0!important;box-shadow:none!important}}.page:nth-of-type({n}){{display:block!important}}</style>"
        with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, dir=os.path.dirname(html_path)) as f:
            f.write(src.replace("</head>", css + "</head>"))
        png = f"{out_prefix}-{n}.png"
        try:
            _run([f"--screenshot={png}", "--window-size=794,1123", f"--force-device-scale-factor={scale}", _url(f.name)])
        finally:
            os.unlink(f.name)
        made.append(png)
    return made
