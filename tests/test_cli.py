"""Тестирование преобразования HTML в DOCX."""

import pytest
from docx import Document

from src.cli import HTMLToDOCXParser, convert_html_to_docx


@pytest.mark.parametrize("level", range(1, 7))
def test_headings(level):
    """Проверяет все уровни заголовков."""
    document = Document()
    parser = HTMLToDOCXParser(document)

    parser.feed(f"<body><h{level}>Title</h{level}></body>")

    assert document.paragraphs[0].text == "Title"
    assert document.paragraphs[0].style.name == f"Heading {level}"


@pytest.mark.parametrize(
    "tag,attribute",
    [
        ("b", "bold"),
        ("strong", "bold"),
        ("i", "italic"),
        ("em", "italic"),
        ("u", "underline"),
    ],
)
def test_formatting(tag, attribute):
    """Проверяет форматирование текста."""
    document = Document()
    parser = HTMLToDOCXParser(document)

    parser.feed(f"<body><p><{tag}>Text</{tag}></p></body>")

    run = document.paragraphs[0].runs[0]

    assert run.text == "Text"
    assert getattr(run, attribute)


@pytest.mark.parametrize(
    "tag,style",
    [
        ("ul", "List Bullet"),
        ("ol", "List Number"),
    ],
)
def test_lists(tag, style):
    """Проверяет маркированные и нумерованные списки."""
    document = Document()
    parser = HTMLToDOCXParser(document)

    parser.feed(f"<body><{tag}><li>Item</li></{tag}></body>")

    assert document.paragraphs[0].text == "Item"
    assert document.paragraphs[0].style.name == style


def test_line_break():
    """Проверяет перенос строки."""
    document = Document()
    parser = HTMLToDOCXParser(document)

    parser.feed("<body><p>First<br>Second</p></body>")

    assert document.paragraphs[0].text == "First\nSecond"


def test_text_outside_body():
    """Проверяет игнорирование текста вне body."""
    document = Document()
    parser = HTMLToDOCXParser(document)

    parser.feed(
        "<head><title>Ignored</title></head><body>Visible</body>Ignored"
    )

    assert document.paragraphs[0].text == "Visible"


def test_optional_tags():
    """Проверяет неизвестные теги и неполную разметку."""
    document = Document()
    parser = HTMLToDOCXParser(document)

    parser.feed(
        "<body><br>   </b>"
        "<unknown>Text</unknown>"
        "<div>Block</div><li>Item</li></body>"
    )

    texts = [paragraph.text for paragraph in document.paragraphs]

    assert texts == ["Text", "Block", "Item"]


def test_convert_file(tmp_path):
    """Проверяет преобразование файла целиком."""
    source = tmp_path / "source.html"
    output = tmp_path / "result.docx"

    source.write_text(
        "<body><h1>Title</h1><p>Content</p></body>",
        encoding="utf-8",
    )

    convert_html_to_docx(source, output)

    document = Document(output)

    assert [p.text for p in document.paragraphs] == [
        "Title",
        "Content",
    ]
