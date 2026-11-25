from types import SimpleNamespace

import pandas as pd

from frontend.app import _build_topo_24h_markdown, detect_document_format


def test_detect_document_format_for_pdf():
    uploaded_file = SimpleNamespace(name="notes.pdf")

    file_type, label = detect_document_format(uploaded_file)

    assert file_type == "pdf"
    assert label == "Detected Format: PDF Document"


def test_detect_document_format_for_image():
    uploaded_file = SimpleNamespace(name="scan.jpg")

    file_type, label = detect_document_format(uploaded_file)

    assert file_type == "image"
    assert label == "Detected Format: JPEG Image"


def test_detect_document_format_for_workforce_workbook():
    uploaded_file = SimpleNamespace(name="workforce.xlsx")

    file_type, label = detect_document_format(uploaded_file)

    assert file_type == "xlsx"
    assert label == "Detected Format: Excel Workforce Workbook"


def test_topo_orders_departments_per_date_without_changing_quarts_or_data():
    departments = [
        "Autre Z", "ECG", "ACUR/GDL", "URG", "CDJ", "SIC",
        "8e", "6e", "7e", "4e", "Autre A",
    ]
    rows = [
        {"Date": date, "Département": department, "Catégorie": "Inf", "Écart": -1}
        for date in ("2026-09-22", "2026-09-21")
        for department in departments
    ]
    rows.extend([
        {"Date": "2026-09-21", "Département": "4e", "Catégorie": "AA", "Écart": 2},
        {"Date": "2026-09-21", "Département": "4e", "Catégorie": "Inf", "Écart": -2},
        {"Date": "2026-09-21", "Département": "Sans écart", "Catégorie": "Inf", "Écart": 0},
    ])
    frame = pd.DataFrame(rows)
    original = frame.copy(deep=True)
    quart_frames = {"NUIT": frame, "SOIR": frame, "JOUR": frame}

    report = _build_topo_24h_markdown(quart_frames)

    assert [part.split("\n", 1)[0] for part in report.split("# QUART DE ")[1:]] == [
        "JOUR", "SOIR", "NUIT"
    ]
    expected_order = [
        "4e", "7e", "6e", "8e", "SIC", "CDJ", "URG", "ECG", "ACUR/GDL",
    ]
    for section in report.split("# QUART DE ")[1:]:
        assert section.index("### 21-09-2026") < section.index("### 22-09-2026")
        for date_section in section.split("### ")[1:]:
            labels = [
                line.split("**")[1]
                for line in date_section.splitlines()
                if line.startswith("- **")
            ]
            assert labels[:9] == expected_order
            assert set(labels[9:]) == {"Autre Z", "Autre A"}
            assert len(labels) == 11
        assert "- **4e** : (AA: +2, Inf: -3)" in section
        assert "Sans écart" not in section
    pd.testing.assert_frame_equal(frame, original)


def test_topo_orders_department_name_variants_without_rewriting_them():
    frame = pd.DataFrame([
        {"Date": "2026-09-21", "Département": department, "Catégorie": "PAB", "Écart": 1}
        for department in ("Inconnu", " acur / gdl ", "ecg", " 4E ")
    ])

    report = _build_topo_24h_markdown({"JOUR": frame})

    labels = [
        line.split("**")[1] for line in report.splitlines() if line.startswith("- **")
    ]
    assert labels == [" 4E ", "ecg", " acur / gdl ", "Inconnu"]
