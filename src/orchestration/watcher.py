"""Surveillance locale des dépôts PDF (mode corpus, sans dépendance supplémentaire)."""
from pathlib import Path
import logging
import time

logger = logging.getLogger(__name__)
DEFAULT_DIRECTORY = Path(__file__).resolve().parents[2] / "data/raw/pdf"


def process_cg(path):
    from src.orchestration import workflow
    return workflow.process_cg(path)


class PDFWatcher:
    def __init__(self, directory=DEFAULT_DIRECTORY):
        self.directory = Path(directory)
        self.observed = {}
        self.attempted = {}

    def scan_once(self):
        """Traite un fichier après deux observations identiques taille/mtime."""
        self.directory.mkdir(parents=True, exist_ok=True)
        current = {}
        for path in sorted(self.directory.iterdir()):
            try:
                if not path.is_file() or path.suffix.lower() != ".pdf":
                    continue
                stat = path.stat()
            except OSError:
                continue
            signature = (stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
            current[path] = signature
            if not stat.st_size or self.observed.get(path) != signature:
                continue
            if self.attempted.get(path) == signature:
                continue
            self.attempted[path] = signature
            try:
                result = process_cg(path)
                logger.info("CG traitée : %s (%s)", path.name, result.statut)
            except Exception:
                logger.exception("Échec du traitement de %s ; redéposer pour réessayer", path.name)
        self.observed = current
        self.attempted = {p: sig for p, sig in self.attempted.items() if p in current}

    def run(self, interval=2.0):
        if interval <= 0:
            raise ValueError("interval doit être positif")
        while True:
            self.scan_once()
            time.sleep(interval)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    try:
        PDFWatcher().run()
    except KeyboardInterrupt:
        logger.info("Watcher arrêté")
