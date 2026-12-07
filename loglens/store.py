import json
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .schemas import Analysis, CaseMatch


def now() -> str:
    return datetime.now(UTC).isoformat()


class Store:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS analyses (
                    id TEXT PRIMARY KEY, created_at TEXT NOT NULL, body TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS cases (
                    id TEXT PRIMARY KEY, title TEXT NOT NULL, signature TEXT NOT NULL,
                    resolution TEXT NOT NULL, source TEXT NOT NULL,
                    incident_id TEXT UNIQUE
                );
            """)
            seeds = json.loads((Path(__file__).parent / "data" / "cases.json").read_text())
            for case in seeds:
                db.execute(
                    "INSERT OR IGNORE INTO cases VALUES (?, ?, ?, ?, 'demo', NULL)",
                    (case["id"], case["title"], case["signature"], case["resolution"]),
                )

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def save(self, analysis: Analysis):
        with self.connect() as db:
            db.execute(
                "INSERT INTO analyses VALUES (?, ?, ?)",
                (
                    analysis.id,
                    analysis.created_at,
                    analysis.model_dump_json(),
                ),
            )

    def get(self, analysis_id: str) -> Analysis | None:
        with self.connect() as db:
            row = db.execute("SELECT body FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
        return Analysis.model_validate_json(row[0]) if row else None

    def history(self):
        with self.connect() as db:
            rows = db.execute(
                "SELECT body FROM analyses ORDER BY created_at DESC LIMIT 30"
            ).fetchall()
        return [
            {
                "id": a.id,
                "filename": a.filename,
                "created_at": a.created_at,
                "incidents": len(a.incidents),
                "occurrences": sum(i.occurrences for i in a.incidents),
            }
            for a in (Analysis.model_validate_json(row[0]) for row in rows)
        ]

    def cases(self):
        with self.connect() as db:
            return [dict(r) for r in db.execute("SELECT * FROM cases ORDER BY source DESC, title")]

    def search(self, query: str, limit: int = 3) -> list[CaseMatch]:
        if not query.strip():
            return []
        cases = self.cases()
        if not cases:
            return []
        docs = [f"{c['title']} {c['signature']} {c['resolution']}" for c in cases]
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
        try:
            matrix = vectorizer.fit_transform(docs)
            scores = cosine_similarity(vectorizer.transform([query]), matrix)[0]
        except ValueError:
            return []
        ranked = sorted(zip(cases, scores, strict=True), key=lambda item: item[1], reverse=True)
        return [
            CaseMatch(
                id=c["id"],
                title=c["title"],
                resolution=c["resolution"],
                source=c["source"],
                similarity=round(float(score), 3),
            )
            for c, score in ranked[:limit]
            if score >= 0.08
        ]

    def resolve(self, analysis_id: str, incident_id: str, resolution: str):
        # Read, edit and save in one transaction to avoid overwriting concurrent resolutions.
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT body FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
            if not row:
                return None
            analysis = Analysis.model_validate_json(row[0])
            incident = next((i for i in analysis.incidents if i.id == incident_id), None)
            if incident is None:
                return None
            incident.resolution = resolution
            db.execute(
                "UPDATE analyses SET body = ? WHERE id = ?",
                (
                    analysis.model_dump_json(),
                    analysis_id,
                ),
            )
            db.execute(
                """
                INSERT INTO cases VALUES (?, ?, ?, ?, 'user', ?)
                ON CONFLICT(incident_id) DO UPDATE SET resolution = excluded.resolution
            """,
                (
                    uuid4().hex,
                    f"{incident.kind}: {incident.message}"[:240],
                    f"{incident.kind} {incident.message}",
                    resolution,
                    incident.id,
                ),
            )
        return analysis
