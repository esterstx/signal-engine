import csv
import math
from datetime import date
from statistics import median


def detect_anomalies(rows, window=7, threshold=0.4):
    if window < 2 or not 0 < threshold < 1:
        raise ValueError("Janela >= 2 e limiar entre 0 e 1.")
    points = sorted((date.fromisoformat(day), float(value)) for day, value in rows)
    if len({day for day, _ in points}) != len(points):
        raise ValueError("Datas duplicadas; agregue a série antes de analisar.")
    if any(not math.isfinite(value) or value < 0 for _, value in points):
        raise ValueError("A métrica deve ser finita e não negativa.")
    findings = []
    for index in range(window, len(points)):
        day, value = points[index]
        baseline = median(v for _, v in points[index-window:index])
        if baseline == 0:
            continue
        change = (value - baseline) / baseline
        if abs(change) >= threshold:
            findings.append({"date": day.isoformat(), "value": value, "baseline": baseline,
                             "change_pct": round(change * 100, 2),
                             "direction": "drop" if change < 0 else "increase"})
    return findings


def audit_series(path, window=7, threshold=0.4):
    with open(path, encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not {"date", "value"}.issubset(reader.fieldnames or []):
            raise ValueError("CSV deve conter date e value.")
        rows = [(row["date"], row["value"]) for row in reader]
    return {"observations": len(rows), "window": window, "threshold": threshold,
            "findings": detect_anomalies(rows, window, threshold),
            "scope": "Mediana móvel das observações anteriores; não ajusta sazonalidade nem intervalos ausentes."}
