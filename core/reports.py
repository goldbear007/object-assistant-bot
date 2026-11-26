"""Формирование справок в формате DOCX по данным объекта."""
import re
from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

from config import REPORTS_DIR


def _safe_filename(name: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\n\r\t]+', " ", name).strip()
    cleaned = re.sub(r"\s+", "_", cleaned)
    return cleaned[:40] or "object"


def _apply_font(style, name: str = "Times New Roman") -> None:
    style.font.name = name
    try:
        rpr = style.element.get_or_add_rPr()
        rfonts = rpr.get_or_add_rFonts()
        rfonts.set(qn("w:eastAsia"), name)
        rfonts.set(qn("w:hAnsi"), name)
    except (AttributeError, KeyError):
        pass


def build_docx(obj, facts, summary: str | None = None, theme: str | None = None) -> Path:
    """Собирает справку DOCX и возвращает путь к файлу."""
    doc = Document()

    normal = doc.styles["Normal"]
    _apply_font(normal)
    normal.font.size = Pt(12)
    for style_name in ("Heading 1", "Heading 2"):
        heading = doc.styles[style_name]
        _apply_font(heading)
        heading.font.color.rgb = RGBColor(0, 0, 0)
        heading.font.bold = True

    # Шапка справки
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("СПРАВКА")
    run.bold = True
    run.font.size = Pt(16)

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = subtitle.add_run(f"по объекту «{obj['name']}»")
    run.bold = True
    run.font.size = Pt(13)

    date_line = doc.add_paragraph()
    date_line.alignment = WD_ALIGN_PARAGRAPH.CENTER
    date_line.add_run(f"Дата составления: {date.today().strftime('%d.%m.%Y')}")

    if theme:
        theme_line = doc.add_paragraph()
        theme_line.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = theme_line.add_run(f"Тема справки: {theme}")
        run.italic = True

    # Раздел 1. Общие сведения
    doc.add_heading("1. Общие сведения", level=1)
    description = (obj["description"] or "").strip()
    doc.add_paragraph(description if description else "Описание объекта не заполнено.")

    categories: dict[str, list] = {}
    for fact in facts:
        categories.setdefault(fact["category"], []).append(fact)

    table = doc.add_table(rows=4, cols=2)
    table.style = "Table Grid"
    table_data = [
        ("Показатель", "Значение"),
        ("Объект", obj["name"]),
        ("Всего фактов в базе", str(len(facts))),
        ("Число разделов", str(len(categories))),
    ]
    for row_index, (left, right) in enumerate(table_data):
        for col_index, value in enumerate((left, right)):
            cell = table.rows[row_index].cells[col_index]
            cell.text = value
            if row_index == 0:
                cell.paragraphs[0].runs[0].bold = True

    # Раздел 2. Сведения по разделам
    doc.add_heading("2. Сведения по разделам", level=1)
    for cat_index, (category, cat_facts) in enumerate(categories.items(), start=1):
        doc.add_heading(f"2.{cat_index}. {category}", level=2)
        for fact_index, fact in enumerate(cat_facts, start=1):
            fact_title = doc.add_paragraph()
            run = fact_title.add_run(f"{fact_index}. {fact['title']}")
            run.bold = True
            doc.add_paragraph(fact["content"])
            if fact["source"]:
                source_par = doc.add_paragraph()
                run = source_par.add_run(f"Источник: {fact['source']}")
                run.italic = True
                run.font.size = Pt(10)

    # Раздел 3. Выводы (генерируется языковым ядром)
    if summary:
        doc.add_heading("3. Выводы", level=1)
        for block in summary.split("\n"):
            line = block.strip().lstrip("-").strip()
            line = line.replace("**", "")
            if line:
                doc.add_paragraph(line)

    note = doc.add_paragraph()
    note.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = note.add_run("Справка сформирована автоматически (object-assistant-bot).")
    run.italic = True
    run.font.size = Pt(9)

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = date.today().strftime("%Y-%m-%d")
    path = REPORTS_DIR / f"Справка_{_safe_filename(obj['name'])}_{stamp}.docx"
    doc.save(str(path))
    return path
