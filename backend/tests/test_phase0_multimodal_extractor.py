"""Pruebas de Fase 0: Extractor Multimodal con respaldo OCR y compatibilidad FileParser."""

import io
import zipfile
from pathlib import Path

import pytest

from app.services.multimodal_extractor import MultimodalExtractor


def test_multimodal_extractor_supports_csv_json_and_docx(tmp_path):
    csv_file = tmp_path / "precios.csv"
    csv_file.write_text("Ciudad,Estrato,Precio\nBogotá,3,70000\nCali,2,45000\n", encoding="utf-8")
    csv_doc = MultimodalExtractor.extract(str(csv_file))
    assert "| Ciudad | Estrato | Precio |" in csv_doc.text
    assert len(csv_doc.tables_markdown) == 1

    json_file = tmp_path / "nota.json"
    json_file.write_text('{"empresa": "Prospéctica", "pais": "co"}', encoding="utf-8")
    json_doc = MultimodalExtractor.extract(str(json_file))
    assert "Prospéctica" in json_doc.text

    docx_file = tmp_path / "brief.docx"
    with zipfile.ZipFile(docx_file, "w") as zf:
        zf.writestr(
            "word/document.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body><w:p><w:r><w:t>Brief de mercado Colombia</w:t></w:r></w:p></w:body>"
            "</w:document>",
        )
    docx_doc = MultimodalExtractor.extract(str(docx_file))
    assert "Brief de mercado Colombia" in docx_doc.text
