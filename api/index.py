import base64
import hashlib
import io
import json
import mimetypes
import re
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from flask import Flask, Response, make_response, redirect, render_template_string, request, send_file

app = Flask(__name__)

# --- 1. REPO & FILE PATHS ---
BASE_DIR = Path(__file__).resolve().parent.parent
IMAGES_DIR = BASE_DIR / "Images"
BOD_IMAGES_DIR = IMAGES_DIR / "BOD"
ADVISORS_IMAGES_DIR = IMAGES_DIR / "Special Advisors"
DISTINGUISHED_ALUMNI_IMAGES_DIR = IMAGES_DIR / "Distinguised alumni"
PHOTO_GALLERY_DIR = IMAGES_DIR / "Photo Gallery"
MAGAZINES_DIR = BASE_DIR / "Magazines"
NOTICES_DIR = BASE_DIR / "Notices"
ALUMNI_DETAILS_DIR = BASE_DIR / "Alumni details"
VIDEOS_DIR = BASE_DIR / "Videos"
PDF_DIR = BASE_DIR / "pdfs"

ZIP_FILENAMES = [
    "WhatsApp Unknown 2026-11-18 at 13.03.39.zip",
    "WhatsApp Unknown 2026-11-18 at 13.03.45.zip",
    "WhatsApp Unknown 2026-11-18 at 13.03.49.zip",
    "reunions_photos-20261218T080242Z-1-001.zip",
]

PLANTATION_ZIP_FILENAME = "Plantation_events-20261220T094116Z-1-001.zip"

GITHUB_RAW_BASE = "https://raw.githubusercontent.com/SristiSarkarMCKV/AAZ-WBSU/main"
GITHUB_API_CONTENTS_BASE = "https://api.github.com/repos/SristiSarkarMCKV/AAZ-WBSU/contents"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}

FOLDER_MAP = {
    "bod": ("BOD", BOD_IMAGES_DIR),
    "advisors": ("Special Advisors", ADVISORS_IMAGES_DIR),
    "alumni": ("Distinguised alumni", DISTINGUISHED_ALUMNI_IMAGES_DIR),
    "gallery": ("Photo Gallery", PHOTO_GALLERY_DIR),
}

# --- 2. WEBSITE DATA ---
PAGES = ["Home", "Notices", "Alumni Corner", "Magazines & Gallery"]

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
    {"role": "Honorable President", "name": "Dr. Shamee Bhattacharjee"},
    {"role": "General Secretary", "name": "Prof. Deba Prasad Mandal"},
    {"role": "Treasurer", "name": "Mr. Debanjan Das"},
    {"role": "Vice President Executive", "name": "Dr. Pritha Mukherjee"},
    {"role": "Vice President Planning", "name": "Mr. Debojyoty Ghosh"},
    {"role": "Asst. General Secretary I", "name": "Ms. Ankhi Sarkar"},
    {"role": "Asst. General Secretary II", "name": "Ms. Basusri Dandapat"},
    {"role": "Asst. Treasurer I", "name": "Mr. Pritam Gain"},
    {"role": "Asst. Treasurer II", "name": "Mr. Sayan Bhowal"},
    {"role": "General Member I", "name": "Mr. Diptajit Biswas"},
    {"role": "General Member II", "name": "Mr. Nilanjan Das"},
]

SPECIAL_ADVISORS = [
    {"name": "Prof. Silanjan Bhattacharyaa", "designation": "Ex HoD, Ex Dean of Science, WBSU", "email": ""},
    {"name": "Prof. Narayan Ghorai", "designation": "Registrar WBSU", "email": ""},
    {"name": "Prof. Chiranjib Pal", "designation": "", "email": ""},
    {"name": "Prof. Samir Kumar Saha", "designation": "", "email": ""},
]

PRESIDENT_PORTRAIT_FILENAME = (
    "DR. SHAMEE BHATTACHAARJEE_Honourable President_shamee1405@gmail.com_"
    "Associate Professor, Head, Dept of Zoology, WBSU.jpeg"
)

PRESIDENT_MESSAGE = {
    "heading": "From the President's Desk",
    "lookup_name": "Dr. Shamee Bhattacharjee",
    "designations": [
        "President of Alumni Association of Zoology, WBSU",
    ],
    "paragraphs": [
        "Dear Alumni,",
        "Warm Greeting to each one of you!",
        (
            "It gives me immense pride and happiness to witness the launch of our official Alumni "
            "Association website- a digital space to stay connected, celebrate our achievements, "
            "create and explore opportunities."
        ),
        (
            "Looking back, it brings me a deep sense of nostalgia…… It seems as if it was just the "
            "other day when our association took its baby steps…and with time it grew from strength "
            "to strength. The journey of our association, so far, has been incredible, to say the "
            "least, and for this the entire credit goes to each one of you! You all have enriched "
            "this journey with your remarkable achievements and success stories. I believe that the "
            "launch of this website is a significant milestone of our journey together."
        ),
        (
            "The purpose of this website of our Alumni Association is to strengthen connections "
            "between you and your alma mater, to facilitate networking and collaborations, to renew "
            "old friendships, to celebrate the successes of our alumni and most importantly to offer "
            "a space where you can support each other, not only during fair weather but also in times "
            "of hardships."
        ),
        (
            "As you navigate through the website, I am sure, you too will be filled with a feeling "
            "of nostalgia and joy. You are encouraged to update your profiles, stay involved with "
            "your community and give suggestions to improve the experience. This way we can create a "
            "vibrant and thriving Alumni Association of Zoology (AAZ) of WBSU. I am hopeful that "
            "together we can build a powerful network which will carry the legacy of AAZ far and "
            "wide globally."
        ),
        (
            "My Heartfelt Thanks to all of you for your continued trust and support and my Best "
            "Wishes to this online initiative which will showcase the impactful journey of AAZ "
            "creating a source of inspirations for the current and future ‘Zoophilians’ of WBSU!"
        ),
        "Stay Happy and Blessed.",
    ],
}

ALUMNI_DIRECTORY_ITEMS = [
    {"filename": "MSC_student_directory.pdf", "label": "M.Sc. Student Directory"},
    {"filename": "Phd_scholar_directory.pdf", "label": "Ph.D. Scholar Directory"},
]

NOTICE_ITEMS: list[dict[str, str]] = [
    {
        "filename": "AAZ_BOD_1st_meeting_2026.pdf",
        "ascii_name": "AAZ_BOD_1st_meeting_2026.pdf",
        "label": "AAZ_BOD_1st_meeting_2026",
        "raw_url": f"{GITHUB_RAW_BASE}/Notices/AAZ_BOD_1st_meeting_2026.pdf",
    },
]

CONTACT_INFO = {
    "address": ORG_LOC,
    "email": "aazwbsu2019@gmail.com",
    "facebook_url": "https://www.facebook.com/share/g/17tmCSaH5z/",
    "youtube_url": "https://www.youtube.com/@aazwestbengalstateuniversity",
    "feedback_url": "https://forms.gle/tqqkdcd4QwXwUsvF8",
}

DEVELOPER_INFO = {
    "tagline": "Crafted & Maintained by",
    "name": "SRISTI SARKAR",
    "email": "emailsristisarkar@gmail.com",
}

# --- 3. CACHES ---
_FOLDER_META_CACHE: dict[str, list[dict[str, str]]] = {}
_ZIP_INDEX_CACHE: dict[str, list[dict[str, object]]] = {}
_BYTES_CACHE: dict[str, tuple[bytes, str]] = {}
_MAGAZINES_CACHE: list[dict[str, str]] | None = None
_ALUMNI_DETAILS_CACHE: list[dict[str, str]] | None = None


def _cache_binary_response(data: bytes, mime_type: str, max_age: int = 86400) -> Response:
    etag = hashlib.md5(data).hexdigest()
    if request.headers.get("If-None-Match") == etag:
        return Response(status=304, headers={"ETag": etag, "Cache-Control": f"public, max-age={max_age}"})
    return Response(
        data,
        status=200,
        headers={
            "Content-Type": mime_type,
            "Cache-Control": f"public, max-age={max_age}, stale-while-revalidate=604800",
            "ETag": etag,
            "X-Content-Type-Options": "nosniff",
        },
    )


def _normalize_role_spelling(role: str) -> str:
    return re.sub(r"\bhonarable\b", "Honorable", role, flags=re.IGNORECASE)


def _normalize_person_key(text: str) -> str:
    cleaned = re.sub(r"\b(dr|prof|mr|mrs|ms|smt|sri|shri)\b\.?", " ", text.lower())
    return re.sub(r"[^a-z0-9]+", " ", cleaned).strip()


def _parse_bod_filename_metadata(stem: str) -> dict[str, str]:
    parts = [p.strip() for p in stem.split("_")]
    name_clean = re.sub(r"\s+", " ", (parts[0] if parts else stem).replace("-", " ")).strip()
    post_clean = _normalize_role_spelling(
        re.sub(r"\s+", " ", (parts[1] if len(parts) >= 2 else "").replace("-", " ")).strip()
    )
    email_clean = ""
    occupation_clean = ""
    if len(parts) >= 3:
        cand_email = parts[2].strip()
        if "@" in cand_email:
            email_clean = cand_email
            if len(parts) >= 4:
                occupation_clean = re.sub(r"\s+", " ", "_".join(parts[3:]).replace("-", " ")).strip()
        else:
            occupation_clean = re.sub(r"\s+", " ", "_".join(parts[2:]).replace("-", " ")).strip()
    return {"name": name_clean, "post": post_clean, "email": email_clean, "occupation": occupation_clean}


def _parse_advisor_filename_metadata(stem: str) -> dict[str, str]:
    parts = [p.strip() for p in stem.split("_")]
    name_clean = re.sub(r"\s+", " ", (parts[0] if parts else stem).replace("-", " ")).strip()
    designation_clean = re.sub(r"\s+", " ", (parts[1] if len(parts) >= 2 else "").replace("-", " ")).strip()
    email_clean = ""
    if len(parts) >= 3:
        tail = " ".join(parts[2:]).strip()
        if "@" in tail:
            email_clean = re.sub(r"\s+", "", tail)
        elif not designation_clean:
            designation_clean = tail
    return {"name": name_clean, "designation": designation_clean, "email": email_clean}


def _fetch_bytes(local_path: Path, raw_url: str, timeout: int = 10) -> tuple[bytes | None, str | None]:
    cache_key = str(local_path)
    if cache_key in _BYTES_CACHE:
        return _BYTES_CACHE[cache_key]

    if local_path.exists() and local_path.is_file():
        try:
            data = local_path.read_bytes()
            mime = mimetypes.guess_type(local_path.name)[0] or "application/octet-stream"
            _BYTES_CACHE[cache_key] = (data, mime)
            return data, mime
        except Exception:
            pass

    try:
        req = urllib.request.Request(
            raw_url,
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; AAZWBSU/1.0)",
                "Accept": "image/*,application/pdf,*/*;q=0.8",
            },
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = resp.read()
            hdr_mime = (resp.headers.get("Content-Type") or "").split(";")[0].strip()
            mime = hdr_mime if hdr_mime else (mimetypes.guess_type(local_path.name)[0] or "application/octet-stream")
            _BYTES_CACHE[cache_key] = (data, mime)
            return data, mime
    except Exception:
        return None, None


def _list_folder_meta(folder_key: str) -> list[dict[str, str]]:
    if folder_key in _FOLDER_META_CACHE:
        return _FOLDER_META_CACHE[folder_key]

    folder_name, local_dir = FOLDER_MAP[folder_key]
    entries_out: list[dict[str, str]] = []

    if local_dir.exists() and local_dir.is_dir():
        for p in sorted(local_dir.iterdir(), key=lambda item: item.name.lower()):
            if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS:
                entries_out.append({
                    "filename": p.name,
                    "url": f"/media/folder/{folder_key}/{urllib.parse.quote(p.name, safe='')}",
                    "raw_url": (
                        f"{GITHUB_RAW_BASE}/Images/"
                        f"{urllib.parse.quote(folder_name, safe='')}/"
                        f"{urllib.parse.quote(p.name, safe='')}"
                    ),
                })
    else:
        encoded_folder = urllib.parse.quote(folder_name, safe="")
        api_url = f"{GITHUB_API_CONTENTS_BASE}/Images/{encoded_folder}"
        try:
            req = urllib.request.Request(
                api_url,
                headers={"User-Agent": "Mozilla/5.0", "Accept": "application/vnd.github+json"},
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                entries = json.loads(resp.read().decode("utf-8"))
                if isinstance(entries, list):
                    for entry in sorted(entries, key=lambda e: str(e.get("name", "")).lower()):
                        if entry.get("type") != "file":
                            continue
                        fname = str(entry.get("name", "")).strip()
                        if Path(fname).suffix.lower() in IMAGE_EXTENSIONS:
                            raw_url = entry.get("download_url") or (
                                f"{GITHUB_RAW_BASE}/Images/{encoded_folder}/{urllib.parse.quote(fname, safe='')}"
                            )
                            entries_out.append({
                                "filename": fname,
                                "url": f"/media/folder/{folder_key}/{urllib.parse.quote(fname, safe='')}",
                                "raw_url": raw_url,
                            })
        except Exception:
            pass

    _FOLDER_META_CACHE[folder_key] = entries_out
    return entries_out


def _get_zip_entries(kind: str, zip_filenames: list[str]) -> list[dict[str, object]]:
    if kind in _ZIP_INDEX_CACHE:
        return _ZIP_INDEX_CACHE[kind]

    items: list[dict[str, object]] = []
    for zname in zip_filenames:
        local_candidate = IMAGES_DIR / zname
        raw_url = f"{GITHUB_RAW_BASE}/Images/{urllib.parse.quote(zname, safe='')}"
        zip_bytes, _ = _fetch_bytes(local_candidate, raw_url, timeout=12)
        if not zip_bytes:
            continue
        try:
            with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
                for member in sorted(zf.infolist(), key=lambda m: m.filename):
                    if member.is_dir():
                        continue
                    clean_name = Path(member.filename).name
                    ext = Path(clean_name).suffix.lower()
                    if ext in IMAGE_EXTENSIONS and not clean_name.startswith("._"):
                        mime_type = mimetypes.guess_type(clean_name)[0] or "image/jpeg"
                        idx = len(items)
                        items.append({
                            "filename": clean_name,
                            "mime": mime_type,
                            "data": zf.read(member),
                            "url": f"/media/zip/{kind}/{idx}",
                        })
        except Exception:
            continue

    _ZIP_INDEX_CACHE[kind] = items
    return items


def _match_bod_member(person_name: str, folder_items: list[dict[str, str]], fallback_url: str) -> dict[str, str]:
    target_key = _normalize_person_key(person_name)
    target_tokens = set(target_key.split())
    best_url = fallback_url
    best_meta = {"post": "", "email": "", "occupation": ""}
    best_score = 0

    for item in folder_items:
        meta = _parse_bod_filename_metadata(Path(item["filename"]).stem)
        cand_key = _normalize_person_key(meta["name"])
        if not cand_key:
            continue
        cand_tokens = set(cand_key.split())
        score = 0
        if cand_key == target_key:
            score = 100
        elif target_key and (target_key in cand_key or cand_key in target_key):
            score = 80
        else:
            overlap = len(target_tokens & cand_tokens)
            if overlap >= 2:
                score = 50 + overlap * 10
            elif overlap == 1 and len(target_tokens) == 1:
                score = 40
        if score > best_score:
            best_score = score
            best_url = item["url"]
            best_meta = meta

    return {"photo_url": best_url, **best_meta}


def _match_advisor_member(advisor: dict[str, str], folder_items: list[dict[str, str]], fallback_url: str) -> dict[str, str]:
    person_name = advisor["name"]
    target_key = _normalize_person_key(person_name)
    target_tokens = set(target_key.split())
    best_url = fallback_url
    best_meta = {"name": person_name, "designation": advisor.get("designation", ""), "email": advisor.get("email", "")}
    best_score = 0

    for item in folder_items:
        meta = _parse_advisor_filename_metadata(Path(item["filename"]).stem)
        cand_key = _normalize_person_key(meta["name"])
        if not cand_key:
            continue
        cand_tokens = set(cand_key.split())
        score = 0
        if cand_key == target_key:
            score = 100
        elif target_key and (target_key in cand_key or cand_key in target_key):
            score = 80
        else:
            overlap = len(target_tokens & cand_tokens)
            if overlap >= 2:
                score = 50 + overlap * 10
            elif overlap == 1 and len(target_tokens) == 1:
                score = 40
        if score > best_score:
            best_score = score
            best_url = item["url"]
            best_meta = meta

    return {
        "photo_url": best_url,
        "name": best_meta["name"] or person_name,
        "designation": best_meta["designation"] or advisor.get("designation", ""),
        "email": best_meta["email"] or advisor.get("email", ""),
    }


def get_distinguished_alumni() -> list[dict[str, str]]:
    items = []
    for entry in _list_folder_meta("alumni"):
        meta = _parse_advisor_filename_metadata(Path(entry["filename"]).stem)
        items.append({
            "name": (meta["name"] or Path(entry["filename"]).stem).rstrip(" ,-_").strip(),
            "designation": (meta["designation"] or "").rstrip(" ,-_").strip(),
            "email": meta["email"],
            "photo_url": entry["url"],
        })
    return items


def _is_mobile_user_agent(user_agent: str) -> bool:
    ua = (user_agent or "").lower()
    return any(t in ua for t in ("android", "iphone", "ipod", "ipad", "windows phone", "mobile", "opera mini", "blackberry"))


def _sanitize_ascii_filename(filename: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in ("-", "_", ".") else "_" for ch in filename).strip("_")
    return cleaned if cleaned.lower().endswith(".pdf") else f"{cleaned or 'document'}.pdf"


def get_published_notices() -> list[dict[str, str]]:
    discovered, seen = [], set()
    if NOTICES_DIR.exists() and NOTICES_DIR.is_dir():
        for p in sorted(NOTICES_DIR.glob("*.pdf"), key=lambda x: x.name.lower()):
            if p.name not in seen:
                seen.add(p.name)
                discovered.append({
                    "filename": p.name,
                    "ascii_name": _sanitize_ascii_filename(p.name),
                    "label": p.stem,
                    "raw_url": f"{GITHUB_RAW_BASE}/Notices/{urllib.parse.quote(p.name, safe='')}",
                })
    for item in NOTICE_ITEMS:
        fname = item.get("filename", "").strip()
        if fname and fname not in seen:
            seen.add(fname)
            discovered.append({
                "filename": fname,
                "ascii_name": item.get("ascii_name") or _sanitize_ascii_filename(fname),
                "label": item.get("label") or Path(fname).stem,
                "raw_url": item.get("raw_url") or f"{GITHUB_RAW_BASE}/Notices/{urllib.parse.quote(fname, safe='')}",
            })
    return discovered


def get_alumni_directory_pdfs() -> list[dict[str, str]]:
    global _ALUMNI_DETAILS_CACHE
    if _ALUMNI_DETAILS_CACHE is not None:
        return _ALUMNI_DETAILS_CACHE
    discovered, seen = [], set()
    if ALUMNI_DETAILS_DIR.exists() and ALUMNI_DETAILS_DIR.is_dir():
        for p in sorted(ALUMNI_DETAILS_DIR.glob("*.pdf"), key=lambda x: x.name.lower()):
            if p.name not in seen:
                seen.add(p.name)
                discovered.append({
                    "filename": p.name,
                    "ascii_name": _sanitize_ascii_filename(p.name),
                    "label": p.stem.replace("_", " "),
                    "raw_url": f"{GITHUB_RAW_BASE}/Alumni%20details/{urllib.parse.quote(p.name, safe='')}",
                })
    for item in ALUMNI_DIRECTORY_ITEMS:
        if item["filename"] not in seen:
            seen.add(item["filename"])
            discovered.append({
                "filename": item["filename"],
                "ascii_name": _sanitize_ascii_filename(item["filename"]),
                "label": item["label"],
                "raw_url": f"{GITHUB_RAW_BASE}/Alumni%20details/{urllib.parse.quote(item['filename'], safe='')}",
            })
    if discovered:
        _ALUMNI_DETAILS_CACHE = discovered
    return discovered


def get_published_magazines() -> list[dict[str, str]]:
    global _MAGAZINES_CACHE
    if _MAGAZINES_CACHE is not None:
        return _MAGAZINES_CACHE
    discovered, seen = [], set()
    if MAGAZINES_DIR.exists() and MAGAZINES_DIR.is_dir():
        for p in sorted(MAGAZINES_DIR.glob("*.pdf"), key=lambda x: x.name.lower()):
            if p.name not in seen:
                seen.add(p.name)
                discovered.append({
                    "filename": p.name,
                    "ascii_name": _sanitize_ascii_filename(p.name),
                    "label": p.stem,
                    "raw_url": f"{GITHUB_RAW_BASE}/Magazines/{urllib.parse.quote(p.name, safe='')}",
                })
    if not discovered:
        try:
            req = urllib.request.Request(f"{GITHUB_API_CONTENTS_BASE}/Magazines", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                entries = json.loads(resp.read().decode("utf-8"))
                if isinstance(entries, list):
                    for e in sorted(entries, key=lambda x: str(x.get("name", "")).lower()):
                        fname = e.get("name", "")
                        if e.get("type") == "file" and fname.lower().endswith(".pdf") and fname not in seen:
                            seen.add(fname)
                            discovered.append({
                                "filename": fname,
                                "ascii_name": _sanitize_ascii_filename(fname),
                                "label": Path(fname).stem,
                                "raw_url": e.get("download_url") or f"{GITHUB_RAW_BASE}/Magazines/{urllib.parse.quote(fname, safe='')}",
                            })
        except Exception:
            pass
    if discovered:
        _MAGAZINES_CACHE = discovered
    return discovered


def get_natures_bliss_items() -> list[dict[str, str]]:
    return [
        {
            "uri": entry["url"],
            "filename": entry["filename"],
            "label": re.sub(r"\s+", " ", Path(entry["filename"]).stem.replace("_", " ").replace("-", " ")).strip() or entry["filename"],
        }
        for entry in _list_folder_meta("gallery")
    ]


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta id="viewportMeta" name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <meta name="color-scheme" content="light dark" />
  <meta id="themeColorMeta" name="theme-color" content="{{ '#e5f2ff' if theme == 'Light' else '#091d36' }}" />
  <title>Alumni Association of Zoology — WBSU</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700;800&family=Cormorant+Garamond:ital,wght@0,600;0,700;1,600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <script src="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js" defer></script>
  <style>
    :root {
      color-scheme: dark;
      --bg-gradient: linear-gradient(160deg, #051121 0%, #091d36 52%, #051224 100%);
      --text-main: #eef6ff;
      --text-muted: #9ec5e8;
      --heading-color: #7cc4fa;
      --subheading-color: #ffd180;
      --accent: #58b4ff;
      --accent-soft: rgba(88, 180, 255, 0.16);
      --nav-bg: rgba(7, 21, 41, 0.97);
      --nav-border: rgba(124, 196, 250, 0.25);
      --theme-btn-bg: #dff0ff;
      --theme-btn-text: #071e38;
      --theme-btn-border: #9bcaf7;
      --contact-bg: linear-gradient(180deg, #020812 0%, #01050c 100%);
      --contact-border: #1e3a5f;
      --contact-heading: #9ad2ff;
      --bottom-bar-bg: #010409;
      --bottom-bar-text: #eaf5ff;
      --dev-bar-bg: #000307;
      --dev-bar-text: #d6ecff;
      --logo-filter: drop-shadow(0 0 12px rgba(154, 214, 255, 0.5));
      --scrollbar-track: #07172b;
      --scrollbar-thumb: #d62828;
      --scrollbar-thumb-hover: #ef233c;
    }

    body.light-theme {
      color-scheme: light;
      --bg-gradient: linear-gradient(160deg, #cce6ff 0%, #e5f2ff 52%, #d2e9ff 100%);
      --text-main: #09223b;
      --text-muted: #285078;
      --heading-color: #0c4a8a;
      --subheading-color: #8b3a12;
      --accent: #1261b5;
      --accent-soft: rgba(18, 97, 181, 0.12);
      --nav-bg: rgba(226, 241, 255, 0.98);
      --nav-border: rgba(18, 97, 181, 0.25);
      --theme-btn-bg: #081c36;
      --theme-btn-text: #eef6ff;
      --theme-btn-border: #193f6e;
      --contact-bg: linear-gradient(180deg, #8ab7e6 0%, #6d9fd6 100%);
      --contact-border: #4879b0;
      --contact-heading: #062547;
      --bottom-bar-bg: #3b699c;
      --bottom-bar-text: #f4faff;
      --dev-bar-bg: #2c5582;
      --dev-bar-text: #e6f3ff;
      --logo-filter: drop-shadow(0 4px 10px rgba(6, 37, 71, 0.3));
      --scrollbar-track: #d9ecff;
      --scrollbar-thumb: #d62828;
      --scrollbar-thumb-hover: #b81d1d;
    }

    * { box-sizing: border-box; }

    html, body {
      margin: 0;
      padding: 0;
      min-height: 100vh;
      min-height: 100dvh;
      display: flex;
      flex-direction: column;
      background: var(--bg-gradient);
      color: var(--text-main);
      font-family: "Plus Jakarta Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      text-align: center;
      scrollbar-width: thin;
      scrollbar-color: var(--scrollbar-thumb) var(--scrollbar-track);
    }

    .opening-video-screen {
      position: fixed;
      inset: 0;
      width: 100vw;
      height: 100dvh;
      z-index: 20000;
      background: #A6D5F6;
      display: flex;
      align-items: center;
      justify-content: center;
      overflow: hidden;
    }
    .opening-video-screen.dark-video-screen { background: #0A2D6E; }
    .opening-video-screen.hidden { display: none !important; pointer-events: none !important; }
    .opening-video-screen video { width: 100%; height: 100%; object-fit: cover; display: block; }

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
      contain: layout style;
    }

    .nav-spacer { flex: 1; }
    .page-tabs { display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: 14px; }
    .page-tab-link {
      text-decoration: none;
      color: var(--text-main);
      padding: 10px 12px;
      font-family: "Cormorant Garamond", Georgia, serif;
      font-weight: 700;
      font-size: 1.12rem;
    }
    .page-tab-link.active {
      color: var(--heading-color);
      text-decoration: underline;
      text-underline-offset: 6px;
      text-decoration-thickness: 2.5px;
    }
    .extreme-right-theme { flex: 1; display: flex; justify-content: flex-end; }
    .theme-opposite-btn {
      background-color: var(--theme-btn-bg);
      color: var(--theme-btn-text);
      border: 1.5px solid var(--theme-btn-border);
      border-radius: 8px;
      padding: 10px 14px;
      font-family: "Cinzel", Georgia, serif;
      font-size: 0.85rem;
      font-weight: 800;
      cursor: pointer;
    }

    .container { flex: 1 0 auto; width: 100%; max-width: 1120px; margin: 0 auto; padding: 44px 22px 48px 22px; }
    .logo-fixed-stage { padding: 6px 12px; margin: 0 auto 14px auto; display: flex; justify-content: center; }
    .top-logo-img { height: 156px; width: auto; max-width: 420px; filter: var(--logo-filter); object-fit: contain; }

    .hero-header { margin: 0 auto 64px auto; max-width: 980px; }
    .hero-title-line { font-family: "Cinzel", Georgia, serif; color: var(--heading-color); font-size: 1.95rem; font-weight: 800; margin: 8px 0 6px 0; }
    .hero-reg { font-family: "Cormorant Garamond", Georgia, serif; color: var(--subheading-color); font-size: 1.2rem; font-weight: 700; font-style: italic; margin: 10px 0 4px 0; }
    .hero-loc { color: var(--text-muted); font-size: 0.98rem; margin: 0; }

    .section-header { font-family: "Cinzel", Georgia, serif; color: var(--heading-color); font-size: 1.58rem; font-weight: 700; margin: 72px 0 24px 0; }
    .pillar-heading { font-family: "Cormorant Garamond", Georgia, serif; color: var(--subheading-color); font-size: 1.34rem; font-weight: 700; margin: 34px 0 10px 0; }
    .body-copy { max-width: 900px; margin: 0 auto 22px auto; color: var(--text-main); font-size: 1rem; line-height: 1.8; }
    .muted-copy { max-width: 900px; margin: 0 auto 22px auto; color: var(--text-muted); font-size: 0.96rem; line-height: 1.72; }

    @keyframes scrollMarquee {
      0% { transform: translate3d(0, 0, 0); }
      100% { transform: translate3d(-50%, 0, 0); }
    }

    .auto-scroll-wrapper { width: 100%; overflow: hidden; padding: 14px 0; margin: 0 auto 52px auto; contain: layout paint; }
    .auto-scroll-track {
      display: flex;
      align-items: center;
      width: max-content;
      gap: 18px;
      will-change: transform;
      animation: scrollMarquee var(--marquee-duration, 60s) linear infinite;
    }
    .auto-scroll-wrapper:hover .auto-scroll-track { animation-play-state: paused; }
    .scroll-slide-card { flex: 0 0 auto; height: 220px; min-width: 150px; max-width: 420px; display: flex; align-items: center; justify-content: center; }
    .scroll-slide-card img { max-height: 100%; max-width: 100%; object-fit: contain; border-radius: 10px; }

    .notices-page-list { max-width: 820px; margin: 0 auto 64px auto; display: flex; flex-direction: column; gap: 14px; }
    .notices-empty-box { max-width: 820px; margin: 0 auto 64px auto; border-radius: 12px; border: 2px solid var(--subheading-color); background: #fff; color: #09223b; padding: 18px 22px; }
    .notice-page-row { display: flex; align-items: center; justify-content: space-between; padding: 14px 20px; border-radius: 12px; border: 1px solid var(--nav-border); background: var(--accent-soft); text-decoration: none; color: var(--text-main); font-weight: 600; }
    .notice-pdf-badge { font-size: 0.78rem; font-family: "Cinzel", Georgia, serif; color: var(--subheading-color); }

    .committee-stack { max-width: 800px; margin: 0 auto 68px auto; display: flex; flex-direction: column; gap: 24px; }
    .committee-row { display: flex; align-items: center; gap: 24px; padding: 18px 20px; border-radius: 14px; border: 1px solid var(--nav-border); background: var(--accent-soft); text-align: left; }
    .committee-frame { width: 116px; height: 116px; border-radius: 12px; overflow: hidden; background: var(--accent-soft); flex: 0 0 116px; }
    .committee-frame img { width: 100%; height: 100%; object-fit: cover; display: block; }
    .committee-text { flex: 1; display: flex; flex-direction: column; gap: 4px; }
    .committee-role { font-family: "Cinzel", Georgia, serif; color: var(--subheading-color); font-size: 0.88rem; font-weight: 700; text-transform: uppercase; }
    .committee-name { font-family: "Cormorant Garamond", Georgia, serif; color: var(--heading-color); font-size: 1.48rem; font-weight: 700; margin: 0; }
    .committee-occupation { color: var(--text-main); font-size: 0.96rem; margin: 0; }
    .committee-email { color: var(--accent); font-size: 0.9rem; font-weight: 600; text-decoration: none; word-break: break-word; }

    .president-card { max-width: 920px; margin: 0 auto 68px auto; padding: 28px 26px; border-radius: 16px; border: 1px solid var(--nav-border); background: var(--accent-soft); display: flex; align-items: flex-start; gap: 28px; text-align: left; }
    .president-portrait { flex: 0 0 144px; width: 144px; height: 144px; border-radius: 14px; overflow: hidden; border: 2px solid var(--subheading-color); }
    .president-portrait img { width: 100%; height: 100%; object-fit: cover; display: block; }
    .president-designation { font-family: "Cormorant Garamond", Georgia, serif; color: var(--subheading-color); font-size: 1.18rem; font-weight: 700; font-style: italic; margin: 0 0 4px 0; }
    .president-message-text p { margin: 0 0 14px 0; color: var(--text-main); font-size: 0.98rem; line-height: 1.8; }

    .magazine-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 36px; margin: 28px auto 68px auto; }
    .magazine-open-link { display: flex; flex-direction: column; align-items: center; gap: 12px; text-decoration: none; color: inherit; }
    .magazine-first-page-box { width: 100%; max-width: 310px; height: 390px; border-radius: 10px; overflow: hidden; border: 1px solid var(--nav-border); background: var(--accent-soft); display: flex; align-items: center; justify-content: center; position: relative; }
    .magazine-first-page-box canvas { width: 100%; height: 100%; object-fit: contain; display: block; }
    .magazine-fallback-label { font-family: "Cinzel", Georgia, serif; font-size: 0.85rem; font-weight: 700; color: var(--heading-color); padding: 16px; }

    .gallery-expand-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 28px; margin: 28px auto 68px auto; }
    .gallery-expand-btn { border: none; background: transparent; padding: 6px; cursor: pointer; display: flex; flex-direction: column; align-items: center; gap: 10px; border-radius: 10px; }
    .gallery-expand-thumb { width: 100%; height: 185px; display: flex; align-items: center; justify-content: center; overflow: hidden; border-radius: 10px; background: var(--accent-soft); }
    .gallery-expand-thumb img { max-width: 100%; max-height: 100%; object-fit: contain; display: block; }
    .gallery-caption { font-size: 0.9rem; font-weight: 600; color: var(--text-main); }

    .fullscreen-modal { display: none; position: fixed; inset: 0; z-index: 15000; background: rgba(0, 0, 0, 0.92); align-items: center; justify-content: center; flex-direction: column; gap: 14px; padding: 24px 76px; }
    .fullscreen-modal.open { display: flex; }
    .fullscreen-modal img { max-width: 90vw; max-height: 82vh; object-fit: contain; border-radius: 8px; }
    .fullscreen-caption { color: #eef6ff; font-size: 0.98rem; font-weight: 600; }
    .modal-nav-btn { position: fixed; top: 50%; transform: translateY(-50%); background: rgba(255, 255, 255, 0.16); color: #fff; border: 1px solid rgba(255, 255, 255, 0.35); border-radius: 10px; width: 48px; height: 58px; font-size: 1.7rem; cursor: pointer; }
    .modal-nav-btn.prev { left: 18px; }
    .modal-nav-btn.next { right: 18px; }
    .close-modal-btn { position: fixed; top: 18px; right: 22px; background: rgba(255, 255, 255, 0.16); color: #fff; border: 1px solid rgba(255, 255, 255, 0.35); border-radius: 8px; padding: 8px 14px; font-size: 1.1rem; cursor: pointer; }

    .contact-us-band { width: 100%; background: var(--contact-bg); border-top: 2px solid var(--contact-border); padding: 52px 20px 60px 20px; margin-top: 72px; }
    .contact-us-inner { max-width: 1040px; margin: 0 auto; }
    .contact-us-title { font-family: "Cinzel", Georgia, serif; color: var(--contact-heading); font-size: 1.58rem; font-weight: 800; margin: 0 0 28px 0; }
    .contact-columns { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 28px; }
    .contact-col-label { font-family: "Cormorant Garamond", Georgia, serif; color: var(--contact-heading); font-size: 1.2rem; font-weight: 700; display: block; margin-bottom: 6px; }
    .social-links-row { margin-top: 32px; display: flex; flex-wrap: wrap; justify-content: center; gap: 16px; }
    .social-link-btn { display: inline-flex; align-items: center; gap: 10px; padding: 10px 18px; border-radius: 10px; border: 1px solid var(--contact-border); background: rgba(255, 255, 255, 0.08); color: var(--contact-heading); text-decoration: none; font-weight: 700; }
    .social-icon { width: 20px; height: 20px; }

    .site-footer-stack { margin-top: auto; width: 100%; }
    .copyright-bar { width: 100%; background: var(--bottom-bar-bg); color: var(--bottom-bar-text); padding: 8px 14px; font-size: 0.78rem; }
    .developer-bar { width: 100%; background: var(--dev-bar-bg); color: var(--dev-bar-text); padding: 10px 16px calc(10px + env(safe-area-inset-bottom, 0px)) 16px; font-size: 0.78rem; display: flex; flex-wrap: wrap; justify-content: center; gap: 8px; }
    .developer-icon { width: 15px; height: 15px; }
    .developer-credit-link { color: var(--dev-bar-text); text-decoration: none; font-weight: 600; }

    @media (max-width: 650px) {
      .nav-spacer { display: none; }
      .committee-row, .president-card { flex-direction: column; align-items: center; text-align: center; }
      .fullscreen-modal { padding: 20px 56px; }
    }
  </style>
</head>
<body class="{{ 'light-theme' if theme == 'Light' else '' }}">
  <div id="openingVideoScreen" class="opening-video-screen hidden" aria-hidden="true" onclick="dismissIntroImmediately()">
    <video id="openingVideo" autoplay muted playsinline preload="none"></video>
  </div>

  <script>
    const THEME_STORAGE_KEY = "aaz_wbsu_selected_theme";
    const THEME_EXPLICIT_KEY = "aaz_wbsu_theme_explicit";
    const THEME_COOKIE_NAME = "aaz_wbsu_theme";
    const THEME_EXPLICIT_COOKIE = "aaz_wbsu_theme_explicit";
    const INTRO_DONE_KEY = "aaz_wbsu_intro_done";
    const INTRO_MAX_MS = 10000;

    const VIDEO_URLS = {
      desktop: { Dark: "{{ dark_video_url }}", Light: "{{ light_video_url }}" },
      mobile: { Dark: "{{ dark_mobile_video_url }}", Light: "{{ light_mobile_video_url }}" }
    };
    const SERVER_IS_MOBILE = {{ 'true' if is_mobile_ua else 'false' }};
    let INTRO_TIMER = null;
    let INTRO_COMPLETED = false;

    function writeThemeCookie(themeName, explicitFlag) {
      try {
        const maxAge = 60 * 60 * 24 * 365;
        const secureAttr = window.location.protocol === "https:" ? "; Secure" : "";
        document.cookie = `${THEME_COOKIE_NAME}=${encodeURIComponent(themeName)}; path=/; max-age=${maxAge}; SameSite=Lax${secureAttr}`;
        document.cookie = `${THEME_EXPLICIT_COOKIE}=${explicitFlag ? "1" : "0"}; path=/; max-age=${maxAge}; SameSite=Lax${secureAttr}`;
      } catch (_) {}
    }

    function hasExplicitOverride() {
      const params = new URLSearchParams(window.location.search);
      if (params.get("explicit") === "1") return true;
      try { return sessionStorage.getItem(THEME_EXPLICIT_KEY) === "1"; } catch (_) { return false; }
    }

    function setExplicitTheme(themeName) {
      const clean = themeName === "Light" ? "Light" : "Dark";
      try {
        localStorage.setItem(THEME_STORAGE_KEY, clean);
        sessionStorage.setItem(THEME_STORAGE_KEY, clean);
        sessionStorage.setItem(THEME_EXPLICIT_KEY, "1");
      } catch (_) {}
      writeThemeCookie(clean, true);
    }

    function detectBrowserTheme() {
      if (!window.matchMedia) return "Light";
      if (window.matchMedia("(prefers-color-scheme: dark)").matches) return "Dark";
      if (window.matchMedia("(prefers-color-scheme: light)").matches) return "Light";
      return "Light";
    }

    function applyThemeVisuals(themeName) {
      const isLight = themeName === "Light";
      document.body.classList.toggle("light-theme", isLight);
      const colorMeta = document.getElementById("themeColorMeta");
      if (colorMeta) colorMeta.setAttribute("content", isLight ? "#e5f2ff" : "#091d36");
      const screen = document.getElementById("openingVideoScreen");
      if (screen) {
        screen.classList.toggle("light-video-screen", isLight);
        screen.classList.toggle("dark-video-screen", !isLight);
      }
    }

    function resolveActiveTheme() {
      const params = new URLSearchParams(window.location.search);
      const urlTheme = params.get("theme");
      const isExplicitClick = params.get("explicit") === "1" && (urlTheme === "Light" || urlTheme === "Dark");
      if (isExplicitClick) {
        setExplicitTheme(urlTheme);
        return urlTheme;
      }
      try { localStorage.removeItem(THEME_EXPLICIT_KEY); sessionStorage.removeItem(THEME_EXPLICIT_KEY); } catch (_) {}
      document.cookie = `${THEME_EXPLICIT_COOKIE}=0; path=/; max-age=0; SameSite=Lax`;
      const browserTheme = detectBrowserTheme();
      writeThemeCookie(browserTheme, false);
      return browserTheme;
    }

    function isMobileDevice() {
      const ua = navigator.userAgent || "";
      const uaMobile = /Android|iPhone|iPod|iPad|Windows Phone|Mobile|BlackBerry|Opera Mini/i.test(ua);
      const narrow = window.matchMedia ? window.matchMedia("(max-width: 768px)").matches : (window.innerWidth || 0) <= 768;
      return Boolean(uaMobile || narrow || SERVER_IS_MOBILE);
    }

    function selectIntroVideoUrl(themeName) {
      const mode = isMobileDevice() ? "mobile" : "desktop";
      return (VIDEO_URLS[mode] && VIDEO_URLS[mode][themeName]) || VIDEO_URLS.desktop.Light;
    }

    function buildPageUrl(pageName, themeName, explicitFlag, navFlag) {
      const u = new URL(window.location.origin + "/");
      u.searchParams.set("page", pageName || "Home");
      u.searchParams.set("theme", themeName);
      u.searchParams.set("explicit", explicitFlag ? "1" : "0");
      if (navFlag) u.searchParams.set("nav", "1");
      return u.pathname + u.search;
    }

    function hideOpeningScreen() {
      if (INTRO_TIMER) { window.clearTimeout(INTRO_TIMER); INTRO_TIMER = null; }
      const screen = document.getElementById("openingVideoScreen");
      const vid = document.getElementById("openingVideo");
      if (vid) { try { vid.pause(); vid.removeAttribute("src"); vid.load(); } catch (_) {} }
      if (screen) { screen.classList.add("hidden"); screen.setAttribute("aria-hidden", "true"); }
    }

    function dismissIntroImmediately() {
      INTRO_COMPLETED = true;
      try { sessionStorage.setItem(INTRO_DONE_KEY, "1"); } catch (_) {}
      hideOpeningScreen();
    }

    let ACTIVE_THEME = resolveActiveTheme();
    applyThemeVisuals(ACTIVE_THEME);

    const URL_PARAMS = new URLSearchParams(window.location.search);
    const CURRENT_PAGE = URL_PARAMS.get("page") || "Home";
    const IS_NAV = URL_PARAMS.get("nav") === "1";
    const INTRO_DONE = (function () { try { return sessionStorage.getItem(INTRO_DONE_KEY) === "1"; } catch (_) { return false; } })();
    const SHOULD_SHOW_INTRO = !IS_NAV && !INTRO_DONE && CURRENT_PAGE === "Home";

    const EARLY_SCREEN = document.getElementById("openingVideoScreen");
    const EARLY_VIDEO = document.getElementById("openingVideo");
    if (SHOULD_SHOW_INTRO && EARLY_SCREEN && EARLY_VIDEO) {
      EARLY_VIDEO.muted = true;
      EARLY_VIDEO.playsInline = true;
      EARLY_VIDEO.preload = "auto";
      EARLY_VIDEO.src = selectIntroVideoUrl(ACTIVE_THEME);
      EARLY_SCREEN.classList.remove("hidden");
      EARLY_SCREEN.setAttribute("aria-hidden", "false");
    } else {
      hideOpeningScreen();
    }
  </script>

  <nav class="top-nav-bar" aria-label="Primary Navigation">
    <div class="nav-spacer"></div>
    <div class="page-tabs">
      {% for p in pages %}
        <a class="page-tab-link {{ 'active' if p == page else '' }}" href="/?page={{ p | urlencode }}&nav=1">{{ p }}</a>
      {% endfor %}
    </div>
    <div class="extreme-right-theme">
      <button type="button" class="theme-opposite-btn" onclick="toggleTheme()">Theme</button>
    </div>
  </nav>

  <div class="container">
    <header class="hero-header">
      <div class="logo-fixed-stage">
        <img src="{{ logo_url }}" alt="AAZ Logo" class="top-logo-img" decoding="async" />
      </div>
      {% if page == "Home" %}
        <h1 class="hero-title-line">{{ org_title_line_1 }}</h1>
        <h2 class="hero-title-line">{{ org_title_line_2 }}</h2>
        <p class="hero-reg">{{ org_reg }}</p>
        <p class="hero-loc">{{ org_loc }}</p>
      {% endif %}
    </header>

    {% if page == "Home" %}
      {% if events_js_items %}
      <div class="auto-scroll-wrapper" aria-label="Auto-scrolling gallery from ZIP archives">
        <div class="auto-scroll-track" style="--marquee-duration: {{ gallery_duration }}s;">
          {% for item in events_js_items + events_js_items %}
            <div class="scroll-slide-card">
              <img src="{{ item.uri }}" alt="" decoding="async" />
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
              <img src="{{ member.photo_url }}" alt="{{ member.name }}" decoding="async" />
            </div>
            <div class="committee-text">
              <span class="committee-role">{{ member.display_role }}</span>
              <h3 class="committee-name">{{ member.name }}</h3>
              {% if member.occupation %}<p class="committee-occupation">{{ member.occupation }}</p>{% endif %}
              {% if member.email %}<a class="committee-email" href="mailto:{{ member.email }}">{{ member.email }}</a>{% endif %}
            </div>
          </div>
        {% endfor %}
      </div>

      <h2 class="section-header">Special Advisors</h2>
      <div class="committee-stack">
        {% for advisor in special_advisors %}
          <div class="committee-row">
            <div class="committee-frame">
              <img src="{{ advisor.photo_url }}" alt="{{ advisor.name }}" decoding="async" />
            </div>
            <div class="committee-text">
              <h3 class="committee-name">{{ advisor.name }}</h3>
              {% if advisor.designation %}<p class="committee-occupation">{{ advisor.designation }}</p>{% endif %}
              {% if advisor.email %}<a class="committee-email" href="mailto:{{ advisor.email }}">{{ advisor.email }}</a>{% endif %}
            </div>
          </div>
        {% endfor %}
      </div>

      <h2 class="section-header">{{ president_message.heading }}</h2>
      <div class="president-card">
        <div class="president-portrait">
          <img src="{{ president_message.photo_url }}" alt="{{ president_message.lookup_name }}" decoding="async" />
        </div>
        <div class="president-body">
          {% for line in president_message.designations %}<p class="president-designation">{{ line }}</p>{% endfor %}
          <div class="president-message-text" style="margin-top: 14px;">
            {% for para in president_message.paragraphs %}<p>{{ para }}</p>{% endfor %}
          </div>
        </div>
      </div>

    {% elif page == "Notices" %}
      <h2 class="section-header">Notices</h2>
      {% if notices %}
        <div class="notices-page-list">
          {% for notice in notices %}
            <a class="notice-page-row" href="{{ notice.open_url }}" target="_blank" rel="noopener noreferrer">
              <span>{{ notice.label }}</span>
              <span class="notice-pdf-badge">[PDF]</span>
            </a>
          {% endfor %}
        </div>
      {% else %}
        <div class="notices-empty-box">No published notice PDFs found in <code>Notices/</code> yet.</div>
      {% endif %}

    {% elif page == "Alumni Corner" %}
      <h2 class="section-header">Join the alumni: India &amp; Abroad</h2>
      {% if distinguished_alumni %}
        <div class="committee-stack">
          {% for alum in distinguished_alumni %}
            <div class="committee-row">
              <div class="committee-frame">
                <img src="{{ alum.photo_url }}" alt="{{ alum.name }}" decoding="async" />
              </div>
              <div class="committee-text">
                <h3 class="committee-name">{{ alum.name }}</h3>
                {% if alum.designation %}<p class="committee-occupation">{{ alum.designation }}</p>{% endif %}
                {% if alum.email %}<a class="committee-email" href="mailto:{{ alum.email }}">{{ alum.email }}</a>{% endif %}
              </div>
            </div>
          {% endfor %}
        </div>
      {% else %}
        <p class="muted-copy">No alumni profiles found in <code>Images/Distinguised alumni/</code> yet.</p>
      {% endif %}

      <h2 class="section-header">Alumni Directory</h2>
      {% if alumni_directory %}
        <div class="notices-page-list">
          {% for doc in alumni_directory %}
            <a class="notice-page-row" href="{{ doc.open_url }}" target="_blank" rel="noopener noreferrer">
              <span>{{ doc.label }}</span>
              <span class="notice-pdf-badge">[PDF]</span>
            </a>
          {% endfor %}
        </div>
      {% else %}
        <p class="muted-copy">No alumni directory PDFs found in <code>Alumni details/</code> yet.</p>
      {% endif %}

    {% elif page == "Magazines & Gallery" %}
      <h2 class="section-header">Magazines</h2>
      {% if magazines %}
        <div class="magazine-grid">
          {% for mag in magazines %}
            <a class="magazine-open-link" href="{{ mag.open_url }}" target="_blank" rel="noopener noreferrer" data-pdf-url="{{ mag.open_url }}">
              <div class="magazine-first-page-box">
                <canvas class="pdf-first-page-canvas"></canvas>
                <span class="magazine-fallback-label">{{ mag.label }}</span>
              </div>
              <h3 class="pillar-heading" style="margin:4px 0 0 0;">{{ mag.label }}</h3>
            </a>
          {% endfor %}
        </div>
      {% else %}
        <p class="muted-copy">No magazine PDFs found in <code>Magazines/</code> yet.</p>
      {% endif %}

      <h2 class="section-header">Field &amp; Nature Frames</h2>
      {% if natures_bliss_items %}
        <div class="gallery-expand-grid">
          {% for item in natures_bliss_items %}
            <button type="button" class="gallery-expand-btn" onclick="openFullscreenImage('natures_bliss', {{ loop.index0 }})">
              <div class="gallery-expand-thumb">
                <img src="{{ item.uri }}" alt="{{ item.label }}" decoding="async" />
              </div>
              <span class="gallery-caption">{{ item.label }}</span>
            </button>
          {% endfor %}
        </div>
      {% endif %}

      <h2 class="section-header">Events</h2>
      {% if events_js_items %}
        <div class="gallery-expand-grid">
          {% for item in events_js_items %}
            <button type="button" class="gallery-expand-btn" onclick="openFullscreenImage('events', {{ loop.index0 }})">
              <div class="gallery-expand-thumb">
                <img src="{{ item.uri }}" alt="" decoding="async" />
              </div>
            </button>
          {% endfor %}
        </div>
      {% endif %}

      <h2 class="section-header">Verdant Legacy</h2>
      {% if plantation_js_items %}
        <div class="gallery-expand-grid">
          {% for item in plantation_js_items %}
            <button type="button" class="gallery-expand-btn" onclick="openFullscreenImage('plantation', {{ loop.index0 }})">
              <div class="gallery-expand-thumb">
                <img src="{{ item.uri }}" alt="" decoding="async" />
              </div>
            </button>
          {% endfor %}
        </div>
      {% endif %}
    {% endif %}
  </div>

  <div id="fullscreenModal" class="fullscreen-modal" onclick="closeFullscreenImage(event)">
    <button type="button" class="close-modal-btn" onclick="hideModal()">✕</button>
    <button type="button" class="modal-nav-btn prev" onclick="stepFullscreenImage(-1)">‹</button>
    <img id="fullscreenModalImg" src="" alt="Expanded view" decoding="async" />
    <div id="fullscreenModalCaption" class="fullscreen-caption"></div>
    <button type="button" class="modal-nav-btn next" onclick="stepFullscreenImage(1)">›</button>
  </div>

  {% if page == "Home" %}
  <section class="contact-us-band" aria-label="Contact Us">
    <div class="contact-us-inner">
      <h2 class="contact-us-title">Contact Us</h2>
      <div class="contact-columns">
        <div><span class="contact-col-label">{{ org_title_full }}</span><p class="muted-copy">{{ org_reg }}</p></div>
        <div><span class="contact-col-label">Address</span><p class="muted-copy">{{ contact.address }}</p></div>
        <div><span class="contact-col-label">Contact</span><p class="muted-copy">Email: <a class="committee-email" href="mailto:{{ contact.email }}">{{ contact.email }}</a></p></div>
      </div>
      <div class="social-links-row">
        <a class="social-link-btn" href="{{ contact.facebook_url }}" target="_blank" rel="noopener noreferrer"><span>Facebook</span></a>
        <a class="social-link-btn" href="{{ contact.youtube_url }}" target="_blank" rel="noopener noreferrer"><span>YouTube</span></a>
        <a class="social-link-btn" href="{{ contact.feedback_url }}" target="_blank" rel="noopener noreferrer"><span>✉️ Feedback Form</span></a>
      </div>
    </div>
  </section>
  {% endif %}

  <div class="site-footer-stack">
    <footer class="copyright-bar">&copy; AAZWBSU, Barasat, West Bengal</footer>
    <div class="developer-bar">
      <span>{{ developer.tagline }}</span>
      <strong>{{ developer.name }}</strong>
      <span>•</span>
      <a class="developer-credit-link" href="mailto:{{ developer.email }}">{{ developer.email }}</a>
    </div>
  </div>

  <script>
    const GALLERY_GROUPS = {
      events: {{ events_js_items | tojson }},
      plantation: {{ plantation_js_items | tojson }},
      natures_bliss: {{ natures_bliss_js_items | tojson }}
    };
    let ACTIVE_GALLERY_GROUP = null;
    let ACTIVE_GALLERY_INDEX = 0;

    function syncNavigationThemeLinks(activeTheme) {
      const explicit = hasExplicitOverride();
      document.querySelectorAll(".page-tab-link[href]").forEach(function (link) {
        try {
          const parsed = new URL(link.href, window.location.origin);
          const pageName = parsed.searchParams.get("page") || "Home";
          link.setAttribute("href", buildPageUrl(pageName, activeTheme, explicit, true));
        } catch (_) {}
      });
    }

    (function setupIntro() {
      syncNavigationThemeLinks(ACTIVE_THEME);
      if (!SHOULD_SHOW_INTRO) { hideOpeningScreen(); return; }
      const vid = document.getElementById("openingVideo");
      const done = function () {
        if (INTRO_COMPLETED) return;
        INTRO_COMPLETED = true;
        try { sessionStorage.setItem(INTRO_DONE_KEY, "1"); } catch (_) {}
        hideOpeningScreen();
      };
      INTRO_TIMER = window.setTimeout(done, INTRO_MAX_MS);
      if (vid) {
        vid.addEventListener("ended", done, { once: true });
        vid.addEventListener("error", done, { once: true });
        vid.play().catch(done);
      }
    })();

    if (window.matchMedia) {
      const mq = window.matchMedia("(prefers-color-scheme: dark)");
      const onChange = function () {
        if (hasExplicitOverride()) return;
        ACTIVE_THEME = detectBrowserTheme();
        applyThemeVisuals(ACTIVE_THEME);
        syncNavigationThemeLinks(ACTIVE_THEME);
        writeThemeCookie(ACTIVE_THEME, false);
      };
      if (mq.addEventListener) mq.addEventListener("change", onChange);
      else if (mq.addListener) mq.addListener(onChange);
    }

    function toggleTheme() {
      const next = document.body.classList.contains("light-theme") ? "Dark" : "Light";
      setExplicitTheme(next);
      ACTIVE_THEME = next;
      applyThemeVisuals(next);
      syncNavigationThemeLinks(next);
      try { sessionStorage.setItem(INTRO_DONE_KEY, "1"); } catch (_) {}
      const target = buildPageUrl(CURRENT_PAGE, next, true, true);
      window.location.href = "/set-theme?theme=" + encodeURIComponent(next) + "&redirect=" + encodeURIComponent(target);
    }

    window.addEventListener("DOMContentLoaded", function () {
      const links = Array.from(document.querySelectorAll(".magazine-open-link[data-pdf-url]"));
      if (!links.length || typeof pdfjsLib === "undefined") return;
      pdfjsLib.GlobalWorkerOptions.workerSrc = "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js";

      function renderCard(link) {
        if (link.dataset.rendered === "1") return;
        link.dataset.rendered = "1";
        const pdfUrl = link.getAttribute("data-pdf-url");
        const canvas = link.querySelector(".pdf-first-page-canvas");
        const fallback = link.querySelector(".magazine-fallback-label");
        if (!pdfUrl || !canvas) return;

        pdfjsLib.getDocument({ url: pdfUrl, disableAutoFetch: true, disableStream: true }).promise
          .then(function (pdfDoc) { return pdfDoc.getPage(1); })
          .then(function (page) {
            const box = canvas.parentElement;
            const targetWidth = Math.min((box ? box.clientWidth : 300) || 300, 360);
            const vp = page.getViewport({ scale: 1 });
            const scale = targetWidth / vp.width;
            const scaled = page.getViewport({ scale: scale });
            canvas.width = scaled.width;
            canvas.height = scaled.height;
            return page.render({ canvasContext: canvas.getContext("2d"), viewport: scaled }).promise;
          })
          .then(function () { if (fallback) fallback.style.display = "none"; })
          .catch(function () { canvas.style.display = "none"; if (fallback) fallback.style.display = "block"; });
      }

      if ("IntersectionObserver" in window) {
        const io = new IntersectionObserver(function (entries) {
          entries.forEach(function (entry) {
            if (entry.isIntersecting) { renderCard(entry.target); io.unobserve(entry.target); }
          });
        }, { rootMargin: "200px" });
        links.forEach(function (l) { io.observe(l); });
      } else {
        links.forEach(renderCard);
      }
    });

    function renderFullscreenItem() {
      const items = GALLERY_GROUPS[ACTIVE_GALLERY_GROUP] || [];
      if (!items.length) return;
      ACTIVE_GALLERY_INDEX = ((ACTIVE_GALLERY_INDEX % items.length) + items.length) % items.length;
      const item = items[ACTIVE_GALLERY_INDEX];
      const img = document.getElementById("fullscreenModalImg");
      const cap = document.getElementById("fullscreenModalCaption");
      img.src = item.uri;
      if (cap) {
        cap.textContent = item.label ? `${item.label} (${ACTIVE_GALLERY_INDEX + 1} / ${items.length})` : `${ACTIVE_GALLERY_INDEX + 1} / ${items.length}`;
      }
    }

    function openFullscreenImage(groupName, index) {
      if (!(GALLERY_GROUPS[groupName] || []).length) return;
      ACTIVE_GALLERY_GROUP = groupName;
      ACTIVE_GALLERY_INDEX = Number(index) || 0;
      renderFullscreenItem();
      document.getElementById("fullscreenModal").classList.add("open");
    }

    function stepFullscreenImage(delta) { ACTIVE_GALLERY_INDEX += delta; renderFullscreenItem(); }
    function hideModal() {
      document.getElementById("fullscreenModal").classList.remove("open");
      document.getElementById("fullscreenModalImg").src = "";
      ACTIVE_GALLERY_GROUP = null;
    }
    function closeFullscreenImage(event) { if (event.target && event.target.id === "fullscreenModal") hideModal(); }
    document.addEventListener("keydown", function (e) {
      const modal = document.getElementById("fullscreenModal");
      if (!modal || !modal.classList.contains("open")) return;
      if (e.key === "Escape") hideModal();
      else if (e.key === "ArrowLeft") stepFullscreenImage(-1);
      else if (e.key === "ArrowRight") stepFullscreenImage(1);
    });
  </script>
</body>
</html>
"""


@app.route("/media/logo")
def media_logo():
    logo_path = IMAGES_DIR / "Logo transparent.png"
    raw_url = f"{GITHUB_RAW_BASE}/Images/{urllib.parse.quote('Logo transparent.png', safe='')}"
    data, mime = _fetch_bytes(logo_path, raw_url)
    if not data:
        return Response("Logo unavailable", status=404)
    return _cache_binary_response(data, mime or "image/png")


@app.route("/media/president")
def media_president():
    local_path = BOD_IMAGES_DIR / PRESIDENT_PORTRAIT_FILENAME
    raw_url = f"{GITHUB_RAW_BASE}/Images/BOD/{urllib.parse.quote(PRESIDENT_PORTRAIT_FILENAME, safe='')}"
    data, mime = _fetch_bytes(local_path, raw_url)
    if not data:
        return Response("Portrait unavailable", status=404)
    return _cache_binary_response(data, mime or "image/jpeg")


@app.route("/media/folder/<folder_key>/<path:filename>")
def media_folder(folder_key: str, filename: str):
    if folder_key not in FOLDER_MAP:
        return Response("Not found", status=404)
    folder_name, local_dir = FOLDER_MAP[folder_key]
    safe_name = Path(urllib.parse.unquote(filename)).name
    local_path = local_dir / safe_name
    raw_url = (
        f"{GITHUB_RAW_BASE}/Images/"
        f"{urllib.parse.quote(folder_name, safe='')}/"
        f"{urllib.parse.quote(safe_name, safe='')}"
    )
    data, mime = _fetch_bytes(local_path, raw_url)
    if not data:
        return Response("Image not found", status=404)
    return _cache_binary_response(data, mime or "image/jpeg")


@app.route("/media/zip/<kind>/<int:idx>")
def media_zip(kind: str, idx: int):
    entries = (
        _get_zip_entries("events", ZIP_FILENAMES)
        if kind == "events"
        else _get_zip_entries("plantation", [PLANTATION_ZIP_FILENAME])
        if kind == "plantation"
        else []
    )
    if idx < 0 or idx >= len(entries):
        return Response("Not found", status=404)
    item = entries[idx]
    return _cache_binary_response(item["data"], str(item["mime"]))


@app.route("/set-theme")
def set_theme():
    theme = request.args.get("theme", "Light")
    if theme not in ("Light", "Dark"):
        theme = "Light"
    target = request.args.get("redirect", f"/?page=Home&theme={theme}&explicit=1&nav=1")
    if not target.startswith("/"):
        target = "/"
    resp = make_response(redirect(target, code=302))
    max_age = 60 * 60 * 24 * 365
    is_secure = request.is_secure or request.headers.get("X-Forwarded-Proto", "").lower() == "https"
    resp.set_cookie("aaz_wbsu_theme", theme, max_age=max_age, path="/", samesite="Lax", secure=is_secure)
    resp.set_cookie("aaz_wbsu_theme_explicit", "1", max_age=max_age, path="/", samesite="Lax", secure=is_secure)
    return resp


@app.route("/")
@app.route("/api/index")
def home():
    page = request.args.get("page", "Home")
    if page not in PAGES:
        page = "Home"

    cookie_theme = request.cookies.get("aaz_wbsu_theme")
    query_theme = request.args.get("theme")
    query_explicit = request.args.get("explicit") == "1"
    hint_theme = (request.headers.get("Sec-CH-Prefers-Color-Scheme") or "").strip().lower()

    if query_explicit and query_theme in ("Light", "Dark"):
        theme, theme_explicit = query_theme, True
    elif hint_theme in ("light", "dark"):
        theme, theme_explicit = ("Light" if hint_theme == "light" else "Dark"), False
    elif query_theme in ("Light", "Dark"):
        theme, theme_explicit = query_theme, False
    elif cookie_theme in ("Light", "Dark"):
        theme, theme_explicit = cookie_theme, False
    else:
        theme, theme_explicit = "Light", False

    is_mobile_ua = _is_mobile_user_agent(request.headers.get("User-Agent", ""))
    logo_url = "/media/logo"

    dark_video_url = f"{GITHUB_RAW_BASE}/Videos/Dark_theme.mp4"
    light_video_url = f"{GITHUB_RAW_BASE}/Videos/Light_theme.mp4"
    dark_mobile_video_url = f"{GITHUB_RAW_BASE}/Videos/Dark_theme_mob.mp4"
    light_mobile_video_url = f"{GITHUB_RAW_BASE}/Videos/Light_theme_mob.mp4"

    events_entries = _get_zip_entries("events", ZIP_FILENAMES)
    plantation_entries = _get_zip_entries("plantation", [PLANTATION_ZIP_FILENAME])
    natures_bliss_items = get_natures_bliss_items()

    events_js_items = [{"uri": e["url"], "label": ""} for e in events_entries]
    plantation_js_items = [{"uri": e["url"], "label": ""} for e in plantation_entries]
    natures_bliss_js_items = [{"uri": item["uri"], "label": item["label"]} for item in natures_bliss_items]
    gallery_duration = max(len(events_js_items) * 3.5, 18.0)

    published_notices = get_published_notices()
    notice_rows = [{"filename": n["filename"], "label": n["label"], "open_url": f"/view-notice/{i}"} for i, n in enumerate(published_notices)]

    bod_meta = _list_folder_meta("bod")
    enriched_committee = []
    for idx, member in enumerate(COMMITTEE_MEMBERS):
        fallback_url = events_js_items[idx % len(events_js_items)]["uri"] if events_js_items else logo_url
        matched = _match_bod_member(member["name"], bod_meta, fallback_url)
        enriched_committee.append({
            **member,
            "photo_url": matched["photo_url"],
            "display_role": _normalize_role_spelling(matched["post"] or member["role"]),
            "occupation": matched["occupation"],
            "email": matched["email"],
        })

    president_photo_url = "/media/president"
    if enriched_committee:
        enriched_committee[0]["photo_url"] = president_photo_url
        enriched_committee[0]["occupation"] = enriched_committee[0]["occupation"] or "Associate Professor, Head, Dept of Zoology, WBSU"
        enriched_committee[0]["email"] = enriched_committee[0]["email"] or "shamee1405@gmail.com"
    enriched_president_message = {**PRESIDENT_MESSAGE, "photo_url": president_photo_url}

    advisor_meta = _list_folder_meta("advisors")
    enriched_advisors = [
        _match_advisor_member(advisor, advisor_meta, events_js_items[i % len(events_js_items)]["uri"] if events_js_items else logo_url)
        for i, advisor in enumerate(SPECIAL_ADVISORS)
    ]

    distinguished_alumni = get_distinguished_alumni()
    alumni_directory_rows = [{"filename": d["filename"], "label": d["label"], "open_url": f"/view-alumni-detail/{i}"} for i, d in enumerate(get_alumni_directory_pdfs())]
    magazine_rows = [{"filename": m["filename"], "label": m["label"], "open_url": f"/view-magazine/{i}"} for i, m in enumerate(get_published_magazines())]

    html = render_template_string(
        HTML_TEMPLATE,
        page=page,
        pages=PAGES,
        theme=theme,
        is_mobile_ua=is_mobile_ua,
        logo_url=logo_url,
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
        gallery_duration=gallery_duration,
        natures_bliss_items=natures_bliss_items,
        events_js_items=events_js_items,
        plantation_js_items=plantation_js_items,
        natures_bliss_js_items=natures_bliss_js_items,
        committee=enriched_committee,
        special_advisors=enriched_advisors,
        president_message=enriched_president_message,
        distinguished_alumni=distinguished_alumni,
        alumni_directory=alumni_directory_rows,
        magazines=magazine_rows,
        contact=CONTACT_INFO,
        developer=DEVELOPER_INFO,
    )

    resp = make_response(html)
    resp.headers["Accept-CH"] = "Sec-CH-Prefers-Color-Scheme"
    resp.headers["Cache-Control"] = "public, max-age=60, stale-while-revalidate=300" if not theme_explicit else "private, no-cache"
    if theme_explicit:
        max_age = 60 * 60 * 24 * 365
        is_secure = request.is_secure or request.headers.get("X-Forwarded-Proto", "").lower() == "https"
        resp.set_cookie("aaz_wbsu_theme", theme, max_age=max_age, path="/", samesite="Lax", secure=is_secure)
        resp.set_cookie("aaz_wbsu_theme_explicit", "1", max_age=max_age, path="/", samesite="Lax", secure=is_secure)
    return resp


def _serve_pdf_response(item: dict[str, str], local_dir: Path):
    pdf_bytes, _ = _fetch_bytes(local_dir / item["filename"], item["raw_url"], timeout=12)
    if not pdf_bytes:
        return redirect(item["raw_url"], code=302)
    return Response(
        pdf_bytes,
        status=200,
        headers={
            "Content-Type": "application/pdf",
            "Content-Disposition": f'inline; filename="{item["ascii_name"]}"',
            "Cache-Control": "public, max-age=86400, stale-while-revalidate=604800",
            "X-Content-Type-Options": "nosniff",
        },
    )


@app.route("/view-notice/<int:notice_idx>")
def view_notice_inline(notice_idx: int):
    items = get_published_notices()
    if notice_idx < 0 or notice_idx >= len(items):
        return Response("Notice not found", status=404)
    return _serve_pdf_response(items[notice_idx], NOTICES_DIR)


@app.route("/view-alumni-detail/<int:doc_idx>")
def view_alumni_detail_inline(doc_idx: int):
    items = get_alumni_directory_pdfs()
    if doc_idx < 0 or doc_idx >= len(items):
        return Response("Directory PDF not found", status=404)
    return _serve_pdf_response(items[doc_idx], ALUMNI_DETAILS_DIR)


@app.route("/view-magazine/<int:mag_idx>")
def view_magazine_inline(mag_idx: int):
    items = get_published_magazines()
    if mag_idx < 0 or mag_idx >= len(items):
        return Response("Magazine not found", status=404)
    return _serve_pdf_response(items[mag_idx], MAGAZINES_DIR)


@app.route("/magazine/<filename>")
def open_magazine(filename):
    target = MAGAZINES_DIR / Path(filename).name
    if not target.exists():
        return Response("Magazine not found", status=404)
    return send_file(target, mimetype="application/pdf", as_attachment=False)


@app.route("/video/<filename>")
def serve_video(filename):
    safe_name = Path(filename).name
    target = VIDEOS_DIR / safe_name
    if target.exists():
        return send_file(target, mimetype="video/mp4", as_attachment=False)
    return redirect(f"{GITHUB_RAW_BASE}/Videos/{urllib.parse.quote(safe_name, safe='')}", code=302)


@app.route("/pdf/<filename>")
def download_pdf(filename):
    target = PDF_DIR / Path(filename).name
    if not target.exists():
        return Response("PDF not found", status=404)
    return send_file(target, mimetype="application/pdf", as_attachment=True, download_name=target.name)


if __name__ == "__main__":
    app.run(debug=True)
