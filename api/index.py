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
  <link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700;800&family=Cormorant+Garamond:ital,wght@0,600;0,700;1,600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet" />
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
      /* Opposite of current Dark theme -> Light-toned Theme button */
      --theme-btn-bg: #dff0ff;
      --theme-btn-text: #071e38;
      --theme-btn-border: #9bcaf7;
      /* Deeper darker Contact Us section distinct from previous dark navy */
      --contact-bg: linear-gradient(180deg, #020812 0%, #01050c 100%);
      --contact-border: #1e3a5f;
      --contact-heading: #9ad2ff;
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
      /* Opposite of current Light theme -> Dark-toned Theme button */
      --theme-btn-bg: #081c36;
      --theme-btn-text: #eef6ff;
      --theme-btn-border: #193f6e;
      /* Deeper shade Contact Us section distinct from light sky-blue */
      --contact-bg: linear-gradient(180deg, #8ab7e6 0%, #6d9fd6 100%);
      --contact-border: #4879b0;
      --contact-heading: #062547;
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
      padding: 36px 22px 54px 22px;
      text-align: center;
    }

    @keyframes floatSpecimen {
      0%, 100% { transform: translateY(0px) rotate(0deg); }
      50% { transform: translateY(-7px) rotate(2.5deg); }
    }

    @keyframes scrollAcrossScreen {
      0% { transform: translateX(0%); }
      100% { transform: translateX(-50%); }
    }

    .zoo-float {
      animation: floatSpecimen 5.5s ease-in-out infinite;
      display: inline-block;
    }

    .hero-header {
      margin: 0 auto 44px auto;
      max-width: 980px;
      text-align: center;
    }

    .hero-title-main {
      font-family: "Cinzel", Georgia, serif;
      color: var(--heading-color);
      font-size: 1.95rem;
      font-weight: 800;
      margin: 10px 0 4px 0;
      line-height: 1.25;
      letter-spacing: 0.04em;
    }

    .hero-title-sub {
      font-family: "Cinzel", Georgia, serif;
      color: var(--heading-color);
      font-size: 1.45rem;
      font-weight: 700;
      margin: 0 0 10px 0;
      line-height: 1.3;
      letter-spacing: 0.05em;
    }

    .hero-reg {
      font-family: "Cormorant Garamond", Georgia, serif;
      color: var(--subheading-color);
      font-size: 1.2rem;
      font-weight: 700;
      font-style: italic;
      margin: 0 0 4px 0;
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
      margin: 56px 0 20px 0;
      letter-spacing: 0.04em;
      text-align: center;
    }

    .pillar-heading {
      font-family: "Cormorant Garamond", Georgia, serif;
      color: var(--subheading-color);
      font-size: 1.34rem;
      font-weight: 700;
      margin: 26px 0 8px 0;
      text-align: center;
    }

    .body-copy {
      max-width: 900px;
      margin: 0 auto 18px auto;
      color: var(--text-main);
      font-size: 1rem;
      line-height: 1.78;
      text-align: center;
    }

    .muted-copy {
      max-width: 900px;
      margin: 0 auto 16px auto;
      color: var(--text-muted);
      font-size: 0.96rem;
      line-height: 1.68;
      text-align: center;
    }

    /* Uncropped auto-scrolling strip */
    .auto-scroll-wrapper {
      width: 100%;
      overflow: hidden;
      padding: 12px 0;
      margin: 0 auto 44px auto;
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

    /* Committee members lined up one below the other: image LEFT, details RIGHT */
    .committee-stack {
      max-width: 780px;
      margin: 0 auto 44px auto;
      display: flex;
      flex-direction: column;
      gap: 28px;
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

    /* Independent list items (Alumni Corner & Magazines) */
    .item-block {
      max-width: 820px;
      margin: 0 auto 28px auto;
      text-align: center;
    }

    .dl-arrow-link {
      display: inline-block;
      margin-top: 8px;
      padding: 8px 14px;
      border-radius: 8px;
      background: var(--accent-soft);
      color: var(--heading-color);
      text-decoration: none;
      font-weight: 800;
      font-size: 1.05rem;
      transition: transform 0.15s ease;
    }

    .dl-arrow-link:hover {
      transform: translateY(-2px);
    }

    /* Gallery items with download arrow only (no image filenames) */
    .gallery-arrow-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 24px;
      margin: 20px auto 44px auto;
    }

    .gallery-arrow-item {
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 10px;
      padding: 10px;
    }

    .gallery-arrow-thumb {
      width: 100%;
      height: 175px;
      display: flex;
      align-items: center;
      justify-content: center;
      overflow: hidden;
      border-radius: 10px;
      background: var(--accent-soft);
    }

    .gallery-arrow-thumb img {
      max-width: 100%;
      max-height: 100%;
      object-fit: contain;
      display: block;
    }

    .arrow-dl-btn {
      text-decoration: none;
      color: var(--heading-color);
      background: var(--accent-soft);
      padding: 6px 14px;
      border-radius: 999px;
      font-size: 1.05rem;
      font-weight: 800;
      line-height: 1;
      transition: transform 0.15s ease;
    }

    .arrow-dl-btn:hover {
      transform: scale(1.08);
    }

    /* Deeper darker Contact Us section at bottom of Home page */
    .contact-us-band {
      width: 100%;
      background: var(--contact-bg);
      border-top: 2px solid var(--contact-border);
      padding: 44px 20px 52px 20px;
      margin-top: 56px;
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
      margin: 0 0 24px 0;
      letter-spacing: 0.04em;
    }

    .contact-columns {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
      gap: 24px;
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
  <nav class="top-nav-bar" aria-label="Primary Navigation">
    <div class="nav-spacer"></div>
    <div class="page-tabs">
      {% for p in pages %}
        <a class="page-tab-link {{ 'active' if p == page else '' }}"
           href="/?page={{ p | urlencode }}&theme={{ theme }}">{{ p }}</a>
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
      <div>
        <svg width="80" height="54" viewBox="0 0 92 64" fill="none" xmlns="http://www.w3.org/2000/svg" class="zoo-float" aria-label="Zoology emblem">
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
      <h1 class="hero-title-main">{{ org_title_line_1 }}</h1>
      <p class="hero-title-sub">{{ org_title_line_2 }}</p>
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
            <a class="dl-arrow-link" href="/pdf/{{ item.filename }}" title="Download PDF">⬇</a>
          {% else %}
            <p class="muted-copy">Add <code>pdfs/{{ item.filename }}</code> to enable download.</p>
          {% endif %}
        </div>
      {% endfor %}

    {% elif page == "Magazines & Gallery" %}
      <h2 class="section-header">Magazines</h2>
      {% for mag in magazines %}
        <div class="item-block">
          <h3 class="pillar-heading">{{ mag.title }}</h3>
          <p class="body-copy" style="margin-bottom:4px;">{{ mag.subtitle }}</p>
          {% if mag.exists %}
            <a class="dl-arrow-link" href="/pdf/{{ mag.filename }}" title="Download Magazine">⬇</a>
          {% else %}
            <p class="muted-copy">Add <code>pdfs/{{ mag.filename }}</code> to enable download.</p>
          {% endif %}
        </div>
      {% endfor %}

      <h2 class="section-header">Gallery</h2>
      {% if gallery_items %}
        <div class="gallery-arrow-grid">
          {% for uri, name in gallery_items %}
            <div class="gallery-arrow-item">
              <div class="gallery-arrow-thumb">
                <img src="{{ uri }}" alt="Gallery image" />
              </div>
              <a class="arrow-dl-btn" href="{{ uri }}" download="{{ name }}" title="Download image">⬇</a>
            </div>
          {% endfor %}
        </div>
      {% else %}
        <p class="muted-copy">No images found in ZIP archives yet.</p>
      {% endif %}
    {% endif %}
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

  <script>
    function toggleTheme() {
      const url = new URL(window.location.href);
      const current = url.searchParams.get("theme") || "Dark";
      const next = current === "Light" ? "Dark" : "Light";
      url.searchParams.set("theme", next);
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
        org_title_line_1=ORG_TITLE_LINE_1,
        org_title_line_2=ORG_TITLE_LINE_2,
        org_title_full=ORG_TITLE_FULL,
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
