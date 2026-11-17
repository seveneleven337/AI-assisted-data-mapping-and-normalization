import io
import re
import zipfile
from xml.etree.ElementTree import ParseError

from defusedxml import ElementTree as SafeET
from defusedxml.common import DefusedXmlException

NAMESPACE = "urn:data-normalization-engine:analysis"
ITEM_RE = re.compile(r"^customXml/item\d+\.xml$")     # excludes itemProps1.xml
MAX_JSON_BYTES = 10 * 1024 * 1024


def extract_embedded_json(content: bytes) -> bytes:
    """Return the backend JSON embedded in an .xlsx file. Raises ValueError with a readable message."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(content))
    except zipfile.BadZipFile:
        raise ValueError("file is not a valid .xlsx (corrupt or not a ZIP archive)")

    with zf:
        parts = sorted((n for n in zf.namelist() if ITEM_RE.match(n)),
                       key=lambda n: int(re.search(r"\d+", n.rsplit("/", 1)[1]).group()))
        if not parts:
            raise ValueError(
                "no customXml data found in the .xlsx. Some tools remove it on save "
                "(Google Sheets, LibreOffice, openpyxl). Upload the file as downloaded, "
                "or saved from Excel."
            )

        preferred, fallback = None, None
        for name in parts:
            try:
                raw = zf.open(name).read(MAX_JSON_BYTES + 1)
            except (zipfile.BadZipFile, OSError):
                continue
            if len(raw) > MAX_JSON_BYTES:
                raise ValueError("embedded data is larger than 10 MB")
            try:
                root = SafeET.fromstring(raw)
            except (ParseError, DefusedXmlException):
                continue
            text = "".join(root.itertext()).strip()
            if not text.startswith("{"):
                continue
            if root.tag == f"{{{NAMESPACE}}}analysis":
                preferred = text
                break
            fallback = fallback or text

    chosen = preferred or fallback
    if chosen is None:
        raise ValueError("customXml data found, but none of it contains a backend response")
    return chosen.encode("utf-8")