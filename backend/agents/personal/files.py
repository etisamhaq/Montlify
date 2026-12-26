"""My Files (#25): answer from the user's own documents, with page citations.

Ingest: extract text (PDF with page numbers, DOCX, TXT/Markdown/CSV, a web
page, or pasted text), split it into overlapping passages, and embed them if
an embedding provider is configured (``embeddings.py``). Only text is stored.

Search: BM25 keyword ranking over the user's passages, plus cosine similarity
when vectors exist, merged with reciprocal-rank fusion. Everything runs in
Python over one user's passages, so it works the same on SQLite and Postgres;
plan limits keep a user's library small enough for that (``files_max_chunks``).
If libraries grow, move the vectors to pgvector and the keywords to Postgres
full-text search behind ``search()``.
"""

from __future__ import annotations

import io
import logging
import math
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from django.conf import settings
from django.db import transaction

from ..models import Document, DocumentChunk
from . import embeddings

logger = logging.getLogger(__name__)

CHUNK_CHARS = 1100
CHUNK_OVERLAP = 150
MAX_PDF_PAGES = 400
SNIPPET_CHARS = 1400
TEXT_TYPES = ('.txt', '.md', '.markdown', '.csv', '.json', '.html', '.htm')
ALLOWED_EXTENSIONS = ('.pdf', '.docx') + TEXT_TYPES

_WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)?", re.UNICODE)
_STOP = frozenset(
    'a an and are as at be but by for from has have he her his i in is it its me my not of on or our '
    'she that the their them they this to was we were what when where which who will with you your'.split()
)


class FileError(ValueError):
    """The file can't be added; the message is safe to show the user."""


@dataclass
class Extracted:
    title: str
    pages: List[Tuple[Optional[int], str]]  # (page number or None, text)
    page_count: Optional[int] = None
    mime_type: str = ''


@dataclass
class Hit:
    chunk: DocumentChunk
    score: float
    matched: List[str] = field(default_factory=list)


# ─── limits ────────────────────────────────────────────────────────────────


def limits(user) -> Dict[str, Optional[int]]:
    from accounts.entitlements import feature_limit

    def _int(name):
        value = feature_limit(user, name)
        return None if value is None else int(value)

    return {
        'max_documents': _int('files_max_documents'),
        'max_chunks': _int('files_max_chunks'),
        'max_upload_mb': int(getattr(settings, 'AGENTS_FILES_MAX_UPLOAD_MB', 10)),
    }


def usage(user) -> Dict[str, Any]:
    docs = Document.objects.filter(user=user, status='ready')
    return {
        'documents': docs.count(),
        'chunks': DocumentChunk.objects.filter(user=user).count(),
        **limits(user),
        'semantic_search': embeddings.active_provider() is not None,
    }


def has_documents(user) -> bool:
    return Document.objects.filter(user=user, status='ready').exists()


# ─── extraction ────────────────────────────────────────────────────────────


def _clean(text: str) -> str:
    text = (text or '').replace('\x00', '')
    text = re.sub(r'[ \t\f\v]+', ' ', text)
    text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)
    return text.strip()


def _title_from(filename: str) -> str:
    base = re.sub(r'\.[A-Za-z0-9]{1,8}$', '', filename or '').replace('_', ' ').strip()
    return base[:255] or 'Untitled'


def extract_pdf(data: bytes) -> Tuple[List[Tuple[Optional[int], str]], int]:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            try:
                reader.decrypt('')
            except Exception:  # noqa: BLE001
                raise FileError('That PDF is password-protected.')
        total = len(reader.pages)
        if total > MAX_PDF_PAGES:
            raise FileError(f'That PDF has {total} pages; the limit is {MAX_PDF_PAGES}.')
        pages = []
        for number, page in enumerate(reader.pages, start=1):
            try:
                pages.append((number, _clean(page.extract_text() or '')))
            except Exception:  # noqa: BLE001 - one bad page shouldn't sink the file
                pages.append((number, ''))
    except (PdfReadError, ValueError, KeyError) as exc:
        if isinstance(exc, FileError):
            raise
        raise FileError('Could not read that PDF.')
    return pages, total


def extract_docx(data: bytes) -> str:
    import docx

    try:
        document = docx.Document(io.BytesIO(data))
    except Exception:  # noqa: BLE001
        raise FileError('Could not read that Word document.')
    parts = [p.text for p in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            parts.append(' | '.join(cell.text for cell in row.cells))
    return _clean('\n'.join(parts))


def html_to_text(html: str) -> Tuple[str, str]:
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, 'html.parser')
    title = (soup.title.string or '').strip() if soup.title and soup.title.string else ''
    for tag in soup(['script', 'style', 'noscript', 'nav', 'footer', 'header', 'form', 'svg', 'iframe']):
        tag.decompose()
    main = soup.find('article') or soup.find('main') or soup.body or soup
    lines = [line.strip() for line in main.get_text('\n').splitlines()]
    return title, _clean('\n'.join(line for line in lines if line))


def _decode(data: bytes) -> str:
    for encoding in ('utf-8-sig', 'utf-16', 'cp1252'):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode('utf-8', errors='replace')


def extract_upload(filename: str, data: bytes, content_type: str = '') -> Extracted:
    name = (filename or '').lower()
    if name.endswith('.pdf') or data[:5] == b'%PDF-':
        pages, total = extract_pdf(data)
        return Extracted(_title_from(filename), pages, total, 'application/pdf')
    if name.endswith('.docx'):
        return Extracted(_title_from(filename), [(None, extract_docx(data))], None,
                         'application/vnd.openxmlformats-officedocument.wordprocessingml.document')
    if name.endswith(('.html', '.htm')):
        title, text = html_to_text(_decode(data))
        return Extracted(title or _title_from(filename), [(None, text)], None, 'text/html')
    if name.endswith(TEXT_TYPES) or content_type.startswith('text/'):
        return Extracted(_title_from(filename), [(None, _clean(_decode(data)))], None, content_type or 'text/plain')
    raise FileError('Unsupported file type. Use PDF, Word (.docx), text, Markdown, CSV or HTML.')


def extract_url(url: str) -> Tuple[Extracted, str]:
    from .fetch import fetch

    page = fetch(url)
    kind = page.content_type.split(';')[0].strip().lower()
    if kind == 'application/pdf' or page.body[:5] == b'%PDF-':
        pages, total = extract_pdf(page.body)
        name = page.url.rstrip('/').rsplit('/', 1)[-1] or page.url
        return Extracted(_title_from(name), pages, total, 'application/pdf'), page.url
    if kind in ('text/html', 'application/xhtml+xml', ''):
        title, text = html_to_text(_decode(page.body))
        return Extracted(title or page.url, [(None, text)], None, 'text/html'), page.url
    if kind.startswith('text/'):
        return Extracted(page.url, [(None, _clean(_decode(page.body)))], None, kind), page.url
    raise FileError(f'Unsupported content type at that link: {kind or "unknown"}.')


# ─── chunking ──────────────────────────────────────────────────────────────


def chunk_pages(pages: Iterable[Tuple[Optional[int], str]], size: int = CHUNK_CHARS,
                overlap: int = CHUNK_OVERLAP) -> List[Tuple[Optional[int], str]]:
    """Split each page into passages of about ``size`` characters, breaking
    at paragraph or sentence ends, with ``overlap`` characters repeated so a
    fact on a boundary is found from either side. Passages never span pages,
    so every passage has one page number to cite."""
    out: List[Tuple[Optional[int], str]] = []
    for page, text in pages:
        text = text.strip()
        start = 0
        while start < len(text):
            end = min(len(text), start + size)
            if end < len(text):
                window = text[start:end]
                cut = max(window.rfind('\n\n'), window.rfind('. '), window.rfind('\n'))
                if cut > size * 0.5:
                    end = start + cut + 1
            piece = text[start:end].strip()
            if len(piece) >= 20 or (piece and not out):
                out.append((page, piece))
            if end >= len(text):
                break
            start = max(end - overlap, start + 1)
    return out


# ─── ingest ────────────────────────────────────────────────────────────────


def _check_capacity(user, new_chunks: int) -> None:
    lim = limits(user)
    if lim['max_documents'] is not None and \
            Document.objects.filter(user=user, status='ready').count() >= lim['max_documents']:
        raise FileError(f"You've reached your plan's limit of {lim['max_documents']} files. Delete one first.")
    if lim['max_chunks'] is not None:
        used = DocumentChunk.objects.filter(user=user).count()
        if used + new_chunks > lim['max_chunks']:
            raise FileError(
                f"That file is too long for the space left on your plan ({used} of {lim['max_chunks']} "
                'passages used). Delete a file or upgrade.'
            )


def ingest(user, extracted: Extracted, *, source_type: str, filename: str = '', source_url: str = '',
           size_bytes: int = 0, title: Optional[str] = None) -> Document:
    """Store ``extracted`` as a Document with chunks (and vectors when possible)."""
    pieces = chunk_pages(extracted.pages)
    if not pieces:
        raise FileError('No text found. Scanned PDFs and images need OCR, which My Files does not do yet.')
    _check_capacity(user, len(pieces))

    vectors: List[Optional[List[float]]] = [None] * len(pieces)
    model_id = ''
    provider = embeddings.active_provider()
    if provider is not None:
        try:
            vectors = list(embeddings.embed([text for _, text in pieces], provider=provider))
            model_id = provider.model_id
        except embeddings.EmbeddingError as exc:
            # Keyword search still works; the file is not lost over this.
            logger.warning('Embedding failed for a My Files upload, keyword search only: %s', exc)
            vectors = [None] * len(pieces)

    with transaction.atomic():
        doc = Document.objects.create(
            user=user,
            title=(title or extracted.title or 'Untitled')[:255],
            source_type=source_type,
            source_url=source_url[:2000],
            filename=filename[:255],
            mime_type=extracted.mime_type[:120],
            size_bytes=size_bytes,
            page_count=extracted.page_count,
            char_count=sum(len(t) for _, t in pieces),
            chunk_count=len(pieces),
            embedding_model=model_id,
        )
        DocumentChunk.objects.bulk_create([
            DocumentChunk(
                document=doc, user=user, index=i, page=page, text=text,
                embedding=embeddings.to_bytes(vec) if vec is not None else None,
            )
            for i, ((page, text), vec) in enumerate(zip(pieces, vectors))
        ])
    return doc


def add_upload(user, uploaded) -> Document:
    max_mb = limits(user)['max_upload_mb']
    size = getattr(uploaded, 'size', 0) or 0
    if size > max_mb * 1024 * 1024:
        raise FileError(f'Files can be at most {max_mb} MB.')
    name = getattr(uploaded, 'name', '') or 'upload'
    if not name.lower().endswith(ALLOWED_EXTENSIONS):
        raise FileError('Unsupported file type. Use PDF, Word (.docx), text, Markdown, CSV or HTML.')
    data = uploaded.read()
    extracted = extract_upload(name, data, getattr(uploaded, 'content_type', '') or '')
    return ingest(user, extracted, source_type='upload', filename=name, size_bytes=len(data))


def add_url(user, url: str) -> Document:
    from .fetch import FetchError

    try:
        extracted, final_url = extract_url(url)
    except FetchError as exc:
        raise FileError(str(exc))
    return ingest(user, extracted, source_type='url', source_url=final_url,
                  size_bytes=sum(len(t) for _, t in extracted.pages))


def add_text(user, title: str, text: str) -> Document:
    text = _clean(text)
    if len(text) > 500_000:
        raise FileError('Pasted text can be at most 500,000 characters.')
    return ingest(user, Extracted(title.strip() or 'Note', [(None, text)], None, 'text/plain'),
                  source_type='text', title=title.strip() or 'Note', size_bytes=len(text.encode()))


# ─── search ────────────────────────────────────────────────────────────────


def tokenize(text: str) -> List[str]:
    return [w for w in (m.group(0).lower() for m in _WORD.finditer(text or '')) if w not in _STOP]


def _bm25(query_terms: Sequence[str], chunks: Sequence[DocumentChunk], k1: float = 1.4,
          b: float = 0.75) -> Dict[int, Tuple[float, List[str]]]:
    docs = [tokenize(c.text) for c in chunks]
    n = len(docs)
    if not n or not query_terms:
        return {}
    avg = sum(len(d) for d in docs) / n or 1.0
    terms = set(query_terms)
    df = Counter()
    for d in docs:
        df.update(terms & set(d))
    scores: Dict[int, Tuple[float, List[str]]] = {}
    for i, d in enumerate(docs):
        tf = Counter(t for t in d if t in terms)
        if not tf:
            continue
        score = 0.0
        for term, freq in tf.items():
            idf = math.log(1 + (n - df[term] + 0.5) / (df[term] + 0.5))
            score += idf * freq * (k1 + 1) / (freq + k1 * (1 - b + b * len(d) / avg))
        scores[i] = (score, sorted(tf))
    return scores


def _dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def search(user, query: str, *, top_k: int = 5, document_ids: Optional[List[str]] = None) -> List[Hit]:
    """Best passages for ``query`` from the user's files."""
    qs = DocumentChunk.objects.filter(user=user, document__status='ready').select_related('document')
    if document_ids:
        qs = qs.filter(document_id__in=document_ids)
    chunks = list(qs)
    if not chunks or not (query or '').strip():
        return []

    keyword = _bm25(tokenize(query), chunks)
    rankings: List[List[int]] = [sorted(keyword, key=lambda i: keyword[i][0], reverse=True)[:50]]

    provider = embeddings.active_provider()
    if provider is not None:
        with_vectors = [i for i, c in enumerate(chunks)
                        if c.embedding and c.document.embedding_model == provider.model_id]
        if with_vectors:
            try:
                qvec = embeddings.embed([query], query=True, provider=provider)[0]
                sims = {i: _dot(qvec, embeddings.from_bytes(chunks[i].embedding)) for i in with_vectors}
                rankings.append([i for i in sorted(sims, key=sims.get, reverse=True)[:50] if sims[i] > 0.2])
            except embeddings.EmbeddingError as exc:
                logger.warning('Query embedding failed, keyword search only: %s', exc)

    # Reciprocal-rank fusion: robust to the two scores being on different scales.
    fused: Dict[int, float] = {}
    for ranking in rankings:
        for rank, i in enumerate(ranking):
            fused[i] = fused.get(i, 0.0) + 1.0 / (60 + rank + 1)
    best = sorted(fused, key=fused.get, reverse=True)[:max(1, min(top_k, 10))]
    return [Hit(chunk=chunks[i], score=round(fused[i], 5), matched=keyword.get(i, (0, []))[1]) for i in best]


def citation(chunk: DocumentChunk) -> str:
    doc = chunk.document
    return f'{doc.title}, p. {chunk.page}' if chunk.page else doc.title


def serialize_document(doc: Document) -> Dict[str, Any]:
    return {
        'id': str(doc.id),
        'title': doc.title,
        'source_type': doc.source_type,
        'source_url': doc.source_url or None,
        'filename': doc.filename or None,
        'mime_type': doc.mime_type,
        'size_bytes': doc.size_bytes,
        'page_count': doc.page_count,
        'char_count': doc.char_count,
        'chunk_count': doc.chunk_count,
        'semantic': bool(doc.embedding_model),
        'status': doc.status,
        'created_at': doc.created_at.isoformat() if doc.created_at else None,
    }


def serialize_hit(hit: Hit, snippet_chars: int = SNIPPET_CHARS) -> Dict[str, Any]:
    chunk, doc = hit.chunk, hit.chunk.document
    return {
        'document_id': str(doc.id),
        'title': doc.title,
        'page': chunk.page,
        'cite_as': citation(chunk),
        'source_url': doc.source_url or None,
        'text': chunk.text[:snippet_chars],
        'score': hit.score,
    }
