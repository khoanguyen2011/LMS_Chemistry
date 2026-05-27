"""
Utilities để parse file đề thi (PDF, DOCX, HTML) → HTML string
để hiển thị trong giao diện thi.
"""
import os
import re


def parse_exam_file(file_path: str, file_type: str) -> str:
    """
    Đọc file đề thi và trả về nội dung HTML.
    file_type: 'pdf' | 'word' | 'html'
    """
    if file_type == 'html':
        return _parse_html(file_path)
    elif file_type == 'pdf':
        return _parse_pdf(file_path)
    elif file_type == 'word':
        return _parse_word(file_path)
    return '<p>Không thể đọc file này.</p>'


def _parse_html(file_path: str) -> str:
    """Đọc HTML, extract body content."""
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    # Extract body nếu là full HTML page
    body_match = re.search(r'<body[^>]*>(.*?)</body>', content, re.DOTALL | re.IGNORECASE)
    if body_match:
        return body_match.group(1).strip()
    return content


def _parse_pdf(file_path: str) -> str:
    """Convert PDF pages → HTML với PyMuPDF."""
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(file_path)
        html_parts = []
        for page_num, page in enumerate(doc, 1):
            text = page.get_text("html")
            html_parts.append(
                f'<div class="pdf-page" data-page="{page_num}">'
                f'<div class="pdf-page-number">Trang {page_num}</div>'
                f'{text}'
                f'</div>'
            )
        doc.close()
        return '\n'.join(html_parts)
    except ImportError:
        return '<p class="parse-error">⚠️ Thư viện PyMuPDF chưa được cài. Chạy: <code>pip install PyMuPDF</code></p>'
    except Exception as e:
        return f'<p class="parse-error">⚠️ Không thể đọc file PDF: {e}</p>'


def _parse_word(file_path: str) -> str:
    """Convert DOCX → HTML với python-docx."""
    try:
        from docx import Document
        from docx.oxml.ns import qn
        import base64

        doc = Document(file_path)
        html_parts = ['<div class="docx-content">']

        for para in doc.paragraphs:
            if not para.text.strip() and not para.runs:
                html_parts.append('<br>')
                continue

            style = para.style.name.lower()
            text = _runs_to_html(para.runs)

            if 'heading 1' in style:
                html_parts.append(f'<h1>{text}</h1>')
            elif 'heading 2' in style:
                html_parts.append(f'<h2>{text}</h2>')
            elif 'heading 3' in style:
                html_parts.append(f'<h3>{text}</h3>')
            elif 'list' in style:
                html_parts.append(f'<li>{text}</li>')
            else:
                align = ''
                if para.alignment:
                    align_map = {1: 'center', 2: 'right', 3: 'justify'}
                    align = f' style="text-align:{align_map.get(para.alignment.value, "left")}"'
                html_parts.append(f'<p{align}>{text}</p>')

        # Tables
        for table in doc.tables:
            html_parts.append('<table class="docx-table">')
            for i, row in enumerate(table.rows):
                html_parts.append('<tr>')
                for cell in row.cells:
                    tag = 'th' if i == 0 else 'td'
                    cell_text = ' '.join(p.text for p in cell.paragraphs)
                    html_parts.append(f'<{tag}>{cell_text}</{tag}>')
                html_parts.append('</tr>')
            html_parts.append('</table>')

        html_parts.append('</div>')
        return '\n'.join(html_parts)

    except ImportError:
        return '<p class="parse-error">⚠️ Thư viện python-docx chưa được cài. Chạy: <code>pip install python-docx</code></p>'
    except Exception as e:
        return f'<p class="parse-error">⚠️ Không thể đọc file Word: {e}</p>'


def _runs_to_html(runs) -> str:
    """Convert DOCX runs (bold/italic/underline) → HTML inline tags."""
    parts = []
    for run in runs:
        text = run.text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        if not text:
            continue
        if run.bold:
            text = f'<strong>{text}</strong>'
        if run.italic:
            text = f'<em>{text}</em>'
        if run.underline:
            text = f'<u>{text}</u>'
        parts.append(text)
    return ''.join(parts)


def detect_file_type(filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    return {'pdf': 'pdf', '.pdf': 'pdf',
            '.docx': 'word', '.doc': 'word',
            '.html': 'html', '.htm': 'html'}.get(ext, 'html')
