import struct
import tempfile
import unittest
import zlib
from pathlib import Path

from docx import Document

from manuscript import compile_docx


def make_one_pixel_png() -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        content = kind + data
        return struct.pack(">I", len(data)) + content + struct.pack(">I", zlib.crc32(content) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    pixels = zlib.compress(b"\x00\xff\xff\xff")
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", pixels) + chunk(b"IEND", b"")


class ManuscriptTests(unittest.TestCase):
    def test_compiler_embeds_rendered_diagram_and_qualification_report(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            image_path = root / "chapter-01.png"
            image_path.write_bytes(make_one_pixel_png())
            output_path = root / "manuscript.docx"
            chapter = {
                "number": 1,
                "title": "Foundations",
                "draft": "# First idea\nA supported explanation.",
                "research": "[S1] Example research notes.",
                "qualification": {"overall_status": "PASS"},
                "qualification_text": '{"overall_status": "PASS"}',
                "review_text": '{"overall_status": "PASS"}',
                "diagram": "flowchart TD\n A --> B",
                "diagram_image": str(image_path),
            }

            compile_docx("Test book", "A test brief.", [chapter], output_path)
            document = Document(output_path)

        self.assertEqual(len(document.inline_shapes), 1)
        paragraph_text = "\n".join(paragraph.text for paragraph in document.paragraphs)
        self.assertIn("Research qualification report", paragraph_text)
        self.assertIn("Diagram source", paragraph_text)


if __name__ == "__main__":
    unittest.main()
