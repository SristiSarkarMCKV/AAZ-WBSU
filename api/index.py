import base64
import io
import mimetypes
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from flask import Flask, Response, render_template_string, request, send_file

app = Flask(__name__)

# --- 1. REPO & FILE PATHS ---
BASE_DIR = Path(__file__).resolve().parent.parent
IMAGES_ZIP_DIR = BASE_DIR / "Images"
PDF_DIR = BASE_DIR / "pdfs"

ZIP_FILENAMES = [
    "WhatsApp Unknown 2026-11-18 at 13.03.39.zip",
    "WhatsApp Unknown 2026-11-18 at 13.03.45.zip",
    "WhatsApp Unknown 2026-11-18 at 13.03.49.zip",
]

GITHUB_RAW_ZIP_BASE = "https://raw.githubusercontent.com/SristiSarkarMCKV/AAZ-WBSU/main/Images"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}

# --- 2. WEBSITE DATA ---
PAGES = ["Home", "Alumni Corner", "Magazines & Gallery"]

ORG_TITLE = "ALUMNI ASSOCIATION OF ZOOLOGY WEST BENGAL STATE UNIVERSITY"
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

MAGAZINE_PDFS = [
    {
        "title": "AAZ Annual Zoology Magazine — Issue I",
        "subtitle": "Essays, Field Notes, Biodiversity & Alumni Voices",
        "filename": "aaz_magazine_issue_1.pdf",
    },
    {
        "title": "AAZ Annual Zoology Magazine — Issue II",
        "subtitle": "Research Highlights, Campus Memories & Departmental Chronicles",
        "filename": "aaz_magazine_issue_2.pdf",
    },
]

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


def load_zip_gallery_items(seconds_per_image: float = 4.0) -> tuple[list[tuple[str, str]], float]:
    global _GALLERY_CACHE
    if _GALLERY_CACHE is None:
        items: list[tuple[str, str]] = []
        for zname in ZIP_FILENAMES:
            zip_bytes: bytes | None = None
            local_candidate = IMAGES_ZIP_DIR / zname
            if local_candidate.exists():
                zip_bytes = local_candidate.read_bytes()
            else:
                encoded_name = urllib.parse.quote(zname)
                url = f"{GITHUB_RAW_ZIP_BASE}/{encoded_name}"
                try:
                    with urllib.request.urlopen(url, timeout=12) as resp:
                        zip_bytes = resp.read()
                except Exception:
                    zip_bytes = None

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
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Alumni Association of Zoology — WBSU</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700;800&family=Playfair+Display:ital,wght@0,600;0,700;1,600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <style>
    :root {
      --bg-gradient: linear-gradient(160deg, #051121 0%, #091b33 52%, #061426 100%);
      --card-bg: #0f2947;
      --card-border: #2b5d94;
      --contact-bg: #261b4d;
      --contact-border: #8a6df0;
      --contact-accent: #c7b5ff;
      --text-main: #eaf4ff;
      --text-muted: #a9cbed;
      --accent: #66b5ff;
      --accent-soft: #16375c;
      --tab-bg: #0d2440;
      --tab-hover: #173a63;
      --shadow-soft: 0 10px 26px rgba(0, 0, 0, 0.45);
    }

    body.light-theme {
      --bg-gradient: linear-gradient(160deg, #cce6ff 0%, #e5f2ff 52%, #d2e9ff 100%);
      --card-bg: #f5faff;
      --card-border: #82bff5;
      --contact-bg: #e7ddff;
      --contact-border: #7c5dfa;
      --contact-accent: #4424a8;
      --text-main: #09223b;
      --text-muted: #285078;
      --accent: #1261b5;
      --accent-soft: #cbe4ff;
      --tab-bg: #dceeff;
      --tab-hover: #c5e2ff;
      --shadow-soft: 0 8px 22px rgba(9, 34, 59, 0.10);
    }

    * {
      box-sizing: border-box;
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

    h1, h2, h3, h4, .display-font {
      font-family: "Cinzel", "Playfair Display", Georgia, serif;
      letter-spacing: 0.03em;
    }

    .top-nav-bar {
      position: sticky;
      top: 0;
      z-index: 9999;
      background: var(--card-bg);
      border-bottom: 1px solid var(--card-border);
      padding: 10px 18px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: center;
      gap: 12px;
      box-shadow: var(--shadow-soft);
    }

    .page-tabs {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: center;
      gap: 10px;
    }

    .page-tab-link {
      text-decoration: none;
      color: var(--text-main);
      background: var(--tab-bg);
      border: 1px solid var(--card-border);
      border-radius: 8px;
      padding: 10px 14px;
      font-weight: 700;
      font-size: 0.92rem;
      line-height: 1.2;
      transition: background-color 0.2s ease, color 0.2s ease;
    }

    .page-tab-link:hover {
      background: var(--tab-hover);
    }

    .page-tab-link.active {
      color: var(--accent);
      background: var(--accent-soft);
      border-bottom: 3px solid var(--accent);
      text-decoration: underline;
      text-underline-offset: 5px;
      text-decoration-thickness: 2.5px;
    }

    .theme-switch-group {
      display: flex;
      align-items: center;
      gap: 6px;
    }

    .theme-btn {
      padding: 10px;
      border-radius: 8px;
      border: 1px solid var(--card-border);
      background: var(--tab-bg);
      color: var(--text-main);
      font-weight: 700;
      font-size: 0.82rem;
      line-height: 1;
      cursor: pointer;
    }

    .theme-btn.active {
      background: var(--accent);
      color: #ffffff;
      border-color: var(--accent);
    }

    .container {
      max-width: 1160px;
      margin: 0 auto;
      padding: 24px 20px 48px 20px;
      text-align: center;
    }

    @keyframes floatSpecimen {
      0%, 100% { transform: translateY(0px) rotate(0deg); }
      50% { transform: translateY(-7px) rotate(2.5deg); }
    }

    @keyframes pulseRipple {
      0%, 100% { transform: scale(1); opacity: 0.75; }
      50% { transform: scale(1.06); opacity: 1; }
    }

    @keyframes fadeSlideUp {
      from { opacity: 0; transform: translateY(10px); }
      to { opacity: 1; transform: translateY(0); }
    }

    @keyframes scrollAcrossScreen {
      0% { transform: translateX(0%); }
      100% { transform: translateX(-50%); }
    }

    .zoo-float {
      animation: floatSpecimen 5.5s ease-in-out infinite;
      display: inline-block;
    }

    .zoo-pulse {
      animation: pulseRipple 3.8s ease-in-out infinite;
    }

    .hero-title-wrap {
      padding: 12px 16px 16px 16px;
      margin: 0 auto 14px auto;
      max-width: 1020px;
      animation: fadeSlideUp 0.55s ease-out both;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      text-align: center;
      gap: 10px;
    }

    .hero-title-wrap h1 {
      color: var(--text-main);
      font-size: 1.85rem;
      font-weight: 800;
      margin: 0 0 6px 0;
      line-height: 1.25;
    }

    .hero-reg {
      color: var(--accent);
      font-family: "Playfair Display", Georgia, serif;
      font-size: 1.04rem;
      font-weight: 700;
      margin: 0 0 4px 0;
    }

    .hero-loc {
      color: var(--text-muted);
      font-size: 0.98rem;
      font-weight: 500;
      margin: 0;
    }

    /* Uncropped auto-scrolling gallery */
    .auto-scroll-wrapper {
      width: 100%;
      overflow: hidden;
      border-radius: 16px;
      border: 1px solid var(--card-border);
      background-color: var(--card-bg);
      box-shadow: var(--shadow-soft);
      padding: 16px 0;
      margin: 0 auto 18px auto;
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
      min-width: 160px;
      max-width: 420px;
      padding: 8px;
      border-radius: 12px;
      border: 1px solid var(--card-border);
      background: var(--accent-soft);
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
      border-radius: 8px;
    }

    .zoo-divider {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 12px;
      margin: 24px auto 14px auto;
      max-width: 960px;
    }

    .zoo-divider::before,
    .zoo-divider::after {
      content: "";
      flex: 1;
      height: 1px;
      background: linear-gradient(90deg, transparent, var(--card-border), transparent);
    }

    .role-badge {
      display: inline-block;
      background-color: var(--accent-soft);
      color: var(--accent);
      font-weight: 700;
      font-size: 0.8rem;
      letter-spacing: 0.04em;
      padding: 5px 12px;
      border-radius: 999px;
      margin-bottom: 8px;
      border: 1px solid var(--card-border);
    }

    .grid-2 {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
      gap: 16px;
      margin-bottom: 16px;
    }

    .grid-3 {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: 16px;
      margin-bottom: 16px;
    }

    .blue-card {
      background-color: var(--card-bg);
      border: 1px solid var(--card-border);
      border-top: 4px solid var(--accent);
      border-radius: 14px;
      padding: 18px 20px;
      color: var(--text-main);
      text-align: center;
      box-shadow: var(--shadow-soft);
      transition: transform 0.25s ease, border-color 0.25s ease;
    }

    .blue-card:hover {
      transform: translateY(-3px);
      border-color: var(--accent);
    }

    .blue-card h3 {
      margin: 0 0 8px 0;
      color: var(--text-main);
    }

    .blue-card p {
      margin: 0;
      color: var(--text-main);
      line-height: 1.65;
    }

    .mission-card {
      background-color: var(--card-bg);
      border: 1px solid var(--card-border);
      border-top: 4px solid var(--accent);
      border-radius: 14px;
      padding: 18px 20px;
      color: var(--text-main);
      text-align: center;
      box-shadow: var(--shadow-soft);
      transition: transform 0.25s ease, border-color 0.25s ease;
    }

    .mission-card:hover {
      transform: translateY(-3px);
      border-color: var(--accent);
    }

    .mission-card h4 {
      margin: 0 0 8px 0;
      color: var(--accent);
      font-size: 1.02rem;
    }

    .mission-card p {
      margin: 0;
      color: var(--text-main);
      line-height: 1.6;
      font-size: 0.95rem;
    }

    /* Post holders lined up one below the other */
    .committee-stack {
      max-width: 820px;
      margin: 0 auto 18px auto;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }

    .committee-row-card {
      background-color: var(--card-bg);
      border: 1px solid var(--card-border);
      border-left: 5px solid var(--accent);
      border-radius: 14px;
      padding: 16px 20px;
      box-shadow: var(--shadow-soft);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 18px;
      text-align: left;
    }

    .committee-info {
      flex: 1;
    }

    .committee-info h3 {
      margin: 4px 0 6px 0;
      font-size: 1.18rem;
      text-align: left;
    }

    .committee-frame {
      flex: 0 0 120px;
      width: 120px;
      height: 120px;
      border-radius: 12px;
      border: 2px solid var(--card-border);
      background: var(--accent-soft);
      overflow: hidden;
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

    /* Clickable downloadable gallery grid */
    .download-gallery-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 16px;
      margin-bottom: 24px;
    }

    .gallery-dl-card {
      display: block;
      text-decoration: none;
      background-color: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 14px;
      padding: 12px;
      box-shadow: var(--shadow-soft);
      transition: transform 0.2s ease, border-color 0.2s ease;
    }

    .gallery-dl-card:hover {
      transform: translateY(-4px);
      border-color: var(--accent);
    }

    .gallery-dl-thumb {
      width: 100%;
      height: 175px;
      border-radius: 10px;
      background: var(--accent-soft);
      display: flex;
      align-items: center;
      justify-content: center;
      overflow: hidden;
      margin-bottom: 10px;
    }

    .gallery-dl-thumb img {
      max-width: 100%;
      max-height: 100%;
      object-fit: contain;
      display: block;
    }

    .gallery-dl-caption {
      font-size: 0.85rem;
      font-weight: 700;
      color: var(--accent);
      word-break: break-word;
    }

    /* Distinct colour for Contact Us section on Home page */
    .contact-card {
      background-color: var(--contact-bg);
      border: 1.5px solid var(--contact-border);
      border-top: 5px solid var(--contact-accent);
      border-radius: 14px;
      padding: 18px 20px;
      color: var(--text-main);
      text-align: center;
      box-shadow: var(--shadow-soft);
    }

    .contact-title {
      color: var(--contact-accent);
      font-weight: 800;
      font-size: 1.04rem;
      display: block;
      margin-bottom: 6px;
    }

    .muted-text {
      color: var(--text-muted);
      font-size: 0.92rem;
      display: block;
    }

    .dl-btn {
      display: inline-block;
      margin-top: 10px;
      padding: 8px 14px;
      border-radius: 8px;
      background: var(--accent);
      color: #ffffff;
      text-decoration: none;
      font-weight: 700;
      font-size: 0.88rem;
    }

    @media (max-width: 600px) {
      .committee-row-card {
        flex-direction: column-reverse;
        text-align: center;
      }
      .committee-info h3 {
        text-align: center;
      }
    }
  </style>
</head>
<body class="{{ 'light-theme' if theme == 'Light' else '' }}">
  <nav class="top-nav-bar" aria-label="Primary Navigation">
    <div class="page-tabs">
      {% for p in pages %}
        <a class="page-tab-link {{ 'active' if p == page else '' }}"
           href="/?page={{ p | urlencode }}&theme={{ theme }}">{{ p }}</a>
      {% endfor %}
    </div>
    <div class="theme-switch-group">
      <button type="button"
              class="theme-btn {{ 'active' if theme == 'Dark' else '' }}"
              onclick="setTheme('Dark')">Dark</button>
      <button type="button"
              class="theme-btn {{ 'active' if theme == 'Light' else '' }}"
              onclick="setTheme('Light')">Light</button>
    </div>
  </nav>

  <div class="container">
    <div class="hero-title-wrap">
      <div>
        <svg width="82" height="56" viewBox="0 0 92 64" fill="none" xmlns="http://www.w3.org/2000/svg" class="zoo-float" aria-label="Zoology emblem">
          <path d="M46 32C36 16 14 10 10 24C7 34 22 40 46 32Z" fill="currentColor" fill-opacity="0.18" stroke="currentColor" stroke-width="2"/>
          <path d="M46 32C56 16 78 10 82 24C85 34 70 40 46 32Z" fill="currentColor" fill-opacity="0.18" stroke="currentColor" stroke-width="2"/>
          <path d="M46 32C34 34 20 44 26 53C31 60 42 48 46 32Z" fill="currentColor" fill-opacity="0.24" stroke="currentColor" stroke-width="2"/>
          <path d="M46 32C58 34 72 44 66 53C61 60 50 48 46 32Z" fill="currentColor" fill-opacity="0.24" stroke="currentColor" stroke-width="2"/>
          <line x1="46" y1="15" x2="46" y2="52" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/>
          <path d="M46 16C42 10 37 8 34 9" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>
          <path d="M46 16C50 10 55 8 58 9" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>
          <circle cx="24" cy="25" r="3.5" fill="currentColor" fill-opacity="0.75"/>
          <circle cx="68" cy="25" r="3.5" fill="currentColor" fill-opacity="0.75"/>
        </svg>
      </div>
      <div>
        <h1>{{ org_title }}</h1>
        <p class="hero-reg">{{ org_reg }}</p>
        <p class="hero-loc">{{ org_loc }}</p>
      </div>
    </div>

    {% if page == "Home" %}
      {% if gallery_items %}
      <div class="auto-scroll-wrapper" aria-label="Auto-scrolling gallery from ZIP archives">
        <div class="auto-scroll-track" style="animation-duration: {{ gallery_duration }}s;">
          {% for uri, name in gallery_items + gallery_items %}
            <div class="scroll-slide-card">
              <img src="{{ uri }}" alt="{{ name }}" title="{{ name }}" />
            </div>
          {% endfor %}
        </div>
      </div>
      {% endif %}

      <div class="zoo-divider"><span class="role-badge" style="margin:0;">🔬 Vision of AAZ</span></div>
      <div class="blue-card" style="max-width: 960px; margin: 0 auto 18px auto;">
        <h3>Vision of AAZ</h3>
        <p>{{ vision_text }}</p>
      </div>

      <div class="zoo-divider"><span class="role-badge" style="margin:0;">🔬 Mission of AAZ</span></div>
      <div class="blue-card" style="max-width: 960px; margin: 0 auto 16px auto;">
        <h3>Mission of AAZ</h3>
        <p>{{ mission_intro }}</p>
      </div>

      <div class="grid-3">
        {% for item in mission_pillars %}
          <div class="mission-card">
            <h4>{{ item.title }}</h4>
            <p>{{ item.detail }}</p>
          </div>
        {% endfor %}
      </div>

      <div class="zoo-divider"><span class="role-badge" style="margin:0;">🔬 Who's Who</span></div>
      <div class="committee-stack">
        {% for member in committee %}
          <div class="committee-row-card">
            <div class="committee-info">
              <span class="role-badge">{{ member.role }}</span>
              <h3>{{ member.name }}</h3>
              <span class="muted-text" style="text-align:inherit; margin-bottom:4px;">{{ member.details }}</span>
              <span class="muted-text" style="text-align:inherit;">{{ member.email }}</span>
            </div>
            <div class="committee-frame">
              <img src="{{ member.photo_uri }}" alt="{{ member.role }} — {{ member.name }}" />
            </div>
          </div>
        {% endfor %}
      </div>

      <div class="zoo-divider"><span class="role-badge" style="margin:0;">🔬 Contact Us</span></div>
      <div class="grid-3">
        <div class="contact-card">
          <span class="contact-title">{{ org_title }}</span>
          <span class="muted-text">{{ org_reg }}</span>
        </div>
        <div class="contact-card">
          <span class="contact-title">Address</span>
          <span class="muted-text">{{ contact.address }}</span>
        </div>
        <div class="contact-card">
          <span class="contact-title">Contact</span>
          <span class="muted-text">Email: {{ contact.email }}<br/>Phone: {{ contact.phone }}</span>
        </div>
      </div>

    {% elif page == "Alumni Corner" %}
      <h2>Alumni Corner</h2>
      <div class="zoo-divider"><span class="role-badge" style="margin:0;">🔬 Notable Alumni</span></div>
      <div class="grid-3">
        {% for alum in notable_alumni %}
          <div class="blue-card">
            <span class="role-badge">Distinguished Alumnus/Alumna</span><br/>
            <strong>{{ alum.name }}</strong><br/>
            <span>{{ alum.position }}</span><br/>
            <span class="muted-text">{{ alum.email }}</span>
          </div>
        {% endfor %}
      </div>

      <div class="zoo-divider"><span class="role-badge" style="margin:0;">🔬 Year-by-Year Alumni Directory (PDF)</span></div>
      <div class="grid-2">
        {% for item in alumni_pdfs %}
          <div class="blue-card">
            <strong>{{ item.year }}</strong><br/>
            <span class="muted-text">Student Names &amp; Email IDs</span>
            {% if item.exists %}
              <a class="dl-btn" href="/pdf/{{ item.filename }}">Download {{ item.year }} PDF</a>
            {% else %}
              <span class="muted-text" style="margin-top:8px;">Add <code>pdfs/{{ item.filename }}</code> to enable download.</span>
            {% endif %}
          </div>
        {% endfor %}
      </div>

    {% elif page == "Magazines & Gallery" %}
      <h2>Magazines &amp; Gallery</h2>

      <div class="zoo-divider"><span class="role-badge" style="margin:0;">🔬 Magazines</span></div>
      <div class="grid-2">
        {% for mag in magazines %}
          <div class="blue-card">
            <h3>{{ mag.title }}</h3>
            <p style="margin-bottom:8px;">{{ mag.subtitle }}</p>
            {% if mag.exists %}
              <a class="dl-btn" href="/pdf/{{ mag.filename }}">Download Magazine PDF</a>
            {% else %}
              <span class="muted-text" style="margin-top:8px;">Add <code>pdfs/{{ mag.filename }}</code> to enable download.</span>
            {% endif %}
          </div>
        {% endfor %}
      </div>

      <div class="zoo-divider"><span class="role-badge" style="margin:0;">🔬 Gallery (Click Any Image to Download)</span></div>
      {% if gallery_items %}
        <div class="download-gallery-grid">
          {% for uri, name in gallery_items %}
            <a class="gallery-dl-card" href="{{ uri }}" download="{{ name }}" title="Click to download {{ name }}">
              <div class="gallery-dl-thumb">
                <img src="{{ uri }}" alt="{{ name }}" />
              </div>
              <div class="gallery-dl-caption">⬇ Download {{ name }}</div>
            </a>
          {% endfor %}
        </div>
      {% else %}
        <div class="blue-card">
          <p>No images found in ZIP archives yet.</p>
        </div>
      {% endif %}
    {% endif %}

    <div style="display:flex; justify-content:center; align-items:center; gap:18px; padding:10px 0;">
      <svg width="28" height="28" viewBox="0 0 28 28" fill="none" xmlns="http://www.w3.org/2000/svg" class="zoo-pulse">
        <circle cx="14" cy="14" r="10" stroke="currentColor" stroke-width="1.6" stroke-dasharray="3 3"/>
        <circle cx="14" cy="14" r="4" fill="currentColor"/>
      </svg>
      <svg width="160" height="26" viewBox="0 0 160 26" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M4 13C24 2 44 24 64 13C84 2 104 24 124 13C136 6 146 10 156 13" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" opacity="0.75"/>
        <path d="M4 13C24 24 44 2 64 13C84 24 104 2 124 13C136 20 146 16 156 13" stroke="currentColor" stroke-width="1.6" stroke-dasharray="4 3" stroke-linecap="round" opacity="0.55"/>
      </svg>
      <svg width="28" height="28" viewBox="0 0 28 28" fill="none" xmlns="http://www.w3.org/2000/svg" class="zoo-float">
        <path d="M6 16C10 9 18 9 22 16C18 21 10 21 6 16Z" stroke="currentColor" stroke-width="1.6"/>
        <circle cx="14" cy="15" r="2.5" fill="currentColor"/>
      </svg>
    </div>
  </div>

  <script>
    function setTheme(mode) {
      const url = new URL(window.location.href);
      url.searchParams.set("theme", mode);
      window.location.href = url.toString();
    }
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

    gallery_items, gallery_duration = load_zip_gallery_items(seconds_per_image=4.0)

    enriched_committee = []
    for idx, member in enumerate(COMMITTEE_MEMBERS):
        photo_uri = gallery_items[idx % len(gallery_items)][0] if gallery_items else ""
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
            "title": item["title"],
            "subtitle": item["subtitle"],
            "filename": item["filename"],
            "exists": (PDF_DIR / item["filename"]).exists(),
        }
        for item in MAGAZINE_PDFS
    ]

    return render_template_string(
        HTML_TEMPLATE,
        page=page,
        pages=PAGES,
        theme=theme,
        org_title=ORG_TITLE,
        org_reg=ORG_REG,
        org_loc=ORG_LOC,
        vision_text=VISION_TEXT,
        mission_intro=MISSION_INTRO,
        mission_pillars=MISSION_PILLARS,
        gallery_items=gallery_items,
        gallery_duration=gallery_duration,
        committee=enriched_committee,
        notable_alumni=NOTABLE_ALUMNI,
        alumni_pdfs=pdf_rows,
        magazines=magazine_rows,
        contact=CONTACT_INFO,
    )


@app.route("/pdf/<filename>")
def download_pdf(filename):
    safe_name = Path(filename).name
    target = PDF_DIR / safe_name
    if not target.exists():
        return Response("PDF not found", status=404)
    return send_file(target, mimetype="application/pdf", as_attachment=True, download_name=safe_name)


if __name__ == "__main__":
    app.run(debug=True)
