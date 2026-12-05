import base64
import io
import mimetypes
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from flask import Flask, Response, redirect, render_template_string, request, send_file

app = Flask(__name__)

# --- 1. REPO & FILE PATHS ---
BASE_DIR = Path(__file__).resolve().parent.parent
IMAGES_DIR = BASE_DIR / "Images"
MAGAZINES_DIR = BASE_DIR / "Magazines"
NOTICES_DIR = BASE_DIR / "Notices"
VIDEOS_DIR = BASE_DIR / "Videos"
PDF_DIR = BASE_DIR / "pdfs"

ZIP_FILENAMES = [
    "WhatsApp Unknown 2026-11-18 at 13.03.39.zip",
    "WhatsApp Unknown 2026-11-18 at 13.03.45.zip",
    "WhatsApp Unknown 2026-11-18 at 13.03.49.zip",
]

GITHUB_RAW_BASE = "https://raw.githubusercontent.com/SristiSarkarMCKV/AAZ-WBSU/main"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}

# --- 2. WEBSITE DATA ---
PAGES = ["Home", "Alumni Corner", "Magazines & Gallery"]

ORG_TITLE_LINE_1 = "ALUMNI ASSOCIATION OF ZOOLOGY"
ORG_TITLE_LINE_2 = "WEST BENGAL STATE UNIVERSITY"
ORG_TITLE_FULL = f"{ORG_TITLE_LINE_1} {ORG_TITLE_LINE_2}"
ORG_REG = "Estd. 2019, WB ACT XXVI of 1961, No. S0003817 of 2018-2019"
ORG_LOC = "Berunanpukuria, P.O. – Malikapur, Barasat, PIN - 700126"

VISION_TEXT = (
    "To keep the spirit of our Department of Zoology, WBSU alive long after graduation—building "
    "lifelong alumni bonding, deeper institutional and departmental connections, and an open space "
    "for knowledge exchange, where we back each other’s research and career dreams while coming "
    "together for community welfare and meaningful social activities. We follow the idea— "
    "\"Growing together, giving back to our alumni and backing every path.\""
)

MISSION_INTRO = (
    "Our department gave us more than a degree—it gave us curiosity, friendships, and a shared sense "
    "of purpose. Our mission is to carry that forward together:"
)

MISSION_PILLARS = [
    {
        "title": "Stay Connected Beyond the Classroom",
        "detail": (
            "Keep lifelong alumni bonding and institutional and departmental bonding alive through real "
            "conversations, reunions, and honest knowledge exchange—so no matter where life takes us, "
            "we always feel at home in our department."
        ),
    },
    {
        "title": "Show Up for Those Who Need a Hand",
        "detail": (
            "Bridge the gap between alumni who can help and students, peers, or neighbors who need "
            "support—whether that means guiding a confused junior, helping with fees, or simply being "
            "there when someone needs a break."
        ),
    },
    {
        "title": "Back Every Dream—In Research and Beyond",
        "detail": (
            "Stand behind students and fellow alumni pursuing scientific research or any other career "
            "path—from academia and biotech to teaching, civil services, or entrepreneurship—with "
            "mentorship, practical advice, and association-backed support."
        ),
    },
    {
        "title": "Give Back Through Real Action",
        "detail": (
            "Take our love for the life sciences out into the world through social activities and "
            "community welfare drives—like health camps, awareness programs, and local environmental "
            "work—that make a tangible difference in people’s lives."
        ),
    },
    {
        "title": "Build a Strong Professional Network",
        "detail": (
            "Develop a supportive professional network where alumni from diverse fields can connect, "
            "share opportunities, exchange experiences, and help one another grow through "
            "collaborations, referrals, and career guidance."
        ),
    },
    {
        "title": "Strengthen Our Department, Enrich Its Legacy",
        "detail": (
            "Contribute to the academic growth and development of our department by supporting its "
            "initiatives, encouraging student participation, facilitating academic resources, and "
            "building stronger alumni–institution partnerships."
        ),
    },
    {
        "title": "Celebrate Excellence and Recognise Achievements",
        "detail": (
            "Acknowledge and celebrate the academic, professional, research, entrepreneurial, and "
            "social achievements of our alumni and students, inspiring future generations to pursue "
            "their ambitions with confidence."
        ),
    },
]

COMMITTEE_MEMBERS = [
    {
        "role": "President",
        "name": "Dr. Anirban Sen",
        "details": "Department of Zoology, WBSU • Senior Academic Mentor",
        "email": "president@alumniassoc.org",
    },
    {
        "role": "Vice President",
        "name": "Smt. Gargi Mukherjee",
        "details": "Alumni Outreach & Research Coordination Lead",
        "email": "vp@alumniassoc.org",
    },
    {
        "role": "General Secretary",
        "name": "Sri Sourav Chatterjee",
        "details": "Executive Operations & Batch Coordination",
        "email": "gs@alumniassoc.org",
    },
    {
        "role": "Treasurer",
        "name": "Sri Debashis Roy",
        "details": "Financial Stewardship, Grants & Welfare Fund",
        "email": "treasurer@alumniassoc.org",
    },
]

ALUMNI_PDFS = [
    {"year": "Batch of 2020", "filename": "alumni_2020.pdf"},
    {"year": "Batch of 2021", "filename": "alumni_2021.pdf"},
    {"year": "Batch of 2022", "filename": "alumni_2022.pdf"},
    {"year": "Batch of 2023", "filename": "alumni_2023.pdf"},
]

MAGAZINE_ITEMS = [
    {
        "filename": "Onuronon,23.pdf",
        "ascii_name": "Onuronon_23.pdf",
        "label": "Onuronon,23",
        "raw_url": "https://raw.githubusercontent.com/SristiSarkarMCKV/AAZ-WBSU/main/Magazines/Onuronon%2C23.pdf",
    },
    {
        "filename": "anuranan,2026_compressed.pdf",
        "ascii_name": "anuranan_2026_compressed.pdf",
        "label": "anuranan,2026_compressed",
        "raw_url": "https://raw.githubusercontent.com/SristiSarkarMCKV/AAZ-WBSU/main/Magazines/anuranan%2C2026_compressed.pdf",
    },
    {
        "filename": "অনুরণন,২০২৫_compressed.pdf",
        "ascii_name": "anuranan_2025_compressed.pdf",
        "label": "অনুরণন,২০২৫_compressed",
        "raw_url": "https://raw.githubusercontent.com/SristiSarkarMCKV/AAZ-WBSU/main/Magazines/%E0%A6%85%E0%A6%A8%E0%A7%81%E0%A6%B0%E0%A6%A3%E0%A6%A8%2C%E0%A7%A8%E0%A7%A6%E0%A7%A8%E0%A7%AB_compressed.pdf",
    },
]

# Optional explicit list; any PDFs uploaded into `Notices/` are also picked up automatically.
NOTICE_ITEMS: list[dict[str, str]] = []

NOTABLE_ALUMNI = [
    {"name": "Subhojit Das", "position": "Senior Scientist, ISRO", "email": "subhojit.das@example.com"},
    {"name": "Riya Chakraborty", "position": "IAS Officer, Govt. of West Bengal", "email": "riya.ias@example.com"},
    {"name": "Kaushik Bose", "position": "VP of Engineering, Google", "email": "kaushik.b@example.com"},
]

CONTACT_INFO = {
    "address": ORG_LOC,
    "phone": "+91 98765 43210",
    "email": "contact@alumniassoc.org",
}

_GALLERY_CACHE: list[tuple[str, str]] | None = None
_LOGO_CACHE: str | None = None


def _is_mobile_user_agent(user_agent: str) -> bool:
    ua = (user_agent or "").lower()
    mobile_tokens = (
        "android",
        "iphone",
        "ipod",
        "ipad",
        "windows phone",
        "mobile",
        "opera mini",
        "blackberry",
    )
    return any(token in ua for token in mobile_tokens)


def _sanitize_ascii_filename(filename: str) -> str:
    ascii_chars = [ch if ch.isalnum() or ch in ("-", "_", ".") else "_" for ch in filename]
    cleaned = "".join(ascii_chars).strip("_")
    if not cleaned.lower().endswith(".pdf"):
        cleaned = f"{cleaned or 'notice'}.pdf"
    return cleaned


def get_published_notices() -> list[dict[str, str]]:
    discovered: list[dict[str, str]] = []
    seen_filenames: set[str] = set()

    if NOTICES_DIR.exists() and NOTICES_DIR.is_dir():
        for pdf_path in sorted(NOTICES_DIR.glob("*.pdf"), key=lambda p: p.name.lower()):
            fname = pdf_path.name
            if fname in seen_filenames:
                continue
            seen_filenames.add(fname)
            discovered.append(
                {
                    "filename": fname,
                    "ascii_name": _sanitize_ascii_filename(fname),
                    "label": pdf_path.stem,
                    "raw_url": f"{GITHUB_RAW_BASE}/Notices/{urllib.parse.quote(fname)}",
                }
            )

    for item in NOTICE_ITEMS:
        fname = item.get("filename", "").strip()
        if not fname or fname in seen_filenames:
            continue
        seen_filenames.add(fname)
        discovered.append(
            {
                "filename": fname,
                "ascii_name": item.get("ascii_name") or _sanitize_ascii_filename(fname),
                "label": item.get("label") or Path(fname).stem,
                "raw_url": item.get("raw_url") or f"{GITHUB_RAW_BASE}/Notices/{urllib.parse.quote(fname)}",
            }
        )

    return discovered


def _fetch_bytes(local_path: Path, raw_url: str) -> bytes | None:
    if local_path.exists():
        try:
            return local_path.read_bytes()
        except Exception:
            pass
    try:
        req = urllib.request.Request(raw_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read()
    except Exception:
        return None


def get_transparent_logo_uri() -> str:
    global _LOGO_CACHE
    if _LOGO_CACHE is None:
        logo_path = IMAGES_DIR / "Logo transparent.png"
        raw_url = f"{GITHUB_RAW_BASE}/Images/{urllib.parse.quote('Logo transparent.png')}"
        data = _fetch_bytes(logo_path, raw_url)
        if data:
            b64 = base64.b64encode(data).decode("ascii")
            _LOGO_CACHE = f"data:image/png;base64,{b64}"
        else:
            _LOGO_CACHE = raw_url
    return _LOGO_CACHE


def load_zip_gallery_items(seconds_per_image: float = 4.0) -> tuple[list[tuple[str, str]], float]:
    global _GALLERY_CACHE
    if _GALLERY_CACHE is None:
        items: list[tuple[str, str]] = []
        for zname in ZIP_FILENAMES:
            local_candidate = IMAGES_DIR / zname
            raw_url = f"{GITHUB_RAW_BASE}/Images/{urllib.parse.quote(zname)}"
            zip_bytes = _fetch_bytes(local_candidate, raw_url)
            if not zip_bytes:
                continue

            with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
                for member in sorted(zf.infolist(), key=lambda m: m.filename):
                    if member.is_dir():
                        continue
                    ext = Path(member.filename).suffix.lower()
                    clean_name = Path(member.filename).name
                    if ext in IMAGE_EXTENSIONS and not clean_name.startswith("._"):
                        mime_type, _ = mimetypes.guess_type(clean_name)
                        if not mime_type:
                            mime_type = "image/jpeg"
                        raw_img = zf.read(member)
                        b64 = base64.b64encode(raw_img).decode("ascii")
                        items.append((f"data:{mime_type};base64,{b64}", clean_name))

        _GALLERY_CACHE = items

    duration = max(len(_GALLERY_CACHE) * seconds_per_image, 16.0)
    return _GALLERY_CACHE, duration


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta id="viewportMeta" name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Alumni Association of Zoology — WBSU</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700;800&family=Cormorant+Garamond:ital,wght@0,600;0,700;1,600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <script src="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js"></script>
  <style>
    /* Default: Dark Theme */
    :root {
      --bg-gradient: linear-gradient(160deg, #051121 0%, #091d36 52%, #051224 100%);
      --text-main: #eef6ff;
      --text-muted: #9ec5e8;
      --heading-color: #7cc4fa;
      --subheading-color: #ffd180;
      --accent: #58b4ff;
      --accent-soft: rgba(88, 180, 255, 0.16);
      --nav-bg: rgba(7, 21, 41, 0.94);
      --nav-border: rgba(124, 196, 250, 0.25);
      --theme-btn-bg: #dff0ff;
      --theme-btn-text: #071e38;
      --theme-btn-border: #9bcaf7;
      --contact-bg: linear-gradient(180deg, #020812 0%, #01050c 100%);
      --contact-border: #1e3a5f;
      --contact-heading: #9ad2ff;
      --bottom-bar-bg: #010409;
      --bottom-bar-text: #8ab4dc;
      --dark-video-screen-bg: radial-gradient(circle at 50% 45%, #0D3682 0%, #0A2D6E 58%, #072357 100%);
      --light-video-screen-bg: radial-gradient(circle at 50% 45%, #BFE4FB 0%, #A6D5F6 58%, #9BCBF0 100%);
      --loader-bg: radial-gradient(circle at 50% 45%, #0D3682 0%, #0A2D6E 58%, #072357 100%);
      --logo-filter: drop-shadow(0 0 14px rgba(154, 214, 255, 0.55)) drop-shadow(0 4px 10px rgba(0, 0, 0, 0.65));
      --scrollbar-track: #07172b;
      --scrollbar-thumb: #d62828;
      --scrollbar-thumb-hover: #ef233c;
    }

    /* Light Theme */
    body.light-theme {
      --bg-gradient: linear-gradient(160deg, #cce6ff 0%, #e5f2ff 52%, #d2e9ff 100%);
      --text-main: #09223b;
      --text-muted: #285078;
      --heading-color: #0c4a8a;
      --subheading-color: #8b3a12;
      --accent: #1261b5;
      --accent-soft: rgba(18, 97, 181, 0.12);
      --nav-bg: rgba(226, 241, 255, 0.95);
      --nav-border: rgba(18, 97, 181, 0.25);
      --theme-btn-bg: #081c36;
      --theme-btn-text: #eef6ff;
      --theme-btn-border: #193f6e;
      --contact-bg: linear-gradient(180deg, #8ab7e6 0%, #6d9fd6 100%);
      --contact-border: #4879b0;
      --contact-heading: #062547;
      --bottom-bar-bg: #5889bf;
      --bottom-bar-text: #061d36;
      --dark-video-screen-bg: radial-gradient(circle at 50% 45%, #0D3682 0%, #0A2D6E 58%, #072357 100%);
      --light-video-screen-bg: radial-gradient(circle at 50% 45%, #BFE4FB 0%, #A6D5F6 58%, #9BCBF0 100%);
      --loader-bg: radial-gradient(circle at 50% 45%, #BFE4FB 0%, #A6D5F6 58%, #9BCBF0 100%);
      --logo-filter: drop-shadow(0 4px 12px rgba(6, 37, 71, 0.35)) contrast(1.08);
      --scrollbar-track: #d9ecff;
      --scrollbar-thumb: #d62828;
      --scrollbar-thumb-hover: #b81d1d;
    }

    * {
      box-sizing: border-box;
    }

    html {
      scrollbar-width: thin;
      scrollbar-color: var(--scrollbar-thumb) var(--scrollbar-track);
    }

    html::-webkit-scrollbar {
      width: 12px;
    }

    html::-webkit-scrollbar-track {
      background: var(--scrollbar-track);
    }

    html::-webkit-scrollbar-thumb {
      background: var(--scrollbar-thumb);
      border-radius: 999px;
      border: 2px solid var(--scrollbar-track);
    }

    html::-webkit-scrollbar-thumb:hover {
      background: var(--scrollbar-thumb-hover);
    }

    html, body {
      margin: 0;
      padding: 0;
      min-height: 100vh;
      background: var(--bg-gradient);
      color: var(--text-main);
      font-family: "Plus Jakarta Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      text-align: center;
      transition: background 0.25s ease, color 0.25s ease;
    }

    /* Website opening video screen: full-bleed desktop framing */
    .opening-video-screen {
      position: fixed;
      inset: 0;
      width: 100vw;
      height: 100vh;
      height: 100dvh;
      z-index: 20000;
      background-color: #0A2D6E;
      background-image: radial-gradient(circle at 50% 45%, #0D3682 0%, #0A2D6E 58%, #072357 100%);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 0;
      overflow: hidden;
      opacity: 1;
      transition: opacity 0.35s ease;
    }

    .opening-video-screen.dark-video-screen {
      background-color: #0A2D6E;
      background-image: radial-gradient(circle at 50% 45%, #0D3682 0%, #0A2D6E 58%, #072357 100%);
    }

    .opening-video-screen.light-video-screen {
      background-color: #A6D5F6;
      background-image: radial-gradient(circle at 50% 45%, #BFE4FB 0%, #A6D5F6 58%, #9BCBF0 100%);
    }

    .opening-video-screen.hidden {
      display: none;
      opacity: 0;
      pointer-events: none;
    }

    .opening-video-screen video {
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
      mix-blend-mode: normal;
      -webkit-mask-image:
        linear-gradient(to right, rgba(0, 0, 0, 0) 0%, #000 8%, #000 92%, rgba(0, 0, 0, 0) 100%),
        linear-gradient(to bottom, rgba(0, 0, 0, 0) 0%, #000 10%, #000 90%, rgba(0, 0, 0, 0) 100%);
      -webkit-mask-composite: source-in;
      mask-image:
        linear-gradient(to right, rgba(0, 0, 0, 0) 0%, #000 8%, #000 92%, rgba(0, 0, 0, 0) 100%),
        linear-gradient(to bottom, rgba(0, 0, 0, 0) 0%, #000 10%, #000 90%, rgba(0, 0, 0, 0) 100%);
      mask-composite: intersect;
    }

    .top-nav-bar {
      position: sticky;
      top: 0;
      z-index: 9999;
      background: var(--nav-bg);
      border-bottom: 1px solid var(--nav-border);
      padding: 10px 20px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 14px;
      backdrop-filter: blur(8px);
    }

    .nav-spacer {
      flex: 1;
    }

    .page-tabs {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: center;
      gap: 14px;
    }

    .page-tab-link {
      text-decoration: none;
      color: var(--text-main);
      padding: 10px 12px;
      font-family: "Cormorant Garamond", Georgia, serif;
      font-weight: 700;
      font-size: 1.12rem;
      letter-spacing: 0.02em;
      transition: color 0.2s ease;
    }

    .page-tab-link:hover {
      color: var(--heading-color);
    }

    .page-tab-link.active {
      color: var(--heading-color);
      text-decoration: underline;
      text-underline-offset: 6px;
      text-decoration-thickness: 2.5px;
    }

    .extreme-right-theme {
      flex: 1;
      display: flex;
      justify-content: flex-end;
    }

    .theme-opposite-btn {
      background-color: var(--theme-btn-bg);
      color: var(--theme-btn-text);
      border: 1.5px solid var(--theme-btn-border);
      border-radius: 8px;
      padding: 10px 14px;
      font-family: "Cinzel", Georgia, serif;
      font-size: 0.85rem;
      font-weight: 800;
      letter-spacing: 0.04em;
      cursor: pointer;
      line-height: 1;
      transition: transform 0.15s ease, opacity 0.2s ease;
    }

    .theme-opposite-btn:hover {
      transform: translateY(-1px);
      opacity: 0.92;
    }

    .container {
      max-width: 1120px;
      margin: 0 auto;
      padding: 44px 22px 60px 22px;
      text-align: center;
    }

    @keyframes scrollAcrossScreen {
      0% { transform: translateX(0%); }
      100% { transform: translateX(-50%); }
    }

    .logo-fixed-stage {
      background: transparent;
      border: none;
      box-shadow: none;
      padding: 6px 12px;
      margin: 0 auto 14px auto;
      display: flex;
      align-items: center;
      justify-content: center;
    }

    .top-logo-img {
      height: 156px;
      width: auto;
      max-width: 420px;
      background: transparent !important;
      border: none !important;
      box-shadow: none !important;
      mix-blend-mode: normal !important;
      filter: var(--logo-filter);
      object-fit: contain;
      display: block;
      animation: none !important;
      transform: none !important;
    }

    .hero-header {
      margin: 0 auto 68px auto;
      max-width: 980px;
      text-align: center;
      background: transparent;
    }

    .hero-title-line {
      font-family: "Cinzel", Georgia, serif;
      color: var(--heading-color);
      font-size: 1.95rem;
      font-weight: 800;
      margin: 8px 0 6px 0;
      line-height: 1.25;
      letter-spacing: 0.04em;
    }

    .hero-reg {
      font-family: "Cormorant Garamond", Georgia, serif;
      color: var(--subheading-color);
      font-size: 1.2rem;
      font-weight: 700;
      font-style: italic;
      margin: 10px 0 4px 0;
    }

    .hero-loc {
      color: var(--text-muted);
      font-size: 0.98rem;
      margin: 0;
    }

    .section-header {
      font-family: "Cinzel", Georgia, serif;
      color: var(--heading-color);
      font-size: 1.58rem;
      font-weight: 700;
      margin: 84px 0 26px 0;
      letter-spacing: 0.04em;
      text-align: center;
    }

    .section-header:first-child {
      margin-top: 24px;
    }

    .pillar-heading {
      font-family: "Cormorant Garamond", Georgia, serif;
      color: var(--subheading-color);
      font-size: 1.34rem;
      font-weight: 700;
      margin: 38px 0 10px 0;
      text-align: center;
    }

    .body-copy {
      max-width: 900px;
      margin: 0 auto 24px auto;
      color: var(--text-main);
      font-size: 1rem;
      line-height: 1.8;
      text-align: center;
    }

    .muted-copy {
      max-width: 900px;
      margin: 0 auto 24px auto;
      color: var(--text-muted);
      font-size: 0.96rem;
      line-height: 1.72;
      text-align: center;
    }

    /* Uncropped auto-scrolling strip (photos scroll bar) */
    .auto-scroll-wrapper {
      width: 100%;
      overflow: hidden;
      padding: 14px 0;
      margin: 0 auto 56px auto;
    }

    .auto-scroll-track {
      display: flex;
      align-items: center;
      width: max-content;
      gap: 18px;
      animation-name: scrollAcrossScreen;
      animation-timing-function: linear;
      animation-iteration-count: infinite;
    }

    .auto-scroll-wrapper:hover .auto-scroll-track {
      animation-play-state: paused;
    }

    .scroll-slide-card {
      flex: 0 0 auto;
      height: 220px;
      min-width: 150px;
      max-width: 420px;
      display: flex;
      align-items: center;
      justify-content: center;
    }

    .scroll-slide-card img {
      max-height: 100%;
      max-width: 100%;
      width: auto;
      height: auto;
      object-fit: contain;
      display: block;
      border-radius: 10px;
    }

    /* Vertical scrolling Notices box below the image scroll bar */
    @keyframes scrollNoticesVertical {
      0% { transform: translateY(0%); }
      100% { transform: translateY(-50%); }
    }

    .notices-vertical-box {
      max-width: 820px;
      height: 170px;
      margin: 0 auto 64px auto;
      overflow: hidden;
      border-radius: 12px;
      border: 1px solid var(--nav-border);
      background: var(--accent-soft);
      padding: 8px 18px;
      position: relative;
    }

    .notices-empty-box {
      max-width: 820px;
      margin: 0 auto 64px auto;
      border-radius: 12px;
      border: 2px solid var(--subheading-color);
      background-color: #ffffff;
      color: #09223b;
      padding: 18px 22px;
      font-size: 0.98rem;
      line-height: 1.65;
      text-align: center;
    }

    .notices-vertical-track {
      display: flex;
      flex-direction: column;
      animation: scrollNoticesVertical var(--notice-scroll-duration, 14s) linear infinite;
    }

    .notices-vertical-box:hover .notices-vertical-track {
      animation-play-state: paused;
    }

    .notice-scroll-row {
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 10px 12px;
      border-bottom: 1px solid var(--nav-border);
      text-decoration: none;
      color: var(--text-main);
      font-weight: 600;
      font-size: 1rem;
      transition: color 0.2s ease, transform 0.15s ease;
    }

    .notice-scroll-row:hover {
      color: var(--heading-color);
      transform: translateX(3px);
    }

    .notice-pdf-badge {
      margin-left: 10px;
      font-size: 0.78rem;
      font-family: "Cinzel", Georgia, serif;
      color: var(--subheading-color);
    }

    /* Committee members lined up one below the other: image LEFT, details RIGHT */
    .committee-stack {
      max-width: 780px;
      margin: 0 auto 72px auto;
      display: flex;
      flex-direction: column;
      gap: 38px;
    }

    .committee-row {
      display: flex;
      align-items: center;
      justify-content: flex-start;
      gap: 24px;
      padding: 10px 14px;
      text-align: left;
    }

    .committee-frame {
      flex: 0 0 116px;
      width: 116px;
      height: 116px;
      border-radius: 12px;
      overflow: hidden;
      background: var(--accent-soft);
      display: flex;
      align-items: center;
      justify-content: center;
    }

    .committee-frame img {
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }

    .committee-text {
      flex: 1;
      text-align: left;
    }

    .committee-role {
      font-family: "Cinzel", Georgia, serif;
      color: var(--subheading-color);
      font-size: 0.9rem;
      font-weight: 700;
      letter-spacing: 0.05em;
      text-transform: uppercase;
      display: block;
      margin-bottom: 4px;
    }

    .committee-name {
      font-family: "Cormorant Garamond", Georgia, serif;
      color: var(--heading-color);
      font-size: 1.45rem;
      font-weight: 700;
      margin: 0 0 4px 0;
    }

    .item-block {
      max-width: 820px;
      margin: 0 auto 44px auto;
      text-align: center;
    }

    .dl-arrow-link {
      display: inline-block;
      margin-top: 10px;
      padding: 8px 14px;
      border-radius: 8px;
      background: var(--accent-soft);
      color: var(--heading-color);
      text-decoration: none;
      font-weight: 800;
      font-size: 1.05rem;
    }

    /* Magazine first-page thumbnail opening direct PDF in a new tab */
    .magazine-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: 36px;
      margin: 28px auto 72px auto;
    }

    .magazine-open-link {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 12px;
      text-decoration: none;
      color: inherit;
    }

    .magazine-first-page-box {
      width: 100%;
      max-width: 310px;
      height: 390px;
      border-radius: 10px;
      overflow: hidden;
      border: 1px solid var(--nav-border);
      background: var(--accent-soft);
      position: relative;
      display: flex;
      align-items: center;
      justify-content: center;
      transition: transform 0.2s ease, box-shadow 0.2s ease;
    }

    .magazine-open-link:hover .magazine-first-page-box {
      transform: translateY(-4px);
      box-shadow: 0 10px 24px rgba(0, 0, 0, 0.28);
    }

    .magazine-first-page-box canvas {
      width: 100%;
      height: 100%;
      object-fit: contain;
      display: block;
    }

    .magazine-fallback-label {
      font-family: "Cinzel", Georgia, serif;
      font-size: 0.85rem;
      font-weight: 700;
      color: var(--heading-color);
      padding: 16px;
    }

    /* Gallery items: click to expand fullscreen (non-downloadable) */
    .gallery-expand-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 32px;
      margin: 28px auto 72px auto;
    }

    .gallery-expand-btn {
      border: none;
      background: transparent;
      padding: 6px;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      border-radius: 10px;
      transition: transform 0.2s ease;
    }

    .gallery-expand-btn:hover {
      transform: scale(1.03);
    }

    .gallery-expand-thumb {
      width: 100%;
      height: 185px;
      display: flex;
      align-items: center;
      justify-content: center;
      overflow: hidden;
      border-radius: 10px;
      background: var(--accent-soft);
    }

    .gallery-expand-thumb img {
      max-width: 100%;
      max-height: 100%;
      object-fit: contain;
      display: block;
      user-select: none;
      -webkit-user-drag: none;
    }

    /* Fullscreen Lightbox Modal */
    .fullscreen-modal {
      display: none;
      position: fixed;
      inset: 0;
      z-index: 15000;
      background: rgba(0, 0, 0, 0.92);
      align-items: center;
      justify-content: center;
      padding: 24px;
    }

    .fullscreen-modal.open {
      display: flex;
    }

    .fullscreen-modal img {
      max-width: 96vw;
      max-height: 92vh;
      object-fit: contain;
      border-radius: 8px;
      user-select: none;
      -webkit-user-drag: none;
    }

    .close-modal-btn {
      position: fixed;
      top: 18px;
      right: 22px;
      background: rgba(255, 255, 255, 0.16);
      color: #ffffff;
      border: 1px solid rgba(255, 255, 255, 0.35);
      border-radius: 8px;
      padding: 8px 14px;
      font-size: 1.1rem;
      font-weight: 700;
      cursor: pointer;
    }

    /* Deeper darker Contact Us section at bottom of Home page */
    .contact-us-band {
      width: 100%;
      background: var(--contact-bg);
      border-top: 2px solid var(--contact-border);
      padding: 52px 20px 60px 20px;
      margin-top: 84px;
      text-align: center;
    }

    .contact-us-inner {
      max-width: 1040px;
      margin: 0 auto;
    }

    .contact-us-title {
      font-family: "Cinzel", Georgia, serif;
      color: var(--contact-heading);
      font-size: 1.58rem;
      font-weight: 800;
      margin: 0 0 28px 0;
      letter-spacing: 0.04em;
    }

    .contact-columns {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
      gap: 28px;
      text-align: center;
    }

    .contact-col-label {
      font-family: "Cormorant Garamond", Georgia, serif;
      color: var(--contact-heading);
      font-size: 1.2rem;
      font-weight: 700;
      display: block;
      margin-bottom: 6px;
    }

    /* Thin extreme-bottom copyright bar */
    .copyright-bar {
      width: 100%;
      background: var(--bottom-bar-bg);
      color: var(--bottom-bar-text);
      padding: 8px 14px;
      font-size: 0.78rem;
      letter-spacing: 0.03em;
      text-align: center;
    }

    @media (max-width: 650px) {
      .nav-spacer {
        display: none;
      }
      .top-nav-bar {
        justify-content: space-between;
      }
      .committee-row {
        flex-direction: column;
        text-align: center;
      }
      .committee-text {
        text-align: center;
      }
    }
  </style>
</head>
<body class="{{ 'light-theme' if theme == 'Light' else '' }}">
  <!-- Website opening video screen: plays only on first open in the browser session -->
  <div id="openingVideoScreen" class="opening-video-screen hidden" aria-hidden="true">
    <video id="openingVideo" autoplay muted playsinline preload="auto" src="{{ loading_video_url }}"></video>
  </div>

  <script>
    const THEME_STORAGE_KEY = "aaz_wbsu_selected_theme";
    const INTRO_PLAYED_KEY = "aaz_wbsu_intro_played";
    const MOBILE_VIEWPORT_CONTENT = "width=device-width, initial-scale=1.0";
    const DESKTOP_VIDEO_VIEWPORT_CONTENT = "width=1280";

    const VIDEO_URLS = {
      desktop: {
        Dark: "{{ dark_video_url }}",
        Light: "{{ light_video_url }}"
      },
      mobile: {
        Dark: "{{ dark_mobile_video_url }}",
        Light: "{{ light_mobile_video_url }}"
      }
    };

    const SERVER_IS_MOBILE = {{ 'true' if is_mobile_ua else 'false' }};

    function isMobileDevice() {
      const ua = navigator.userAgent || "";
      const uaMobile = /Android|iPhone|iPod|iPad|Windows Phone|Mobile|BlackBerry|Opera Mini/i.test(ua);
      const narrowScreen = window.matchMedia
        ? window.matchMedia("(max-width: 768px)").matches
        : (window.innerWidth || screen.width || 0) <= 768;
      const coarsePointer = window.matchMedia
        ? window.matchMedia("(pointer: coarse)").matches
        : false;
      return Boolean(uaMobile || narrowScreen || (coarsePointer && (window.innerWidth || screen.width || 0) <= 900) || SERVER_IS_MOBILE);
    }

    function selectIntroVideoUrl(themeName) {
      const mode = isMobileDevice() ? "mobile" : "desktop";
      const palette = VIDEO_URLS[mode] || VIDEO_URLS.desktop;
      return palette[themeName] || palette.Dark;
    }

    function setViewportForVideo(isVideoActive) {
      const meta = document.getElementById("viewportMeta") || document.querySelector('meta[name="viewport"]');
      if (meta) {
        meta.setAttribute("content", isVideoActive ? DESKTOP_VIDEO_VIEWPORT_CONTENT : MOBILE_VIEWPORT_CONTENT);
      }
    }

    function hideOpeningScreen() {
      const screen = document.getElementById("openingVideoScreen");
      if (screen) {
        screen.classList.add("hidden");
      }
      setViewportForVideo(false);
    }

    function hasIntroAlreadyPlayedInSession() {
      try {
        return sessionStorage.getItem(INTRO_PLAYED_KEY) === "1";
      } catch (_) {
        return false;
      }
    }

    function markIntroPlayedInSession() {
      try {
        sessionStorage.setItem(INTRO_PLAYED_KEY, "1");
      } catch (_) {}
    }

    function detectBrowserTheme() {
      if (!window.matchMedia) {
        return "Dark";
      }
      const lightQuery = window.matchMedia("(prefers-color-scheme: light)");
      const darkQuery = window.matchMedia("(prefers-color-scheme: dark)");
      if (lightQuery && lightQuery.matches) {
        return "Light";
      }
      if (darkQuery && darkQuery.matches) {
        return "Dark";
      }
      return "Dark";
    }

    function resolveActiveTheme() {
      const params = new URLSearchParams(window.location.search);
      const urlTheme = params.get("theme");
      if (urlTheme === "Light" || urlTheme === "Dark") {
        try {
          sessionStorage.setItem(THEME_STORAGE_KEY, urlTheme);
        } catch (_) {}
        return urlTheme;
      }

      try {
        const storedTheme = sessionStorage.getItem(THEME_STORAGE_KEY);
        if (storedTheme === "Light" || storedTheme === "Dark") {
          return storedTheme;
        }
      } catch (_) {}

      return detectBrowserTheme();
    }

    const ACTIVE_THEME = resolveActiveTheme();
    const IS_LIGHT_THEME = ACTIVE_THEME === "Light";
    document.body.classList.toggle("light-theme", IS_LIGHT_THEME);

    const URL_PARAMS = new URLSearchParams(window.location.search);
    const IS_INTERNAL_NAV = URL_PARAMS.get("nav") === "1";
    const SHOULD_PLAY_FIRST_OPEN_VIDEO = !IS_INTERNAL_NAV && !hasIntroAlreadyPlayedInSession();

    const EARLY_SCREEN = document.getElementById("openingVideoScreen");
    const EARLY_VIDEO = document.getElementById("openingVideo");
    if (EARLY_SCREEN) {
      EARLY_SCREEN.classList.toggle("light-video-screen", IS_LIGHT_THEME);
      EARLY_SCREEN.classList.toggle("dark-video-screen", !IS_LIGHT_THEME);
      if (IS_LIGHT_THEME) {
        EARLY_SCREEN.style.backgroundColor = "#A6D5F6";
        EARLY_SCREEN.style.backgroundImage = "radial-gradient(circle at 50% 45%, #BFE4FB 0%, #A6D5F6 58%, #9BCBF0 100%)";
      } else {
        EARLY_SCREEN.style.backgroundColor = "#0A2D6E";
        EARLY_SCREEN.style.backgroundImage = "radial-gradient(circle at 50% 45%, #0D3682 0%, #0A2D6E 58%, #072357 100%)";
      }
    }
    if (SHOULD_PLAY_FIRST_OPEN_VIDEO && EARLY_SCREEN && EARLY_VIDEO) {
      setViewportForVideo(true);
      markIntroPlayedInSession();
      const targetVideoUrl = selectIntroVideoUrl(ACTIVE_THEME);
      EARLY_VIDEO.muted = true;
      EARLY_VIDEO.defaultMuted = true;
      EARLY_VIDEO.playsInline = true;
      if (EARLY_VIDEO.getAttribute("src") !== targetVideoUrl) {
        EARLY_VIDEO.setAttribute("src", targetVideoUrl);
        EARLY_VIDEO.load();
      }
      EARLY_SCREEN.classList.remove("hidden");
    } else {
      markIntroPlayedInSession();
      hideOpeningScreen();
    }
  </script>

  <nav class="top-nav-bar" aria-label="Primary Navigation">
    <div class="nav-spacer"></div>
    <div class="page-tabs">
      {% for p in pages %}
        <a class="page-tab-link {{ 'active' if p == page else '' }}"
           href="/?page={{ p | urlencode }}&theme={{ theme }}&nav=1">{{ p }}</a>
      {% endfor %}
    </div>
    <div class="extreme-right-theme">
      <button type="button"
              class="theme-opposite-btn"
              onclick="toggleTheme()">Theme</button>
    </div>
  </nav>

  <div class="container">
    <header class="hero-header">
      <div class="logo-fixed-stage">
        <img src="{{ logo_uri }}" alt="AAZ Logo" class="top-logo-img" />
      </div>
      <h1 class="hero-title-line">{{ org_title_line_1 }}</h1>
      <h2 class="hero-title-line">{{ org_title_line_2 }}</h2>
      <p class="hero-reg">{{ org_reg }}</p>
      <p class="hero-loc">{{ org_loc }}</p>
    </header>

    {% if page == "Home" %}
      {% if gallery_items %}
      <div class="auto-scroll-wrapper" aria-label="Auto-scrolling gallery from ZIP archives">
        <div class="auto-scroll-track" style="animation-duration: {{ gallery_duration }}s;">
          {% for uri, _ in gallery_items + gallery_items %}
            <div class="scroll-slide-card">
              <img src="{{ uri }}" alt="Alumni memory" />
            </div>
          {% endfor %}
        </div>
      </div>
      {% endif %}

      <h2 class="section-header" style="margin-top:24px;">Notices</h2>
      {% if notices %}
        <div class="notices-vertical-box" style="--notice-scroll-duration: {{ notice_scroll_duration }}s;">
          <div class="notices-vertical-track">
            {% for notice in notices + notices %}
              <a class="notice-scroll-row"
                 href="{{ notice.open_url }}"
                 target="_blank"
                 rel="noopener noreferrer">
                <span>{{ notice.label }}</span>
                <span class="notice-pdf-badge">[PDF]</span>
              </a>
            {% endfor %}
          </div>
        </div>
      {% else %}
        <div class="notices-empty-box">No published notice PDFs found in <code>Notices/</code> yet.</div>
      {% endif %}

      <h2 class="section-header">Vision of AAZ</h2>
      <p class="body-copy">{{ vision_text }}</p>

      <h2 class="section-header">Mission of AAZ</h2>
      <p class="muted-copy">{{ mission_intro }}</p>
      {% for item in mission_pillars %}
        <h3 class="pillar-heading">{{ loop.index }}. {{ item.title }}</h3>
        <p class="body-copy">{{ item.detail }}</p>
      {% endfor %}

      <h2 class="section-header">Who's Who</h2>
      <div class="committee-stack">
        {% for member in committee %}
          <div class="committee-row">
            <div class="committee-frame">
              <img src="{{ member.photo_uri }}" alt="{{ member.role }}" />
            </div>
            <div class="committee-text">
              <span class="committee-role">{{ member.role }}</span>
              <h3 class="committee-name">{{ member.name }}</h3>
              <p class="muted-copy" style="text-align:inherit; margin:0 0 3px 0;">{{ member.details }}</p>
              <p class="muted-copy" style="text-align:inherit; margin:0;">{{ member.email }}</p>
            </div>
          </div>
        {% endfor %}
      </div>

    {% elif page == "Alumni Corner" %}
      <h2 class="section-header">Notable Alumni</h2>
      {% for alum in notable_alumni %}
        <div class="item-block">
          <h3 class="pillar-heading">{{ alum.name }}</h3>
          <p class="body-copy" style="margin-bottom:4px;">{{ alum.position }}</p>
          <p class="muted-copy">{{ alum.email }}</p>
        </div>
      {% endfor %}

      <h2 class="section-header">Year-by-Year Alumni Directory</h2>
      {% for item in alumni_pdfs %}
        <div class="item-block">
          <h3 class="pillar-heading">{{ item.year }}</h3>
          <p class="muted-copy" style="margin-bottom:4px;">Student Names &amp; Email IDs</p>
          {% if item.exists %}
            <a class="dl-arrow-link" href="/pdf/{{ item.filename | urlencode }}" target="_blank" title="Open PDF">⬇</a>
          {% else %}
            <p class="muted-copy">Add <code>pdfs/{{ item.filename }}</code> to enable download.</p>
          {% endif %}
        </div>
      {% endfor %}

    {% elif page == "Magazines & Gallery" %}
      <h2 class="section-header">Magazines</h2>
      <div class="magazine-grid">
        {% for mag in magazines %}
          <a class="magazine-open-link"
             href="{{ mag.open_url }}"
             target="_blank"
             rel="noopener noreferrer"
             data-pdf-url="{{ mag.open_url }}">
            <div class="magazine-first-page-box">
              <canvas class="pdf-first-page-canvas"></canvas>
              <span class="magazine-fallback-label">{{ mag.label }}</span>
            </div>
            <h3 class="pillar-heading" style="margin:4px 0 0 0;">{{ mag.label }}</h3>
          </a>
        {% endfor %}
      </div>

      <h2 class="section-header">Gallery</h2>
      {% if gallery_items %}
        <div class="gallery-expand-grid">
          {% for uri, _ in gallery_items %}
            <button type="button"
                    class="gallery-expand-btn"
                    onclick="openFullscreenImage(this.dataset.src)"
                    data-src="{{ uri }}"
                    title="Click to expand fullscreen">
              <div class="gallery-expand-thumb">
                <img src="{{ uri }}" alt="Gallery image" oncontextmenu="return false;" />
              </div>
            </button>
          {% endfor %}
        </div>
      {% else %}
        <p class="muted-copy">No images found in ZIP archives yet.</p>
      {% endif %}
    {% endif %}
  </div>

  <!-- Fullscreen Lightbox for Gallery Images -->
  <div id="fullscreenModal" class="fullscreen-modal" onclick="closeFullscreenImage(event)">
    <button type="button" class="close-modal-btn" onclick="hideModal()">✕</button>
    <img id="fullscreenModalImg" src="" alt="Expanded view" oncontextmenu="return false;" />
  </div>

  {% if page == "Home" %}
  <section class="contact-us-band" aria-label="Contact Us">
    <div class="contact-us-inner">
      <h2 class="contact-us-title">Contact Us</h2>
      <div class="contact-columns">
        <div>
          <span class="contact-col-label">{{ org_title_full }}</span>
          <p class="muted-copy">{{ org_reg }}</p>
        </div>
        <div>
          <span class="contact-col-label">Address</span>
          <p class="muted-copy">{{ contact.address }}</p>
        </div>
        <div>
          <span class="contact-col-label">Contact</span>
          <p class="muted-copy">Email: {{ contact.email }}<br/>Phone: {{ contact.phone }}</p>
        </div>
      </div>
    </div>
  </section>
  {% endif %}

  <footer class="copyright-bar">
    &copy; AAZWBSU, Barasat, West Bengal
  </footer>

  <script>
    function syncNavigationThemeLinks(activeTheme) {
      document.querySelectorAll(".page-tab-link[href]").forEach(function (link) {
        try {
          const parsed = new URL(link.href, window.location.origin);
          parsed.searchParams.set("theme", activeTheme);
          parsed.searchParams.set("nav", "1");
          link.setAttribute("href", parsed.pathname + parsed.search);
        } catch (_) {}
      });
    }

    (function finalizeIntroVideoPlayback() {
      syncNavigationThemeLinks(ACTIVE_THEME);

      if (!SHOULD_PLAY_FIRST_OPEN_VIDEO) {
        hideOpeningScreen();
        return;
      }

      const screen = document.getElementById("openingVideoScreen");
      const vid = document.getElementById("openingVideo");
      if (!screen || !vid) {
        setViewportForVideo(false);
        return;
      }

      vid.addEventListener("ended", hideOpeningScreen, { once: true });
      vid.addEventListener("error", hideOpeningScreen, { once: true });

      const p = vid.play();
      if (p !== undefined) {
        p.catch(function () {
          hideOpeningScreen();
        });
      }
    })();

    (function renderMagazineFirstPageThumbnails() {
      if (typeof pdfjsLib === "undefined") {
        return;
      }
      pdfjsLib.GlobalWorkerOptions.workerSrc =
        "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js";

      const links = document.querySelectorAll(".magazine-open-link[data-pdf-url]");
      links.forEach(function (link) {
        const pdfUrl = link.getAttribute("data-pdf-url");
        const canvas = link.querySelector(".pdf-first-page-canvas");
        const fallback = link.querySelector(".magazine-fallback-label");
        if (!pdfUrl || !canvas) {
          return;
        }

        pdfjsLib.getDocument({ url: pdfUrl, disableAutoFetch: true, disableStream: true }).promise
          .then(function (pdfDoc) {
            return pdfDoc.getPage(1);
          })
          .then(function (page) {
            const box = canvas.parentElement;
            const targetWidth = box ? box.clientWidth || 300 : 300;
            const unscaledViewport = page.getViewport({ scale: 1 });
            const scale = targetWidth / unscaledViewport.width;
            const viewport = page.getViewport({ scale: scale });

            canvas.width = viewport.width;
            canvas.height = viewport.height;

            const ctx = canvas.getContext("2d");
            return page.render({ canvasContext: ctx, viewport: viewport }).promise;
          })
          .then(function () {
            if (fallback) {
              fallback.style.display = "none";
            }
          })
          .catch(function () {
            canvas.style.display = "none";
            if (fallback) {
              fallback.style.display = "block";
            }
          });
      });
    })();

    function toggleTheme() {
      const url = new URL(window.location.href);
      const isLightNow = document.body.classList.contains("light-theme");
      const next = isLightNow ? "Dark" : "Light";
      try {
        sessionStorage.setItem(THEME_STORAGE_KEY, next);
      } catch (_) {}
      markIntroPlayedInSession();
      url.searchParams.set("theme", next);
      url.searchParams.set("nav", "1");
      window.location.href = url.toString();
    }

    function openFullscreenImage(src) {
      const modal = document.getElementById("fullscreenModal");
      const img = document.getElementById("fullscreenModalImg");
      img.src = src;
      modal.classList.add("open");
    }

    function hideModal() {
      const modal = document.getElementById("fullscreenModal");
      modal.classList.remove("open");
      document.getElementById("fullscreenModalImg").src = "";
    }

    function closeFullscreenImage(event) {
      if (event.target && event.target.id === "fullscreenModal") {
        hideModal();
      }
    }

    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") {
        hideModal();
      }
    });
  </script>
</body>
</html>
"""


@app.route("/")
@app.route("/api/index")
def home():
    page = request.args.get("page", "Home")
    if page not in PAGES:
        page = "Home"

    theme = request.args.get("theme", "Dark")
    if theme not in ("Light", "Dark"):
        theme = "Dark"

    skip_intro = request.args.get("nav") == "1"
    is_mobile_ua = _is_mobile_user_agent(request.headers.get("User-Agent", ""))

    logo_uri = get_transparent_logo_uri()

    dark_video_url = f"{GITHUB_RAW_BASE}/Videos/Dark_theme.mp4"
    light_video_url = f"{GITHUB_RAW_BASE}/Videos/Light_theme.mp4"
    dark_mobile_video_url = f"{GITHUB_RAW_BASE}/Videos/Dark_theme_mob.mp4"
    light_mobile_video_url = f"{GITHUB_RAW_BASE}/Videos/Light_theme_mob.mp4"

    if is_mobile_ua:
        loading_video_url = light_mobile_video_url if theme == "Light" else dark_mobile_video_url
    else:
        loading_video_url = light_video_url if theme == "Light" else dark_video_url

    gallery_items, gallery_duration = load_zip_gallery_items(seconds_per_image=4.0)

    published_notices = get_published_notices()
    notice_rows = [
        {
            "filename": item["filename"],
            "label": item["label"],
            "open_url": f"/view-notice/{idx}",
        }
        for idx, item in enumerate(published_notices)
    ]
    notice_scroll_duration = max(len(notice_rows) * 3.5, 10.0)

    enriched_committee = []
    for idx, member in enumerate(COMMITTEE_MEMBERS):
        photo_uri = gallery_items[idx % len(gallery_items)][0] if gallery_items else logo_uri
        enriched_committee.append({**member, "photo_uri": photo_uri})

    pdf_rows = [
        {
            "year": item["year"],
            "filename": item["filename"],
            "exists": (PDF_DIR / item["filename"]).exists(),
        }
        for item in ALUMNI_PDFS
    ]

    magazine_rows = [
        {
            "filename": item["filename"],
            "label": item["label"],
            "open_url": f"/view-magazine/{idx}",
        }
        for idx, item in enumerate(MAGAZINE_ITEMS)
    ]

    return render_template_string(
        HTML_TEMPLATE,
        page=page,
        pages=PAGES,
        theme=theme,
        skip_intro=skip_intro,
        is_mobile_ua=is_mobile_ua,
        logo_uri=logo_uri,
        loading_video_url=loading_video_url,
        dark_video_url=dark_video_url,
        light_video_url=light_video_url,
        dark_mobile_video_url=dark_mobile_video_url,
        light_mobile_video_url=light_mobile_video_url,
        org_title_line_1=ORG_TITLE_LINE_1,
        org_title_line_2=ORG_TITLE_LINE_2,
        org_title_full=ORG_TITLE_FULL,
        org_reg=ORG_REG,
        org_loc=ORG_LOC,
        vision_text=VISION_TEXT,
        mission_intro=MISSION_INTRO,
        mission_pillars=MISSION_PILLARS,
        notices=notice_rows,
        notice_scroll_duration=notice_scroll_duration,
        gallery_items=gallery_items,
        gallery_duration=gallery_duration,
        committee=enriched_committee,
        notable_alumni=NOTABLE_ALUMNI,
        alumni_pdfs=pdf_rows,
        magazines=magazine_rows,
        contact=CONTACT_INFO,
    )


@app.route("/view-notice/<int:notice_idx>")
def view_notice_inline(notice_idx: int):
    published_notices = get_published_notices()
    if notice_idx < 0 or notice_idx >= len(published_notices):
        return Response("Notice not found", status=404)

    item = published_notices[notice_idx]
    try:
        local_path = NOTICES_DIR / item["filename"]
        pdf_bytes = _fetch_bytes(local_path, item["raw_url"])
        if not pdf_bytes:
            return redirect(item["raw_url"], code=302)

        return Response(
            pdf_bytes,
            status=200,
            headers={
                "Content-Type": "application/pdf",
                "Content-Disposition": f'inline; filename="{item["ascii_name"]}"',
                "X-Content-Type-Options": "nosniff",
            },
        )
    except Exception:
        return redirect(item["raw_url"], code=302)


@app.route("/view-magazine/<int:mag_idx>")
def view_magazine_inline(mag_idx: int):
    if mag_idx < 0 or mag_idx >= len(MAGAZINE_ITEMS):
        return Response("Magazine not found", status=404)

    item = MAGAZINE_ITEMS[mag_idx]
    try:
        local_path = MAGAZINES_DIR / item["filename"]
        pdf_bytes = _fetch_bytes(local_path, item["raw_url"])
        if not pdf_bytes:
            return redirect(item["raw_url"], code=302)

        return Response(
            pdf_bytes,
            status=200,
            headers={
                "Content-Type": "application/pdf",
                "Content-Disposition": f'inline; filename="{item["ascii_name"]}"',
                "X-Content-Type-Options": "nosniff",
            },
        )
    except Exception:
        return redirect(item["raw_url"], code=302)


@app.route("/magazine/<filename>")
def open_magazine(filename):
    safe_name = Path(filename).name
    target = MAGAZINES_DIR / safe_name
    if not target.exists():
        return Response("Magazine not found", status=404)
    return send_file(target, mimetype="application/pdf", as_attachment=False)


@app.route("/video/<filename>")
def serve_video(filename):
    safe_name = Path(filename).name
    target = VIDEOS_DIR / safe_name
    if target.exists():
        return send_file(target, mimetype="video/mp4", as_attachment=False)
    raw_url = f"{GITHUB_RAW_BASE}/Videos/{urllib.parse.quote(safe_name)}"
    return redirect(raw_url, code=302)


@app.route("/pdf/<filename>")
def download_pdf(filename):
    safe_name = Path(filename).name
    target = PDF_DIR / safe_name
    if not target.exists():
        return Response("PDF not found", status=404)
    return send_file(target, mimetype="application/pdf", as_attachment=True, download_name=safe_name)


if __name__ == "__main__":
    app.run(debug=True)
