"""Local SQLite analysis history, with immutable report and chart snapshots."""
# %% Save and retrieve portfolio analysis snapshots
import json
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo
from plotly.utils import PlotlyJSONEncoder
from risk_core import utc_now, UserError, risk_report


class ReportHistory:
    def __init__(self, store):
        self.store = store
        with store.connect() as connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS analysis_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, created_at TEXT NOT NULL,
                source TEXT NOT NULL, start_date TEXT NOT NULL, end_date TEXT NOT NULL,
                snapshot_json TEXT NOT NULL)"""
            )

    def prepare(self, result, parameters=None, views=None):
        """Build an in-memory snapshot. This method never inserts a history row."""
        snapshot = {
            "assets": list(result["weights"].index),
            "weights": result["weights"].to_dict(),
            "capital": result["total"],
            "holdings": [
                {
                    "asset": ident.split("|")[0],
                    "amount": float(weight * result["total"]),
                    "weight": float(weight),
                }
                for ident, weight in result["weights"].items()
            ],
            "requested_period": list(result.get("requested_period", ())),
            "parameters": parameters or {},
            "metrics": {
                key: result["risk"][key] for key in ("cumulative_return", "annual_volatility", "max_drawdown")
            },
            "personal_report": result["report"],
            "professional_report": None,
            "views": views or {},
            "wealth": {
                "dates": [day.strftime("%Y-%m-%d") for day in result["risk"]["wealth"].index],
                "values": result["risk"]["wealth"].tolist(),
            },
            "price_basis": result.get("price_basis", ""),
            "audit": result["audit"].to_dict("records"),
        }
        snapshot["professional_report"] = risk_report(result, "professional")
        prepared = {
            "default_name": " / ".join(result["weights"].index.str.split("|").str[0]),
            "run_id": utc_now(),
            "source": result.get("provider", ""),
            "start_date": result["prices"].index[0].strftime("%Y-%m-%d"),
            "end_date": result["prices"].index[-1].strftime("%Y-%m-%d"),
            "snapshot": snapshot,
        }
        return json.loads(json.dumps(prepared, cls=PlotlyJSONEncoder))

    def save_prepared(self, prepared, name=""):
        """Persist only when explicitly called by the user's Save action."""
        name = (name or "").strip()[:80] or prepared["default_name"]
        with self.store.connect() as connection:
            cursor = connection.execute(
                "INSERT INTO analysis_history(name,created_at,source,start_date,end_date,snapshot_json) VALUES (?,?,?,?,?,?)",
                (
                    name,
                    utc_now(),
                    prepared["source"],
                    prepared["start_date"],
                    prepared["end_date"],
                    json.dumps(prepared["snapshot"], cls=PlotlyJSONEncoder),
                ),
            )
            return cursor.lastrowid

    def save(self, result, name="", parameters=None, views=None):
        return self.save_prepared(self.prepare(result, parameters, views), name)

    def list(self):
        with self.store.connect() as connection:
            connection.row_factory = sqlite3.Row
            return [
                dict(row)
                for row in connection.execute(
                    "SELECT id,name,created_at,source,start_date,end_date FROM analysis_history ORDER BY id DESC LIMIT 100"
                )
            ]

    def get(self, ident):
        with self.store.connect() as connection:
            connection.row_factory = sqlite3.Row
            row = connection.execute("SELECT * FROM analysis_history WHERE id=?", (ident,)).fetchone()
        if row is None:
            raise UserError("That saved report could not be found.")
        record = dict(row)
        record["snapshot"] = json.loads(record.pop("snapshot_json"))
        return record


def history_label(record):
    timestamp = (
        datetime.fromisoformat(record["created_at"])
        .astimezone(ZoneInfo("America/New_York"))
        .strftime("%b %d, %Y %H:%M ET")
    )
    return f"#{record['id']} · {record['name']} · {timestamp} · {record['start_date']}–{record['end_date']}"
