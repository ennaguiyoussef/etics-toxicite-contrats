from types import SimpleNamespace
from unittest.mock import Mock

from src.orchestration import watcher


def test_depot_pdf_une_seule_fois(tmp_path, monkeypatch):
    process = Mock(return_value=SimpleNamespace(statut="cg_analysee"))
    monkeypatch.setattr(watcher, "process_cg", process)
    monitor = watcher.PDFWatcher(tmp_path)
    monitor.scan_once()
    pdf = tmp_path / "CG.PDF"
    pdf.write_bytes(b"%PDF-1.4")
    (tmp_path / "notes.txt").write_text("ignorer")
    monitor.scan_once()
    process.assert_not_called()
    monitor.scan_once()
    monitor.scan_once()
    process.assert_called_once_with(pdf)


def test_fichier_en_cours_de_copie(tmp_path, monkeypatch):
    process = Mock(return_value=SimpleNamespace(statut="cg_analysee"))
    monkeypatch.setattr(watcher, "process_cg", process)
    monitor = watcher.PDFWatcher(tmp_path)
    pdf = tmp_path / "cg.pdf"
    pdf.write_bytes(b"%PDF")
    monitor.scan_once()
    pdf.write_bytes(b"%PDF-1.4 contenu")
    monitor.scan_once()
    process.assert_not_called()
    monitor.scan_once()
    process.assert_called_once_with(pdf)


def test_echec_ne_bloque_pas_les_autres(tmp_path, monkeypatch):
    bad, good = tmp_path / "a.pdf", tmp_path / "b.pdf"
    for path in (bad, good):
        path.write_bytes(b"%PDF-1.4")
    process = Mock(side_effect=[ValueError("PDF invalide"), SimpleNamespace(statut="cg_analysee")])
    monkeypatch.setattr(watcher, "process_cg", process)
    monitor = watcher.PDFWatcher(tmp_path)
    monitor.scan_once()
    monitor.scan_once()
    monitor.scan_once()
    assert [c.args[0] for c in process.call_args_list] == [bad, good]
