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

GITHUB_RAW_ZIP_BASE = "https://raw.githubusercontent.com/SristiSarkarMCKV/WBSU-website/main/Images"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}

# --- 2. WEBSITE DATA ---
PAGES = ["Cover Page", "Alumni Corner", "Events", "Support Us"]

COMMITTEE_MEMBERS = [
    {"role": "President", "name": "Dr. Anirban Sen", "email": "president@alumniassoc.org"},
    {"role": "Vice President", "name": "Smt. Gargi Mukherjee", "email": "vp@alumniassoc.org"},
    {"role": "General Secretary", "name": "Sri Sourav Chatterjee", "email": "gs@alumniassoc.org"},
    {"role": "Treasurer", "name": "Sri Debashis Roy", "email": "treasurer@alumniassoc.org"},
]

ALUMNI_PDFS = [
    {"year": "Batch of 2020", "filename": "alumni_2020.pdf"},
    {"year": "Batch of 2021", "filename": "alumni_2021.pdf"},
    {"year": "Batch of 2022", "filename": "alumni_2022.pdf"},
    {"year": "Batch of 2023", "filename": "alumni_2023.pdf"},
]

NOTABLE_ALUMNI = [
    {"name": "Subhojit Das", "position": "Senior Scientist, ISRO", "email": "subhojit.das@example.com"},
    {"name": "Riya Chakraborty", "position": "IAS Officer, Govt. of West Bengal", "email": "riya.ias@example.com"},
    {"name": "Kaushik Bose", "position": "VP of Engineering, Google", "email": "kaushik.b@example.com"},
]

EVENTS_DATA = [
    {
        "title": "Annual Alumni Seminar & Guest Lectures",
        "description": (
            "Our annual seminar bridges the gap between current students and industry veterans. "
            "Through interactive sessions, former students share insights on emerging technologies, "
            "career pathways, and research opportunities. These lectures inspire young minds to aim higher "
            "and prepare for real-world challenges. It fosters a culture of continuous learning and mentorship "
            "within our academic community, helping students build strong professional networks early on."
        ),
    },
    {
        "title": "Grand Alumni Reunion",
        "description": (
            "The Grand Reunion is a celebration of lifelong friendships, shared memories, and institutional pride. "
            "Graduates from different decades return to campus to reconnect with old batchmates and beloved faculty members. "
            "Beyond nostalgia, this gathering strengthens our alumni network and creates opportunities for collaborative "
            "initiatives. It reminds every member that no matter where life takes them, their alma mater remains "
            "a permanent home and a pillar of support."
        ),
    },
    {
        "title": "Green Campus Plantation Drive",
        "description": (
            "Committed to environmental sustainability, our alumni regularly organize tree plantation drives across "
            "the campus and surrounding locality. Climate change demands collective action, and this initiative instills "
            "ecological responsibility among both students and former graduates. By nurturing green spaces today, "
            "we ensure a cleaner, healthier environment for future generations. Each sapling planted stands as a "
            "living symbol of our enduring bond with the institution."
        ),
    },
]

BANK_DETAILS = {
    "Account Name": "XYZ College Alumni Association",
    "Bank Name": "State Bank of India (SBI)",
    "Branch": "Khardaha Branch, West Bengal",
    "Account Number": "123456789012",
    "IFSC Code": "SBIN0001234",
    "UPI ID": "alumniassoc@sbi",
}

CONTACT_INFO = {
    "address": "123 College Road, Campus Building, Kolkata - 700117, West Bengal",
    "phone": "+91 98765 43210",
    "email": "contact@alumniassoc.org",
}

_GALLERY_CACHE: list[tuple[str, str]] | None = None


def load_zip_gallery_items(seconds_per_image: float = 3.6) -> tuple[list[tuple[str, str]], float]:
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

    duration = max(len(_GALLERY_CACHE) * seconds_per_image, 12.0)
    return _GALLERY_CACHE, duration


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>WBSU Alumni Association — Zoology</title>
  <style>
    :root {
      --bg-gradient: linear-gradient(160deg, #cce6ff 0%, #e5f2ff 52%, #d2e9ff 100%);
      --card-bg: #f5faff;
      --card-border: #82bff5;
      --contact-bg: #bfe0ff;
      --contact-border: #3f91db;
      --contact-accent: #084275;
      --text-main: #09223b;
      --text-muted: #285078;
      --accent: #1261b5;
      --accent-soft: #cbe4ff;
      --menu-btn-bg: #0c477a;
      --menu-btn-hover: #1662a3;
      --menu-btn-text: #ffffff;
      --overlay-bg: #eef7ff;
      --shadow-soft: 0 8px 22px rgba(9, 34, 59, 0.10);
    }

    body.dark-theme {
      --bg-gradient: linear-gradient(160deg, #051121 0%, #091b33 52%, #061426 100%);
      --card-bg: #0f2947;
      --card-border: #2b5d94;
      --contact-bg: #153961;
      --contact-border: #4789cf;
      --contact-accent: #8ccbff;
      --text-main: #eaf4ff;
      --text-muted: #a9cbed;
      --accent: #66b5ff;
      --accent-soft: #16375c;
      --menu-btn-bg: #66b5ff;
      --menu-btn-hover: #8ccbff;
      --menu-btn-text: #061426;
      --overlay-bg: #0d2440;
      --shadow-soft: 0 10px 26px rgba(0, 0, 0, 0.45);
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
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      text-align: center;
      transition: background 0.25s ease, color 0.25s ease;
    }

    .container {
      max-width: 1160px;
      margin: 0 auto;
      padding: 28px 20px 48px 20px;
      text-align: center;
    }

    /* Top-right MENU button (<MENU / MENU>) with 10px padding */
    .menu-toggle-btn {
      position: fixed;
      top: 16px;
      right: 18px;
      z-index: 10000;
      background-color: var(--menu-btn-bg);
      color: var(--menu-btn-text);
      border: 1.5px solid var(--card-border);
      border-radius: 8px;
      padding: 10px;
      font-size: 13px;
      font-weight: 800;
      line-height: 1;
      cursor: pointer;
      box-shadow: var(--shadow-soft);
      transition: background-color 0.2s ease, color 0.2s ease;
    }

    .menu-toggle-btn:hover {
      background-color: var(--menu-btn-hover);
    }

    /* Floating overlay box over current page content */
    .menu-overlay {
      display: none;
      position: fixed;
      top: 64px;
      right: 18px;
      width: 240px;
      z-index: 9999;
      background: var(--overlay-bg);
      color: var(--text-main);
      border: 1.5px solid var(--card-border);
      border-radius: 14px;
      padding: 16px;
      box-shadow: 0 14px 32px rgba(0, 0, 0, 0.35);
      text-align: left;
    }

    .menu-overlay.open {
      display: block;
    }

    .menu-section-title {
      font-size: 12px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--text-muted);
      margin: 12px 0 6px 0;
    }

    .menu-section-title:first-child {
      margin-top: 0;
    }

    .menu-nav-link {
      display: block;
      padding: 8px 10px;
      margin-bottom: 4px;
      border-radius: 8px;
      text-decoration: none;
      color: var(--text-main);
      font-weight: 600;
      font-size: 14px;
    }

    .menu-nav-link:hover,
    .menu-nav-link.active {
      background: var(--accent-soft);
      color: var(--accent);
    }

    .theme-option-btn {
      width: 48%;
      padding: 8px;
      border-radius: 8px;
      border: 1px solid var(--card-border);
      background: var(--card-bg);
      color: var(--text-main);
      font-weight: 700;
      cursor: pointer;
      font-size: 13px;
    }

    .theme-option-btn.active {
      background: var(--accent);
      color: #ffffff;
    }

    /* Animations */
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
      padding: 12px 16px 14px 16px;
      margin: 0 auto 14px auto;
      max-width: 980px;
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
      font-size: 2.1rem;
      font-weight: 800;
      margin: 0 0 6px 0;
    }

    .hero-title-wrap p {
      color: var(--text-muted);
      font-size: 1.02rem;
      margin: 0;
    }

    .auto-scroll-wrapper {
      width: 100%;
      overflow: hidden;
      border-radius: 16px;
      border: 1px solid var(--card-border);
      background-color: var(--card-bg);
      box-shadow: var(--shadow-soft);
      padding: 14px 0;
      margin: 0 auto 18px auto;
    }

    .auto-scroll-track {
      display: flex;
      width: max-content;
      gap: 16px;
      animation-name: scrollAcrossScreen;
      animation-timing-function: linear;
      animation-iteration-count: infinite;
    }

    .auto-scroll-wrapper:hover .auto-scroll-track {
      animation-play-state: paused;
    }

    .scroll-slide-card {
      flex: 0 0 auto;
      width: 310px;
      height: 215px;
      border-radius: 12px;
      overflow: hidden;
      border: 1px solid var(--card-border);
      background: var(--accent-soft);
    }

    .scroll-slide-card img {
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }

    .zoo-divider {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 12px;
      margin: 22px auto 14px auto;
      max-width: 900px;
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
      font-size: 0.78rem;
      letter-spacing: 0.03em;
      padding: 4px 12px;
      border-radius: 999px;
      margin-bottom: 8px;
      border: 1px solid var(--card-border);
    }

    .grid-2 {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(290px, 1fr));
      gap: 16px;
      margin-bottom: 16px;
    }

    .grid-3 {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: 16px;
      margin-bottom: 16px;
    }

    .grid-4 {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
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
      transform: translateY(-4px);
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
      font-size: 1.02rem;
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

    .bank-table {
      max-width: 720px;
      margin: 0 auto 24px auto;
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 14px;
      overflow: hidden;
      box-shadow: var(--shadow-soft);
    }

    .bank-row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 12px 18px;
      border-bottom: 1px solid var(--card-border);
      gap: 12px;
    }

    .bank-row:last-child {
      border-bottom: none;
    }

    .bank-val {
      font-family: monospace;
      background: var(--accent-soft);
      padding: 4px 10px;
      border-radius: 6px;
      font-weight: 700;
    }
  </style>
</head>
<body class="{{ 'dark-theme' if theme == 'Dark' else '' }}">
  <button id="menuToggleBtn" class="menu-toggle-btn" type="button" onclick="toggleMenu()">
    {{ 'MENU>' if menu_open else '<MENU' }}
  </button>

  <div id="menuOverlay" class="menu-overlay {{ 'open' if menu_open else '' }}">
    <div class="menu-section-title">Page</div>
    {% for p in pages %}
      <a class="menu-nav-link {{ 'active' if p == page else '' }}"
         href="/?page={{ p | urlencode }}&theme={{ theme }}&menu=1">{{ p }}</a>
    {% endfor %}

    <div class="menu-section-title">Theme</div>
    <div style="display:flex; justify-content:space-between; gap:8px;">
      <button type="button"
              class="theme-option-btn {{ 'active' if theme == 'Light' else '' }}"
              onclick="setTheme('Light')">Light</button>
      <button type="button"
              class="theme-option-btn {{ 'active' if theme == 'Dark' else '' }}"
              onclick="setTheme('Dark')">Dark</button>
    </div>
  </div>

  <div class="container">
    <div class="hero-title-wrap">
      <div>
        <svg width="86" height="58" viewBox="0 0 92 64" fill="none" xmlns="http://www.w3.org/2000/svg" class="zoo-float" aria-label="Zoology emblem">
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
        <h1>🐾 WBSU Zoology Alumni Association</h1>
        <p>Exploring Biodiversity • Mentorship &amp; Research • Giving Back to Our Alma Mater</p>
      </div>
    </div>

    {% if page == "Cover Page" %}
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

      <div class="zoo-divider"><span class="role-badge" style="margin:0;">🔬 Who Are We &amp; Our Vision</span></div>
      <div class="grid-2">
        <div class="blue-card">
          <h3>Who Are We?</h3>
          <p>We are a registered body of former students dedicated to maintaining a lifelong bond
          between the institution and its graduates. Our association connects batches across years,
          bringing together researchers, conservationists, educators, and leaders on one platform.</p>
        </div>
        <div class="blue-card">
          <h3>Our Vision</h3>
          <p>Our vision is to build a vibrant, supportive alumni community that actively contributes
          to student welfare, zoological research excellence, biodiversity awareness, and social impact
          through mentorship, scholarships, and collaborative initiatives.</p>
        </div>
      </div>

      <div class="zoo-divider"><span class="role-badge" style="margin:0;">🔬 Who's Who</span></div>
      <div class="grid-4">
        {% for member in committee %}
          <div class="blue-card">
            <span class="role-badge">{{ member.role }}</span><br/>
            <strong>{{ member.name }}</strong><br/>
            <span class="muted-text">{{ member.email }}</span>
          </div>
        {% endfor %}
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

    {% elif page == "Events" %}
      <h2>Our Events &amp; Initiatives</h2>
      {% for ev in events %}
        <div class="zoo-divider"><span class="role-badge" style="margin:0;">🔬 Initiative {{ loop.index }}</span></div>
        <div class="blue-card" style="max-width: 900px; margin: 0 auto 14px auto;">
          <h3>{{ ev.title }}</h3>
          <p>{{ ev.description }}</p>
        </div>
      {% endfor %}

    {% elif page == "Support Us" %}
      <h2>Support Us</h2>
      <div class="blue-card" style="max-width: 900px; margin: 0 auto 16px auto;">
        <p>Your generous contributions help fund student scholarships, zoological field seminars,
        ecological initiatives, and campus welfare programmes.</p>
      </div>
      <div class="zoo-divider"><span class="role-badge" style="margin:0;">🔬 Official Bank Account Details</span></div>
      <div class="bank-table">
        {% for k, v in bank_details.items() %}
          <div class="bank-row">
            <strong>{{ k }}</strong>
            <span class="bank-val">{{ v }}</span>
          </div>
        {% endfor %}
      </div>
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

    <div class="grid-3">
      <div class="contact-card">
        <span class="contact-title">Zoology Alumni Association</span>
        <span class="muted-text">Uniting past, present, and future generations of naturalists &amp; scholars.</span>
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
  </div>

  <script>
    function toggleMenu() {
      const overlay = document.getElementById("menuOverlay");
      const btn = document.getElementById("menuToggleBtn");
      const isOpen = overlay.classList.toggle("open");
      btn.textContent = isOpen ? "MENU>" : "<MENU";
    }

    function setTheme(mode) {
      const url = new URL(window.location.href);
      url.searchParams.set("theme", mode);
      url.searchParams.set("menu", "1");
      window.location.href = url.toString();
    }
  </script>
</body>
</html>
"""


@app.route("/")
def home():
    page = request.args.get("page", "Cover Page")
    if page not in PAGES:
        page = "Cover Page"

    theme = request.args.get("theme", "Light")
    if theme not in ("Light", "Dark"):
        theme = "Light"

    menu_open = request.args.get("menu", "0") == "1"

    gallery_items, gallery_duration = load_zip_gallery_items(seconds_per_image=3.6)

    pdf_rows = [
        {
            "year": item["year"],
            "filename": item["filename"],
            "exists": (PDF_DIR / item["filename"]).exists(),
        }
        for item in ALUMNI_PDFS
    ]

    return render_template_string(
        HTML_TEMPLATE,
        page=page,
        pages=PAGES,
        theme=theme,
        menu_open=menu_open,
        gallery_items=gallery_items,
        gallery_duration=gallery_duration,
        committee=COMMITTEE_MEMBERS,
        notable_alumni=NOTABLE_ALUMNI,
        alumni_pdfs=pdf_rows,
        events=EVENTS_DATA,
        bank_details=BANK_DETAILS,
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
