import io
import re
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET
from typing import Dict, Any, List
from pypdf import PdfReader


COMMON_SKILLS = [
    "Python", "SQL", "Machine Learning", "Deep Learning", "Generative AI", "GenAI",
    "LLMs", "LangChain", "RAG", "FastAPI", "Pandas", "NumPy", "Scikit-Learn",
    "TensorFlow", "PyTorch", "XGBoost", "OpenAI", "Pinecone", "Transformers",
    "Hugging Face", "Docker", "Git", "GitHub", "MLOps", "REST APIs", "Power BI",
    "AWS", "GCP", "Azure", "NLP", "Computer Vision", "OpenCV", "EDA"
]

COMMON_LOCATIONS = [
    "Remote", "Bengaluru", "Hyderabad", "Pune", "Mumbai", "Gurugram", "Noida",
    "Delhi NCR", "Chennai", "Kolkata", "Ahmedabad"
]

COMMON_ROLES = [
    "Data Scientist", "GenAI Engineer", "Machine Learning Engineer", "AI Engineer",
    "LLM Engineer", "Python Developer", "Data Analyst", "NLP Engineer", "MLOps Engineer"
]


ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc", ".txt"}


def extract_text_from_file(file_bytes: bytes, filename: str) -> str:
    """Extract clean text content from PDF, DOCX, or TXT file bytes.
    Raises ValueError for unsupported formats, empty files, or corrupted documents.
    """
    if not file_bytes or len(file_bytes.strip()) == 0:
        raise ValueError("Uploaded file is empty (0 bytes).")

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file format '{ext}'. Please upload a PDF (.pdf), Word document (.docx), or plain text (.txt) file."
        )

    if ext == ".pdf":
        try:
            reader = PdfReader(io.BytesIO(file_bytes))
            pages_text = []
            for page in reader.pages:
                t = page.extract_text()
                if t:
                    pages_text.append(t)
            extracted = "\n".join(pages_text).strip()
            if not extracted:
                raise ValueError(
                    "No extractable text found. The PDF may be scanned, image-only, or password-protected. Please upload a text-based PDF/Word document or paste your resume text."
                )
            return extracted
        except ValueError:
            raise
        except Exception as e:
            raise ValueError(f"Failed to read PDF document: {e}")

    elif ext in (".docx", ".doc"):
        try:
            with zipfile.ZipFile(io.BytesIO(file_bytes)) as docx_zip:
                xml_content = docx_zip.read("word/document.xml")
                tree = ET.fromstring(xml_content)
                namespaces = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
                text_pieces = []
                for node in tree.iterfind(".//w:t", namespaces):
                    if node.text:
                        text_pieces.append(node.text)
                extracted = " ".join(text_pieces).strip()
                if not extracted:
                    raise ValueError("No text content found in Word document.")
                return extracted
        except ValueError:
            raise
        except Exception as e:
            raise ValueError(f"Failed to read Word document (.docx): {e}")

    elif ext == ".txt":
        try:
            extracted = file_bytes.decode("utf-8").strip()
        except UnicodeDecodeError:
            extracted = file_bytes.decode("latin-1", errors="replace").strip()
        if not extracted:
            raise ValueError("Uploaded text file is empty.")
        return extracted

    raise ValueError(f"Unsupported file format: {ext}")



def parse_resume_metadata(text: str) -> Dict[str, Any]:
    """Parse key candidate attributes from resume text with smart heuristics."""
    result: Dict[str, Any] = {
        "name": "",
        "email": "",
        "phone": "",
        "experience_years": 0.0,
        "skills": [],
        "locations": [],
        "roles": [],
        "summary": ""
    }

    if not text:
        return result

    # 1. Email extraction
    email_match = re.search(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b", text)
    if email_match:
        result["email"] = email_match.group(0).strip()

    # 2. Phone extraction (India + International formats)
    phone_match = re.search(r"(?:\+?91[\s-]?)?[6-9]\d{9}\b|(?:\+?\d{1,3}[\s-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}", text)
    if phone_match:
        result["phone"] = phone_match.group(0).strip()

    # 3. Name extraction
    name_header_match = re.search(r"(?:NAME|Name)\s*:\s*([A-Za-z ]+)", text)
    if name_header_match:
        result["name"] = name_header_match.group(1).strip()
    else:
        # First non-empty line heuristic
        lines = [line.strip() for line in text.split("\n") if line.strip() and not line.strip().startswith("#")]
        if lines:
            first_line = lines[0]
            if len(first_line.split()) <= 4 and not re.search(r"[@\d]", first_line):
                result["name"] = first_line

    # 4. Total Experience extraction
    exp_match = re.search(r"(?:total\s+experience|experience)[:\s]+(\d+(?:\.\d+)?)\s*(?:years?|yrs?)", text, re.IGNORECASE)
    if exp_match:
        try:
            result["experience_years"] = float(exp_match.group(1))
        except ValueError:
            pass
    else:
        # General "X years of experience" pattern
        exp_match2 = re.search(r"(\d+(?:\.\d+)?)\s*(?:\+)?\s*(?:years?|yrs?)(?:\s+of)?\s+experience", text, re.IGNORECASE)
        if exp_match2:
            try:
                result["experience_years"] = float(exp_match2.group(1))
            except ValueError:
                pass

    # 5. Skills extraction
    detected_skills = []
    text_lower = text.lower()
    for skill in COMMON_SKILLS:
        pattern = r"\b" + re.escape(skill.lower()) + r"\b"
        if re.search(pattern, text_lower):
            detected_skills.append(skill)
    result["skills"] = detected_skills

    # 6. Preferred Locations
    detected_locations = []
    for loc in COMMON_LOCATIONS:
        pattern = r"\b" + re.escape(loc.lower()) + r"\b"
        if re.search(pattern, text_lower):
            detected_locations.append(loc)
    result["locations"] = detected_locations if detected_locations else ["Remote", "Bengaluru"]

    # 7. Target Roles
    detected_roles = []
    for role in COMMON_ROLES:
        pattern = r"\b" + re.escape(role.lower()) + r"\b"
        if re.search(pattern, text_lower):
            detected_roles.append(role)
    result["roles"] = detected_roles if detected_roles else ["GenAI Engineer", "Data Scientist"]

    # 8. Brief Summary extraction
    summary_match = re.search(r"(?:PROFESSIONAL SUMMARY|SUMMARY|PROFILE)[:\s]+(.*?)(?=\n\s*[A-Z\s]{4,}:|\Z)", text, re.IGNORECASE | re.DOTALL)
    if summary_match:
        summary_text = summary_match.group(1).strip()
        result["summary"] = re.sub(r"\s+", " ", summary_text)[:400]
    else:
        # Take first 250 characters as summary preview
        clean_first = re.sub(r"#.*", "", text)
        result["summary"] = re.sub(r"\s+", " ", clean_first[:250]).strip()

    return result


def parse_resume_content(text: str) -> Dict[str, Any]:
    """Parse resume content and return text along with extracted metadata."""
    metadata = parse_resume_metadata(text)
    metadata["text"] = text
    return metadata

