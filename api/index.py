import base64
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
        "Stay Happy and Blessed,",
    ],
}

ALUMNI_DIRECTORY_ITEMS = [
    {
        "filename": "MSC_student_directory.pdf",
        "label": "M.Sc. Student Directory",
    },
    {
        "filename": "Phd_scholar_directory.pdf",
        "label": "Ph.D. Scholar Directory",
    },
]

# Seeded notice list; any additional PDFs uploaded into `Notices/` are also picked up automatically.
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
}

DEVELOPER_INFO = {
    "tagline": "Crafted & Maintained by",
    "name": "SRISTI SARKAR",
    "email": "emailsristisarkar@gmail.com",
}

_GALLERY_CACHE: list[tuple[str, str]] | None = None
_PLANTATION_CACHE: list[tuple[str, str]] | None = None
_LOGO_CACHE: str | None = None
_PRESIDENT_PORTRAIT_CACHE: str | None = None
_FOLDER_IMAGES_CACHE: dict[str, list[tuple[str, str]]] = {}
_MAGAZINES_CACHE: list[dict[str, str]] | None = None
_ALUMNI_DETAILS_CACHE: list[dict[str, str]] | None = None


def _normalize_role_spelling(role: str) -> str:
    return re.sub(r"\bhonarable\b", "Honorable", role, flags=re.IGNORECASE)


def _normalize_person_key(text: str) -> str:
    cleaned = re.sub(r"\b(dr|prof|mr|mrs|ms|smt|sri|shri)\b\.?", " ", text.lower())
    cleaned = re.sub(r"[^a-z0-9]+", " ", cleaned).strip()
    return cleaned


def _parse_bod_filename_metadata(stem: str) -> dict[str, str]:
    """
    Parse BOD filenames formatted as:
      "Name_Post_EmailID_Current occupation"
    """
    parts = [p.strip() for p in stem.split("_")]
    name_clean = re.sub(r"\s+", " ", (parts[0] if len(parts) >= 1 else stem).replace("-", " ")).strip()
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

    return {
        "name": name_clean,
        "post": post_clean,
        "email": email_clean,
        "occupation": occupation_clean,
    }


def _parse_advisor_filename_metadata(stem: str) -> dict[str, str]:
    """
    Parse filenames formatted as:
      "Name_Designation_Email ID"
    """
    parts = [p.strip() for p in stem.split("_")]
    name_clean = re.sub(r"\s+", " ", (parts[0] if len(parts) >= 1 else stem).replace("-", " ")).strip()
    designation_clean = re.sub(r"\s+", " ", (parts[1] if len(parts) >= 2 else "").replace("-", " ")).strip()
    email_clean = ""

    if len(parts) >= 3:
        tail = " ".join(parts[2:]).strip()
        if "@" in tail:
            email_clean = re.sub(r"\s+", "", tail)
        elif not designation_clean:
            designation_clean = tail

    return {
        "name": name_clean,
        "designation": designation_clean,
        "email": email_clean,
    }


def _list_folder_images(folder_name: str, local_dir: Path) -> list[tuple[str, str]]:
    cache_key = folder_name
    if cache_key in _FOLDER_IMAGES_CACHE:
        return _FOLDER_IMAGES_CACHE[cache_key]

    results: list[tuple[str, str]] = []

    if local_dir.exists() and local_dir.is_dir():
        for p in sorted(local_dir.iterdir(), key=lambda item: item.name.lower()):
            if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS:
                mime_type, _ = mimetypes.guess_type(p.name)
                if not mime_type:
                    mime_type = "image/jpeg"
                try:
                    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
                    results.append((p.name, f"data:{mime_type};base64,{b64}"))
                except Exception:
                    continue

    if not results:
        encoded_folder = urllib.parse.quote(folder_name, safe="")
        api_url = f"{GITHUB_API_CONTENTS_BASE}/Images/{encoded_folder}"
        try:
            req = urllib.request.Request(
                api_url,
                headers={
                    "User-Agent": "Mozilla/5.0",
                    "Accept": "application/vnd.github+json",
                },
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                entries = json.loads(resp.read().decode("utf-8"))
                if isinstance(entries, list):
                    for entry in sorted(entries, key=lambda e: str(e.get("name", "")).lower()):
                        if entry.get("type") != "file":
                            continue
                        fname = str(entry.get("name", "")).strip()
                        if not fname:
                            continue
                        ext = Path(fname).suffix.lower()
                        raw_url = entry.get("download_url") or (
                            f"{GITHUB_RAW_BASE}/Images/{encoded_folder}/{urllib.parse.quote(fname, safe='')}"
                        )
                        if ext in IMAGE_EXTENSIONS or raw_url:
                            results.append((fname, raw_url))
        except Exception:
            pass

    if results:
        _FOLDER_IMAGES_CACHE[cache_key] = results
    return results


def _match_bod_member(
    person_name: str,
    folder_images: list[tuple[str, str]],
    fallback_uri: str,
) -> dict[str, str]:
    target_key = _normalize_person_key(person_name)
    target_tokens = set(target_key.split())

    best_uri = fallback_uri
    best_meta = {"name": person_name, "post": "", "email": "", "occupation": ""}
    best_score = 0

    for fname, uri in folder_images:
        stem = Path(fname).stem
        meta = _parse_bod_filename_metadata(stem)
        cand_key = _normalize_person_key(meta["name"])
        cand_tokens = set(cand_key.split())

        if not cand_key:
            continue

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
            best_uri = uri
            best_meta = meta

    return {
        "photo_uri": best_uri,
        "post": best_meta["post"],
        "email": best_meta["email"],
        "occupation": best_meta["occupation"],
    }


def _match_advisor_member(
    advisor: dict[str, str],
    folder_images: list[tuple[str, str]],
    fallback_uri: str,
) -> dict[str, str]:
    person_name = advisor["name"]
    target_key = _normalize_person_key(person_name)
    target_tokens = set(target_key.split())

    best_uri = fallback_uri
    best_meta = {
        "name": person_name,
        "designation": advisor.get("designation", ""),
        "email": advisor.get("email", ""),
    }
    best_score = 0

    for fname, uri in folder_images:
        stem = Path(fname).stem
        meta = _parse_advisor_filename_metadata(stem)
        cand_key = _normalize_person_key(meta["name"])
        cand_tokens = set(cand_key.split())

        if not cand_key:
            continue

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
            best_uri = uri
            best_meta = meta

    return {
        "photo_uri": best_uri,
        "name": best_meta["name"] or person_name,
        "designation": best_meta["designation"] or advisor.get("designation", ""),
        "email": best_meta["email"] or advisor.get("email", ""),
    }


def get_distinguished_alumni() -> list[dict[str, str]]:
    folder_images = _list_folder_images("Distinguised alumni", DISTINGUISHED_ALUMNI_IMAGES_DIR)
    items: list[dict[str, str]] = []
    for fname, uri in folder_images:
        stem = Path(fname).stem
        meta = _parse_advisor_filename_metadata(stem)
        display_name = (meta["name"] or stem).rstrip(" ,-_").strip()
        designation = (meta["designation"] or "").rstrip(" ,-_").strip()
        items.append(
            {
                "name": display_name or fname,
                "designation": designation,
                "email": meta["email"],
                "photo_uri": uri,
            }
        )
    return items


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
        cleaned = f"{cleaned or 'document'}.pdf"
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


def get_alumni_directory_pdfs() -> list[dict[str, str]]:
    global _ALUMNI_DETAILS_CACHE
    if _ALUMNI_DETAILS_CACHE is not None:
        return _ALUMNI_DETAILS_CACHE

    discovered: list[dict[str, str]] = []
    seen_filenames: set[str] = set()

    if ALUMNI_DETAILS_DIR.exists() and ALUMNI_DETAILS_DIR.is_dir():
        for pdf_path in sorted(ALUMNI_DETAILS_DIR.glob("*.pdf"), key=lambda p: p.name.lower()):
            fname = pdf_path.name
            if fname in seen_filenames:
                continue
            seen_filenames.add(fname)
            discovered.append(
                {
                    "filename": fname,
                    "ascii_name": _sanitize_ascii_filename(fname),
                    "label": pdf_path.stem.replace("_", " "),
                    "raw_url": f"{GITHUB_RAW_BASE}/Alumni%20details/{urllib.parse.quote(fname)}",
                }
            )

    for item in ALUMNI_DIRECTORY_ITEMS:
        fname = item["filename"]
        if fname in seen_filenames:
            continue
        seen_filenames.add(fname)
        discovered.append(
            {
                "filename": fname,
                "ascii_name": _sanitize_ascii_filename(fname),
                "label": item["label"],
                "raw_url": f"{GITHUB_RAW_BASE}/Alumni%20details/{urllib.parse.quote(fname)}",
            }
        )

    if not discovered:
        api_url = f"{GITHUB_API_CONTENTS_BASE}/Alumni%20details"
        try:
            req = urllib.request.Request(api_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=12) as resp:
                entries = json.loads(resp.read().decode("utf-8"))
                if isinstance(entries, list):
                    for entry in sorted(entries, key=lambda e: str(e.get("name", "")).lower()):
                        fname = entry.get("name", "")
                        if entry.get("type") == "file" and fname.lower().endswith(".pdf"):
                            if fname in seen_filenames:
                                continue
                            seen_filenames.add(fname)
                            raw_url = entry.get("download_url") or (
                                f"{GITHUB_RAW_BASE}/Alumni%20details/{urllib.parse.quote(fname)}"
                            )
                            discovered.append(
                                {
                                    "filename": fname,
                                    "ascii_name": _sanitize_ascii_filename(fname),
                                    "label": Path(fname).stem.replace("_", " "),
                                    "raw_url": raw_url,
                                }
                            )
        except Exception:
            pass

    if discovered:
        _ALUMNI_DETAILS_CACHE = discovered
    return discovered


def get_published_magazines() -> list[dict[str, str]]:
    global _MAGAZINES_CACHE
    if _MAGAZINES_CACHE is not None:
        return _MAGAZINES_CACHE

    discovered: list[dict[str, str]] = []
    seen_filenames: set[str] = set()

    if MAGAZINES_DIR.exists() and MAGAZINES_DIR.is_dir():
        for pdf_path in sorted(MAGAZINES_DIR.glob("*.pdf"), key=lambda p: p.name.lower()):
            fname = pdf_path.name
            if fname in seen_filenames:
                continue
            seen_filenames.add(fname)
            discovered.append(
                {
                    "filename": fname,
                    "ascii_name": _sanitize_ascii_filename(fname),
                    "label": pdf_path.stem,
                    "raw_url": f"{GITHUB_RAW_BASE}/Magazines/{urllib.parse.quote(fname)}",
                }
            )

    if not discovered:
        api_url = f"{GITHUB_API_CONTENTS_BASE}/Magazines"
        try:
            req = urllib.request.Request(api_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=12) as resp:
                entries = json.loads(resp.read().decode("utf-8"))
                if isinstance(entries, list):
                    for entry in sorted(entries, key=lambda e: str(e.get("name", "")).lower()):
                        fname = entry.get("name", "")
                        if entry.get("type") == "file" and fname.lower().endswith(".pdf"):
                            if fname in seen_filenames:
                                continue
                            seen_filenames.add(fname)
                            raw_url = entry.get("download_url") or (
                                f"{GITHUB_RAW_BASE}/Magazines/{urllib.parse.quote(fname)}"
                            )
                            discovered.append(
                                {
                                    "filename": fname,
                                    "ascii_name": _sanitize_ascii_filename(fname),
                                    "label": Path(fname).stem,
                                    "raw_url": raw_url,
                                }
                            )
        except Exception:
            pass

    if discovered:
        _MAGAZINES_CACHE = discovered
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


def get_president_portrait_uri(fallback_uri: str) -> str:
    global _PRESIDENT_PORTRAIT_CACHE
    if _PRESIDENT_PORTRAIT_CACHE is None:
        local_path = BOD_IMAGES_DIR / PRESIDENT_PORTRAIT_FILENAME
        raw_url = f"{GITHUB_RAW_BASE}/Images/BOD/{urllib.parse.quote(PRESIDENT_PORTRAIT_FILENAME)}"
        data = _fetch_bytes(local_path, raw_url)
        if data:
            mime_type, _ = mimetypes.guess_type(PRESIDENT_PORTRAIT_FILENAME)
            if not mime_type:
                mime_type = "image/jpeg"
            b64 = base64.b64encode(data).decode("ascii")
            _PRESIDENT_PORTRAIT_CACHE = f"data:{mime_type};base64,{b64}"
        else:
            _PRESIDENT_PORTRAIT_CACHE = fallback_uri or raw_url
    return _PRESIDENT_PORTRAIT_CACHE


def load_zip_items(zip_filenames: list[str], seconds_per_image: float = 4.0) -> tuple[list[tuple[str, str]], float]:
    items: list[tuple[str, str]] = []
    for zname in zip_filenames:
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

    duration = max(len(items) * seconds_per_image, 16.0)
    return items, duration


def load_zip_gallery_items(seconds_per_image: float = 4.0) -> tuple[list[tuple[str, str]], float]:
    global _GALLERY_CACHE
    if _GALLERY_CACHE is None:
        _GALLERY_CACHE, _ = load_zip_items(ZIP_FILENAMES, seconds_per_image=seconds_per_image)

    duration = max(len(_GALLERY_CACHE) * seconds_per_image, 16.0)
    return _GALLERY_CACHE, duration


def load_plantation_items() -> list[tuple[str, str]]:
    global _PLANTATION_CACHE
    if _PLANTATION_CACHE is None:
        _PLANTATION_CACHE, _ = load_zip_items([PLANTATION_ZIP_FILENAME], seconds_per_image=4.0)
    return _PLANTATION_CACHE


def get_natures_bliss_items() -> list[dict[str, str]]:
    folder_images = _list_folder_images("Photo Gallery", PHOTO_GALLERY_DIR)
    items: list[dict[str, str]] = []
    for fname, uri in folder_images:
        label = re.sub(r"\s+", " ", Path(fname).stem.replace("_", " ").replace("-", " ")).strip() or fname
        items.append({"uri": uri, "filename": fname, "label": label})
    return items


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta id="viewportMeta" name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <meta id="themeColorMeta" name="theme-color" content="{{ '#e5f2ff' if theme == 'Light' else '#091d36' }}" />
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
      --bottom-bar-text: #eaf5ff;
      --dev-bar-bg: #000307;
      --dev-bar-text: #d6ecff;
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
      --bottom-bar-bg: #3b699c;
      --bottom-bar-text: #f4faff;
      --dev-bar-bg: #2c5582;
      --dev-bar-text: #e6f3ff;
      --dark-video-screen-bg: radial-gradient(circle at 50% 45%, #0D3682 0%, #0A2D6E 58%, #072357 100%);
      --light-video-screen-bg: radial-gradient(circle at 50% 45%, #BFE4FB 0%, #A6D5F6 58%, #9BCBF0 100%);
      --loader-bg: radial-gradient(circle at 50% 45%, #BFE4FB 0%, #A6D5F6 58%, #9BCBF0 100%);
      --logo-filter: drop-shadow(0 4px 12px rgba(6, 37, 71, 0.35)) contrast(1.08);
      --scrollbar-track: #d9ecff;
      --scrollbar-thumb: #d62828;
      --scrollbar-thumb-hover: #b81d1d;
    }

    * { box-sizing: border-box; }

    html {
      min-height: 100%;
      scrollbar-width: thin;
      scrollbar-color: var(--scrollbar-thumb) var(--scrollbar-track);
    }

    html::-webkit-scrollbar { width: 12px; }
    html::-webkit-scrollbar-track { background: var(--scrollbar-track); }
    html::-webkit-scrollbar-thumb {
      background: var(--scrollbar-thumb);
      border-radius: 999px;
      border: 2px solid var(--scrollbar-track);
    }
    html::-webkit-scrollbar-thumb:hover { background: var(--scrollbar-thumb-hover); }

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
      transition: background 0.25s ease, color 0.25s ease;
    }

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
      display: none !important;
      visibility: hidden !important;
      opacity: 0;
      pointer-events: none !important;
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

    .nav-spacer { flex: 1; }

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

    .page-tab-link:hover { color: var(--heading-color); }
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
      flex: 1 0 auto;
      width: 100%;
      max-width: 1120px;
      margin: 0 auto;
      padding: 44px 22px 48px 22px;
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

    .section-header:first-child { margin-top: 24px; }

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

    .auto-scroll-wrapper:hover .auto-scroll-track { animation-play-state: paused; }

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

    .notices-page-list {
      max-width: 820px;
      margin: 0 auto 64px auto;
      display: flex;
      flex-direction: column;
      gap: 14px;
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

    .notice-page-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 14px 20px;
      border-radius: 12px;
      border: 1px solid var(--nav-border);
      background: var(--accent-soft);
      text-decoration: none;
      color: var(--text-main);
      font-weight: 600;
      font-size: 1.02rem;
      transition: color 0.2s ease, transform 0.15s ease;
    }

    .notice-page-row:hover {
      color: var(--heading-color);
      transform: translateY(-2px);
    }

    .notice-pdf-badge {
      margin-left: 10px;
      font-size: 0.78rem;
      font-family: "Cinzel", Georgia, serif;
      color: var(--subheading-color);
    }

    .committee-stack {
      max-width: 800px;
      margin: 0 auto 72px auto;
      display: flex;
      flex-direction: column;
      gap: 28px;
    }

    .committee-row {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 24px;
      padding: 18px 20px;
      border-radius: 14px;
      border: 1px solid var(--nav-border);
      background: var(--accent-soft);
      text-align: left;
    }

    .committee-media {
      flex: 0 0 116px;
      display: flex;
      flex-direction: column;
      align-items: center;
    }

    .committee-frame {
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
      display: flex;
      flex-direction: column;
      justify-content: center;
      gap: 4px;
    }

    .committee-role {
      font-family: "Cinzel", Georgia, serif;
      color: var(--subheading-color);
      font-size: 0.88rem;
      font-weight: 700;
      letter-spacing: 0.05em;
      text-transform: uppercase;
      display: block;
    }

    .committee-name {
      font-family: "Cormorant Garamond", Georgia, serif;
      color: var(--heading-color);
      font-size: 1.48rem;
      font-weight: 700;
      margin: 0;
    }

    .committee-occupation {
      color: var(--text-main);
      font-size: 0.96rem;
      font-weight: 500;
      margin: 0;
    }

    .committee-email {
      color: var(--accent);
      font-size: 0.9rem;
      font-weight: 600;
      text-decoration: none;
      word-break: break-word;
    }

    .committee-email:hover { text-decoration: underline; }

    .president-card {
      max-width: 920px;
      margin: 0 auto 72px auto;
      padding: 28px 26px;
      border-radius: 16px;
      border: 1px solid var(--nav-border);
      background: var(--accent-soft);
      display: flex;
      align-items: flex-start;
      gap: 28px;
      text-align: left;
    }

    .president-portrait {
      flex: 0 0 144px;
      width: 144px;
      height: 144px;
      border-radius: 14px;
      overflow: hidden;
      border: 2px solid var(--subheading-color);
      background: var(--accent-soft);
    }

    .president-portrait img {
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }

    .president-body { flex: 1; text-align: left; }

    .president-designation {
      font-family: "Cormorant Garamond", Georgia, serif;
      color: var(--subheading-color);
      font-size: 1.18rem;
      font-weight: 700;
      font-style: italic;
      margin: 0 0 4px 0;
    }

    .president-message-text p {
      margin: 0 0 14px 0;
      color: var(--text-main);
      font-size: 0.98rem;
      line-height: 1.8;
    }

    .president-message-text p:last-child { margin-bottom: 0; }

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
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 10px;
      border-radius: 10px;
      transition: transform 0.2s ease;
    }

    .gallery-expand-btn:hover { transform: scale(1.03); }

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

    .gallery-caption {
      font-size: 0.9rem;
      font-weight: 600;
      color: var(--text-main);
      word-break: break-word;
      text-align: center;
    }

    .fullscreen-modal {
      display: none;
      position: fixed;
      inset: 0;
      z-index: 15000;
      background: rgba(0, 0, 0, 0.92);
      align-items: center;
      justify-content: center;
      flex-direction: column;
      gap: 14px;
      padding: 24px 76px;
    }

    .fullscreen-modal.open { display: flex; }

    .fullscreen-modal img {
      max-width: 90vw;
      max-height: 82vh;
      object-fit: contain;
      border-radius: 8px;
      user-select: none;
      -webkit-user-drag: none;
    }

    .fullscreen-caption {
      color: #eef6ff;
      font-size: 0.98rem;
      font-weight: 600;
      text-align: center;
      max-width: 85vw;
    }

    .modal-nav-btn {
      position: fixed;
      top: 50%;
      transform: translateY(-50%);
      background: rgba(255, 255, 255, 0.16);
      color: #ffffff;
      border: 1px solid rgba(255, 255, 255, 0.35);
      border-radius: 10px;
      width: 48px;
      height: 58px;
      font-size: 1.7rem;
      font-weight: 700;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      transition: background 0.18s ease;
    }

    .modal-nav-btn:hover { background: rgba(255, 255, 255, 0.28); }
    .modal-nav-btn.prev { left: 18px; }
    .modal-nav-btn.next { right: 18px; }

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

    .contact-us-band {
      width: 100%;
      background: var(--contact-bg);
      border-top: 2px solid var(--contact-border);
      padding: 52px 20px 60px 20px;
      margin-top: 84px;
      text-align: center;
    }

    .contact-us-inner { max-width: 1040px; margin: 0 auto; }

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

    .social-links-row {
      margin-top: 32px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: center;
      gap: 16px;
    }

    .social-link-btn {
      display: inline-flex;
      align-items: center;
      gap: 10px;
      padding: 10px 18px;
      border-radius: 10px;
      border: 1px solid var(--contact-border);
      background: rgba(255, 255, 255, 0.08);
      color: var(--contact-heading);
      text-decoration: none;
      font-weight: 700;
      font-size: 0.96rem;
      transition: transform 0.15s ease, background 0.2s ease;
    }

    .social-link-btn:hover {
      transform: translateY(-2px);
      background: rgba(255, 255, 255, 0.16);
    }

    .social-icon { width: 20px; height: 20px; flex: 0 0 20px; display: block; }

    .site-footer-stack {
      margin-top: auto;
      width: 100%;
      flex-shrink: 0;
    }

    .copyright-bar {
      width: 100%;
      background: var(--bottom-bar-bg);
      color: var(--bottom-bar-text);
      padding: 8px 14px;
      font-size: 0.78rem;
      letter-spacing: 0.03em;
      text-align: center;
    }

    .developer-bar {
      width: 100%;
      background: var(--dev-bar-bg);
      color: var(--dev-bar-text);
      padding: 10px 16px calc(10px + env(safe-area-inset-bottom, 0px)) 16px;
      font-size: 0.78rem;
      letter-spacing: 0.03em;
      text-align: center;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: center;
      gap: 8px;
    }

    .developer-icon {
      width: 15px;
      height: 15px;
      flex: 0 0 15px;
      display: inline-block;
      vertical-align: middle;
    }

    .developer-credit-link {
      color: var(--dev-bar-text);
      text-decoration: none;
      font-weight: 600;
    }

    .developer-credit-link:hover { text-decoration: underline; }

    @media (max-width: 650px) {
      .nav-spacer { display: none; }
      .top-nav-bar { justify-content: space-between; }
      .committee-row, .president-card {
        flex-direction: column;
        align-items: center;
        text-align: center;
      }
      .committee-text, .president-body { text-align: center; }
      .fullscreen-modal { padding: 20px 56px; }
      .modal-nav-btn { width: 40px; height: 48px; font-size: 1.4rem; }
    }
  </style>
</head>
<body class="{{ 'light-theme' if theme == 'Light' else '' }}">
  <div id="openingVideoScreen" class="opening-video-screen hidden" aria-hidden="true">
    <video id="openingVideo" autoplay muted playsinline preload="auto" src="{{ loading_video_url }}"></video>
  </div>

  <script>
    const THEME_STORAGE_KEY = "aaz_wbsu_selected_theme";
    const THEME_EXPLICIT_KEY = "aaz_wbsu_theme_explicit";
    const THEME_COOKIE_NAME = "aaz_wbsu_theme";
    const THEME_EXPLICIT_COOKIE = "aaz_wbsu_theme_explicit";
    const INTRO_PLAYED_KEY = "aaz_wbsu_intro_played";
    const MOBILE_VIEWPORT_CONTENT = "width=device-width, initial-scale=1.0, viewport-fit=cover";

    const SERVER_THEME = "{{ theme }}";
    const SERVER_THEME_EXPLICIT = {{ 'true' if theme_explicit else 'false' }};

    const VIDEO_URLS = {
      desktop: { Dark: "{{ dark_video_url }}", Light: "{{ light_video_url }}" },
      mobile: { Dark: "{{ dark_mobile_video_url }}", Light: "{{ light_mobile_video_url }}" }
    };

    const SERVER_IS_MOBILE = {{ 'true' if is_mobile_ua else 'false' }};

    function readCookie(name) {
      const prefix = name + "=";
      const parts = (document.cookie || "").split(";");
      for (let i = 0; i < parts.length; i++) {
        const part = parts[i].trim();
        if (part.indexOf(prefix) === 0) {
          return decodeURIComponent(part.substring(prefix.length));
        }
      }
      return null;
    }

    function persistExplicitTheme(themeName) {
      const cleanTheme = themeName === "Light" ? "Light" : "Dark";
      try {
        localStorage.setItem(THEME_STORAGE_KEY, cleanTheme);
        localStorage.setItem(THEME_EXPLICIT_KEY, "1");
      } catch (_) {}
      try {
        sessionStorage.setItem(THEME_STORAGE_KEY, cleanTheme);
        sessionStorage.setItem(THEME_EXPLICIT_KEY, "1");
      } catch (_) {}
      try {
        const maxAge = 60 * 60 * 24 * 365;
        const secureAttr = window.location.protocol === "https:" ? "; Secure" : "";
        document.cookie = `${THEME_COOKIE_NAME}=${encodeURIComponent(cleanTheme)}; path=/; max-age=${maxAge}; SameSite=Lax${secureAttr}`;
        document.cookie = `${THEME_EXPLICIT_COOKIE}=1; path=/; max-age=${maxAge}; SameSite=Lax${secureAttr}`;
      } catch (_) {}
    }

    function getStoredExplicitTheme() {
      try {
        const expLocal = localStorage.getItem(THEME_EXPLICIT_KEY) === "1";
        const valLocal = localStorage.getItem(THEME_STORAGE_KEY);
        if (expLocal && (valLocal === "Light" || valLocal === "Dark")) {
          return valLocal;
        }
      } catch (_) {}
      try {
        const expSession = sessionStorage.getItem(THEME_EXPLICIT_KEY) === "1";
        const valSession = sessionStorage.getItem(THEME_STORAGE_KEY);
        if (expSession && (valSession === "Light" || valSession === "Dark")) {
          return valSession;
        }
      } catch (_) {}
      const expCookie = readCookie(THEME_EXPLICIT_COOKIE) === "1";
      const valCookie = readCookie(THEME_COOKIE_NAME);
      if (expCookie && (valCookie === "Light" || valCookie === "Dark")) {
        return valCookie;
      }
      return null;
    }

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
        meta.setAttribute("content", MOBILE_VIEWPORT_CONTENT);
      }
    }

    function hideOpeningScreen() {
      const screen = document.getElementById("openingVideoScreen");
      const vid = document.getElementById("openingVideo");
      if (vid) {
        try {
          vid.pause();
          vid.removeAttribute("src");
          vid.load();
        } catch (_) {}
      }
      if (screen) {
        screen.classList.add("hidden");
        screen.style.display = "none";
        screen.style.visibility = "hidden";
        screen.style.pointerEvents = "none";
        screen.setAttribute("aria-hidden", "true");
      }
      setViewportForVideo(false);
    }

    function hasIntroAlreadyPlayedInSession() {
      try { return sessionStorage.getItem(INTRO_PLAYED_KEY) === "1"; } catch (_) { return false; }
    }

    function markIntroPlayedInSession() {
      try { sessionStorage.setItem(INTRO_PLAYED_KEY, "1"); } catch (_) {}
    }

    function detectBrowserThemeOnce() {
      if (!window.matchMedia) return "Dark";
      if (window.matchMedia("(prefers-color-scheme: light)").matches) return "Light";
      return "Dark";
    }

    function applyThemeVisuals(themeName) {
      const isLight = themeName === "Light";
      document.body.classList.toggle("light-theme", isLight);
      const colorMeta = document.getElementById("themeColorMeta");
      if (colorMeta) {
        colorMeta.setAttribute("content", isLight ? "#e5f2ff" : "#091d36");
      }
    }

    function resolveActiveTheme() {
      const params = new URLSearchParams(window.location.search);
      const urlTheme = params.get("theme");
      const isExplicitUrl = params.get("explicit") === "1";

      // 1. Explicit URL parameter wins and persists across all storage layers.
      if (isExplicitUrl && (urlTheme === "Light" || urlTheme === "Dark")) {
        persistExplicitTheme(urlTheme);
        return urlTheme;
      }

      // 2. Stored explicit user choice (localStorage / sessionStorage / cookie) ALWAYS
      //    beats server defaults or OS preference so navigation never reverts.
      const storedExplicit = getStoredExplicitTheme();
      if (storedExplicit) {
        persistExplicitTheme(storedExplicit);
        return storedExplicit;
      }

      // 3. Server-confirmed explicit cookie/query.
      if (SERVER_THEME_EXPLICIT && (SERVER_THEME === "Light" || SERVER_THEME === "Dark")) {
        persistExplicitTheme(SERVER_THEME);
        return SERVER_THEME;
      }

      // 4. Non-explicit URL theme on first visit.
      if (urlTheme === "Light" || urlTheme === "Dark") {
        return urlTheme;
      }

      // 5. Fallback to OS preference only before any explicit selection exists.
      return detectBrowserThemeOnce();
    }

    const ACTIVE_THEME = resolveActiveTheme();
    const IS_LIGHT_THEME = ACTIVE_THEME === "Light";
    applyThemeVisuals(ACTIVE_THEME);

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
      EARLY_SCREEN.style.display = "flex";
      EARLY_SCREEN.style.visibility = "visible";
      EARLY_SCREEN.style.pointerEvents = "auto";
      EARLY_SCREEN.setAttribute("aria-hidden", "false");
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
           href="/?page={{ p | urlencode }}&theme={{ theme }}&explicit=1&nav=1">{{ p }}</a>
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
      {% if page == "Home" %}
        <h1 class="hero-title-line">{{ org_title_line_1 }}</h1>
        <h2 class="hero-title-line">{{ org_title_line_2 }}</h2>
        <p class="hero-reg">{{ org_reg }}</p>
        <p class="hero-loc">{{ org_loc }}</p>
      {% endif %}
    </header>

    {% if page == "Home" %}
      {% if gallery_items %}
      <div class="auto-scroll-wrapper" aria-label="Auto-scrolling gallery from ZIP archives">
        <div class="auto-scroll-track" style="animation-duration: {{ gallery_duration }}s;">
          {% for uri, _ in gallery_items + gallery_items %}
            <div class="scroll-slide-card">
              <img src="{{ uri }}" alt="" />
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
            <div class="committee-media">
              <div class="committee-frame">
                <img src="{{ member.photo_uri }}" alt="{{ member.name }}" />
              </div>
            </div>
            <div class="committee-text">
              <span class="committee-role">{{ member.display_role }}</span>
              <h3 class="committee-name">{{ member.name }}</h3>
              {% if member.occupation %}
                <p class="committee-occupation">{{ member.occupation }}</p>
              {% endif %}
              {% if member.email %}
                <a class="committee-email" href="mailto:{{ member.email }}">{{ member.email }}</a>
              {% endif %}
            </div>
          </div>
        {% endfor %}
      </div>

      <h2 class="section-header">Special Advisors</h2>
      <div class="committee-stack">
        {% for advisor in special_advisors %}
          <div class="committee-row">
            <div class="committee-media">
              <div class="committee-frame">
                <img src="{{ advisor.photo_uri }}" alt="{{ advisor.name }}" />
              </div>
            </div>
            <div class="committee-text">
              <h3 class="committee-name">{{ advisor.name }}</h3>
              {% if advisor.designation %}
                <p class="committee-occupation">{{ advisor.designation }}</p>
              {% endif %}
              {% if advisor.email %}
                <a class="committee-email" href="mailto:{{ advisor.email }}">{{ advisor.email }}</a>
              {% endif %}
            </div>
          </div>
        {% endfor %}
      </div>

      <h2 class="section-header">{{ president_message.heading }}</h2>
      <div class="president-card">
        <div class="president-portrait">
          <img src="{{ president_message.photo_uri }}" alt="{{ president_message.lookup_name }}" />
        </div>
        <div class="president-body">
          {% for line in president_message.designations %}
            <p class="president-designation">{{ line }}</p>
          {% endfor %}
          <div class="president-message-text" style="margin-top: 14px;">
            {% for para in president_message.paragraphs %}
              <p>{{ para }}</p>
            {% endfor %}
          </div>
        </div>
      </div>

    {% elif page == "Notices" %}
      <h2 class="section-header">Notices</h2>
      {% if notices %}
        <div class="notices-page-list">
          {% for notice in notices %}
            <a class="notice-page-row"
               href="{{ notice.open_url }}"
               target="_blank"
               rel="noopener noreferrer">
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
              <div class="committee-media">
                <div class="committee-frame">
                  <img src="{{ alum.photo_uri }}" alt="{{ alum.name }}" />
                </div>
              </div>
              <div class="committee-text">
                <h3 class="committee-name">{{ alum.name }}</h3>
                {% if alum.designation %}
                  <p class="committee-occupation">{{ alum.designation }}</p>
                {% endif %}
                {% if alum.email %}
                  <a class="committee-email" href="mailto:{{ alum.email }}">{{ alum.email }}</a>
                {% endif %}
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
            <a class="notice-page-row"
               href="{{ doc.open_url }}"
               target="_blank"
               rel="noopener noreferrer">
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
      {% else %}
        <p class="muted-copy">No magazine PDFs found in <code>Magazines/</code> yet.</p>
      {% endif %}

      <h2 class="section-header">Field &amp; Nature Frames</h2>
      {% if natures_bliss_items %}
        <div class="gallery-expand-grid" data-gallery-group="natures_bliss">
          {% for item in natures_bliss_items %}
            <button type="button"
                    class="gallery-expand-btn"
                    onclick="openFullscreenImage('natures_bliss', {{ loop.index0 }})"
                    title="Click to expand fullscreen">
              <div class="gallery-expand-thumb">
                <img src="{{ item.uri }}" alt="{{ item.label }}" oncontextmenu="return false;" />
              </div>
              <span class="gallery-caption">{{ item.label }}</span>
            </button>
          {% endfor %}
        </div>
      {% else %}
        <p class="muted-copy">No images found in <code>Images/Photo Gallery/</code> yet.</p>
      {% endif %}

      <h2 class="section-header">Events</h2>
      {% if gallery_items %}
        <div class="gallery-expand-grid" data-gallery-group="events">
          {% for uri, _ in gallery_items %}
            <button type="button"
                    class="gallery-expand-btn"
                    onclick="openFullscreenImage('events', {{ loop.index0 }})"
                    title="Click to expand fullscreen">
              <div class="gallery-expand-thumb">
                <img src="{{ uri }}" alt="" oncontextmenu="return false;" />
              </div>
            </button>
          {% endfor %}
        </div>
      {% else %}
        <p class="muted-copy">No event images found in ZIP archives yet.</p>
      {% endif %}

      <h2 class="section-header">Verdant Legacy</h2>
      {% if plantation_items %}
        <div class="gallery-expand-grid" data-gallery-group="plantation">
          {% for uri, _ in plantation_items %}
            <button type="button"
                    class="gallery-expand-btn"
                    onclick="openFullscreenImage('plantation', {{ loop.index0 }})"
                    title="Click to expand fullscreen">
              <div class="gallery-expand-thumb">
                <img src="{{ uri }}" alt="" oncontextmenu="return false;" />
              </div>
            </button>
          {% endfor %}
        </div>
      {% else %}
        <p class="muted-copy">No plantation drive images found in ZIP archive yet.</p>
      {% endif %}
    {% endif %}
  </div>

  <div id="fullscreenModal" class="fullscreen-modal" onclick="closeFullscreenImage(event)">
    <button type="button" class="close-modal-btn" onclick="hideModal()" aria-label="Close fullscreen view">✕</button>
    <button type="button" class="modal-nav-btn prev" onclick="stepFullscreenImage(-1)" aria-label="Previous image">‹</button>
    <img id="fullscreenModalImg" src="" alt="Expanded view" oncontextmenu="return false;" />
    <div id="fullscreenModalCaption" class="fullscreen-caption"></div>
    <button type="button" class="modal-nav-btn next" onclick="stepFullscreenImage(1)" aria-label="Next image">›</button>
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
          <p class="muted-copy">Email: <a class="committee-email" href="mailto:{{ contact.email }}">{{ contact.email }}</a></p>
        </div>
      </div>
      <div class="social-links-row" aria-label="Social Media Links">
        <a class="social-link-btn" href="{{ contact.facebook_url }}" target="_blank" rel="noopener noreferrer">
          <svg class="social-icon" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
            <path d="M22 12a10 10 0 1 0-11.56 9.88v-6.99H7.9V12h2.54V9.8c0-2.5 1.49-3.89 3.78-3.89 1.1 0 2.24.2 2.24.2v2.46h-1.26c-1.24 0-1.63.77-1.63 1.56V12h2.78l-.44 2.89h-2.34v6.99A10 10 0 0 0 22 12Z"/>
          </svg>
          <span>Facebook</span>
        </a>
        <a class="social-link-btn" href="{{ contact.youtube_url }}" target="_blank" rel="noopener noreferrer">
          <svg class="social-icon" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
            <path d="M23.5 6.2a3 3 0 0 0-2.1-2.12C19.54 3.56 12 3.56 12 3.56s-7.54 0-9.4.52A3 3 0 0 0 .5 6.2 31.4 31.4 0 0 0 0 12a31.4 31.4 0 0 0 .5 5.8 3 3 0 0 0 2.1 2.12c1.86.52 9.4.52 9.4.52s7.54 0 9.4-.52a3 3 0 0 0 2.1-2.12A31.4 31.4 0 0 0 24 12a31.4 31.4 0 0 0-.5-5.8ZM9.6 15.57V8.43L15.82 12 9.6 15.57Z"/>
          </svg>
          <span>YouTube</span>
        </a>
      </div>
    </div>
  </section>
  {% endif %}

  <div class="site-footer-stack">
    <footer class="copyright-bar">
      &copy; AAZWBSU, Barasat, West Bengal
    </footer>

    <div class="developer-bar" aria-label="Developer Details">
      <svg class="developer-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
        <polyline points="16 18 22 12 16 6"></polyline>
        <polyline points="8 6 2 12 8 18"></polyline>
      </svg>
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
      document.querySelectorAll(".page-tab-link[href]").forEach(function (link) {
        try {
          const parsed = new URL(link.href, window.location.origin);
          parsed.searchParams.set("theme", activeTheme);
          parsed.searchParams.set("explicit", "1");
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
        hideOpeningScreen();
        return;
      }

      let finished = false;
      function finishIntro() {
        if (finished) return;
        finished = true;
        hideOpeningScreen();
      }

      vid.addEventListener("ended", finishIntro, { once: true });
      vid.addEventListener("error", finishIntro, { once: true });
      vid.addEventListener("abort", finishIntro, { once: true });
      vid.addEventListener("canplay", function () {
        if (vid.paused) {
          vid.play().catch(finishIntro);
        }
      }, { once: true });

      const safetyTimer = window.setTimeout(finishIntro, 12000);
      vid.addEventListener("ended", function () { window.clearTimeout(safetyTimer); }, { once: true });

      const p = vid.play();
      if (p !== undefined) {
        p.then(function () {
          if (vid.ended || (vid.duration && vid.currentTime >= vid.duration - 0.1)) {
            window.clearTimeout(safetyTimer);
            finishIntro();
          }
        }).catch(function () {
          window.clearTimeout(safetyTimer);
          finishIntro();
        });
      }
    })();

    (function renderMagazineFirstPageThumbnails() {
      if (typeof pdfjsLib === "undefined") return;
      pdfjsLib.GlobalWorkerOptions.workerSrc =
        "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js";

      document.querySelectorAll(".magazine-open-link[data-pdf-url]").forEach(function (link) {
        const pdfUrl = link.getAttribute("data-pdf-url");
        const canvas = link.querySelector(".pdf-first-page-canvas");
        const fallback = link.querySelector(".magazine-fallback-label");
        if (!pdfUrl || !canvas) return;

        pdfjsLib.getDocument({ url: pdfUrl, disableAutoFetch: true, disableStream: true }).promise
          .then(function (pdfDoc) { return pdfDoc.getPage(1); })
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
            if (fallback) fallback.style.display = "none";
          })
          .catch(function () {
            canvas.style.display = "none";
            if (fallback) fallback.style.display = "block";
          });
      });
    })();

    function toggleTheme() {
      const url = new URL(window.location.href);
      const isLightNow = document.body.classList.contains("light-theme");
      const next = isLightNow ? "Dark" : "Light";
      persistExplicitTheme(next);
      applyThemeVisuals(next);
      syncNavigationThemeLinks(next);
      markIntroPlayedInSession();
      url.searchParams.set("theme", next);
      url.searchParams.set("explicit", "1");
      url.searchParams.set("nav", "1");
      window.location.href = "/set-theme?theme=" + encodeURIComponent(next) + "&redirect=" + encodeURIComponent(url.pathname + url.search);
    }

    function renderFullscreenItem() {
      const items = GALLERY_GROUPS[ACTIVE_GALLERY_GROUP] || [];
      if (!items.length) return;
      const safeIndex = ((ACTIVE_GALLERY_INDEX % items.length) + items.length) % items.length;
      ACTIVE_GALLERY_INDEX = safeIndex;
      const item = items[safeIndex];
      const img = document.getElementById("fullscreenModalImg");
      const cap = document.getElementById("fullscreenModalCaption");
      img.src = item.uri;
      img.alt = item.label || "Expanded view";
      if (cap) {
        if (ACTIVE_GALLERY_GROUP === "events" || ACTIVE_GALLERY_GROUP === "plantation") {
          cap.textContent = `${safeIndex + 1} / ${items.length}`;
        } else {
          cap.textContent = item.label ? `${item.label} (${safeIndex + 1} / ${items.length})` : `${safeIndex + 1} / ${items.length}`;
        }
      }
    }

    function openFullscreenImage(groupName, index) {
      const items = GALLERY_GROUPS[groupName] || [];
      if (!items.length) return;
      ACTIVE_GALLERY_GROUP = groupName;
      ACTIVE_GALLERY_INDEX = Number(index) || 0;
      renderFullscreenItem();
      document.getElementById("fullscreenModal").classList.add("open");
    }

    function stepFullscreenImage(delta) {
      const items = GALLERY_GROUPS[ACTIVE_GALLERY_GROUP] || [];
      if (!items.length) return;
      ACTIVE_GALLERY_INDEX += delta;
      renderFullscreenItem();
    }

    function hideModal() {
      const modal = document.getElementById("fullscreenModal");
      modal.classList.remove("open");
      document.getElementById("fullscreenModalImg").src = "";
      document.getElementById("fullscreenModalCaption").textContent = "";
      ACTIVE_GALLERY_GROUP = null;
    }

    function closeFullscreenImage(event) {
      if (event.target && event.target.id === "fullscreenModal") hideModal();
    }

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


@app.route("/set-theme")
def set_theme():
    theme = request.args.get("theme", "Dark")
    if theme not in ("Light", "Dark"):
        theme = "Dark"
    target = request.args.get("redirect", "/?page=Home&explicit=1&nav=1")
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
    cookie_explicit = request.cookies.get("aaz_wbsu_theme_explicit") == "1"
    query_theme = request.args.get("theme")
    query_explicit = request.args.get("explicit") == "1"

    if query_explicit and query_theme in ("Light", "Dark"):
        theme = query_theme
        theme_explicit = True
    elif cookie_explicit and cookie_theme in ("Light", "Dark"):
        theme = cookie_theme
        theme_explicit = True
    elif cookie_theme in ("Light", "Dark"):
        theme = cookie_theme
        theme_explicit = True
    elif query_theme in ("Light", "Dark"):
        theme = query_theme
        theme_explicit = False
    else:
        theme = "Dark"
        theme_explicit = False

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
    plantation_items = load_plantation_items()
    natures_bliss_items = get_natures_bliss_items()

    events_js_items = [{"uri": uri, "label": ""} for uri, _ in gallery_items]
    plantation_js_items = [{"uri": uri, "label": ""} for uri, _ in plantation_items]
    natures_bliss_js_items = [{"uri": item["uri"], "label": item["label"]} for item in natures_bliss_items]

    published_notices = get_published_notices()
    notice_rows = [
        {"filename": item["filename"], "label": item["label"], "open_url": f"/view-notice/{idx}"}
        for idx, item in enumerate(published_notices)
    ]

    bod_images = _list_folder_images("BOD", BOD_IMAGES_DIR)
    enriched_committee = []
    for idx, member in enumerate(COMMITTEE_MEMBERS):
        fallback_uri = gallery_items[idx % len(gallery_items)][0] if gallery_items else logo_uri
        matched = _match_bod_member(member["name"], bod_images, fallback_uri)
        display_role = _normalize_role_spelling(matched["post"] or member["role"])
        enriched_committee.append(
            {
                **member,
                "photo_uri": matched["photo_uri"],
                "display_role": display_role,
                "occupation": matched["occupation"],
                "email": matched["email"],
            }
        )

    president_fallback = enriched_committee[0]["photo_uri"] if enriched_committee else logo_uri
    president_photo_uri = get_president_portrait_uri(president_fallback)
    if enriched_committee:
        enriched_committee[0]["photo_uri"] = president_photo_uri
        enriched_committee[0]["occupation"] = (
            enriched_committee[0]["occupation"] or "Associate Professor, Head, Dept of Zoology, WBSU"
        )
        enriched_committee[0]["email"] = enriched_committee[0]["email"] or "shamee1405@gmail.com"
    enriched_president_message = {**PRESIDENT_MESSAGE, "photo_uri": president_photo_uri}

    advisor_images = _list_folder_images("Special Advisors", ADVISORS_IMAGES_DIR)
    enriched_advisors = []
    for idx, advisor in enumerate(SPECIAL_ADVISORS):
        fallback_uri = gallery_items[idx % len(gallery_items)][0] if gallery_items else logo_uri
        matched = _match_advisor_member(advisor, advisor_images, fallback_uri)
        enriched_advisors.append(
            {
                "name": matched["name"],
                "designation": matched["designation"],
                "email": matched["email"],
                "photo_uri": matched["photo_uri"],
            }
        )

    distinguished_alumni = get_distinguished_alumni()

    alumni_directory_pdfs = get_alumni_directory_pdfs()
    alumni_directory_rows = [
        {"filename": item["filename"], "label": item["label"], "open_url": f"/view-alumni-detail/{idx}"}
        for idx, item in enumerate(alumni_directory_pdfs)
    ]

    published_magazines = get_published_magazines()
    magazine_rows = [
        {"filename": item["filename"], "label": item["label"], "open_url": f"/view-magazine/{idx}"}
        for idx, item in enumerate(published_magazines)
    ]

    html = render_template_string(
        HTML_TEMPLATE,
        page=page,
        pages=PAGES,
        theme=theme,
        theme_explicit=theme_explicit,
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
        gallery_items=gallery_items,
        gallery_duration=gallery_duration,
        plantation_items=plantation_items,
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
    if theme_explicit:
        max_age = 60 * 60 * 24 * 365
        is_secure = request.is_secure or request.headers.get("X-Forwarded-Proto", "").lower() == "https"
        resp.set_cookie("aaz_wbsu_theme", theme, max_age=max_age, path="/", samesite="Lax", secure=is_secure)
        resp.set_cookie("aaz_wbsu_theme_explicit", "1", max_age=max_age, path="/", samesite="Lax", secure=is_secure)
    return resp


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


@app.route("/view-alumni-detail/<int:doc_idx>")
def view_alumni_detail_inline(doc_idx: int):
    docs = get_alumni_directory_pdfs()
    if doc_idx < 0 or doc_idx >= len(docs):
        return Response("Directory PDF not found", status=404)

    item = docs[doc_idx]
    try:
        local_path = ALUMNI_DETAILS_DIR / item["filename"]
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
    published_magazines = get_published_magazines()
    if mag_idx < 0 or mag_idx >= len(published_magazines):
        return Response("Magazine not found", status=404)

    item = published_magazines[mag_idx]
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
