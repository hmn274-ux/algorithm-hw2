"""Compare separate-chaining and linear-probing search costs."""

import csv
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.hash_table import HashTable, LinearHashTable

CAPACITY = 4093
LOAD_FACTORS = tuple(step / 10 for step in range(1, 10))
RANDOM_SEED = 2026
OUTPUT_DIRECTORY = Path(__file__).resolve().parent
CSV_PATH = OUTPUT_DIRECTORY / "results.csv"
SVG_PATH = OUTPUT_DIRECTORY / "probe_experiment.svg"


def _random_url(generator):
    host = generator.getrandbits(64)
    path = generator.getrandbits(64)
    return f"https://{host:016x}.example/{path:016x}"


def _unique_url(table, generator):
    url = _random_url(generator)
    while url in table:
        url = _random_url(generator)
    return url


def _measure(table_class, target_alpha, generator):
    table = table_class(initial_capacity=CAPACITY, max_load=None)
    entry_count = round(CAPACITY * target_alpha)
    inserted_urls = []
    for _ in range(entry_count):
        url = _unique_url(table, generator)
        table[url] = True
        inserted_urls.append(url)

    successful = sum(table.probe_count(url) for url in inserted_urls) / entry_count

    miss_count = max(1000, entry_count)
    unsuccessful = 0
    for _ in range(miss_count):
        url = _unique_url(table, generator)
        unsuccessful += table.probe_count(url)
    unsuccessful /= miss_count
    actual_alpha = len(table) / table.capacity

    if table_class is HashTable:
        successful_theory = 1 + actual_alpha / 2
        unsuccessful_theory = actual_alpha
    else:
        successful_theory = (
            (1 + 1 / (1 - actual_alpha)) / 2
        )
        unsuccessful_theory = (
            (1 + 1 / (1 - actual_alpha) ** 2) / 2
        )
    return actual_alpha, successful, successful_theory, unsuccessful, unsuccessful_theory


def main():
    generator = random.Random(RANDOM_SEED)
    rows = []
    for alpha in LOAD_FACTORS:
        chain_values = _measure(HashTable, alpha, generator)
        linear_values = _measure(LinearHashTable, alpha, generator)
        rows.append({
            "target_alpha": alpha,
            "chain_actual_alpha": chain_values[0],
            "chain_successful": chain_values[1],
            "chain_successful_theory": chain_values[2],
            "chain_unsuccessful": chain_values[3],
            "chain_unsuccessful_theory": chain_values[4],
            "linear_actual_alpha": linear_values[0],
            "linear_successful": linear_values[1],
            "linear_successful_theory": linear_values[2],
            "linear_unsuccessful": linear_values[3],
            "linear_unsuccessful_theory": linear_values[4],
        })

    fields = tuple(rows[0].keys())
    with CSV_PATH.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({
                key: f"{value:.6f}" if isinstance(value, float) else value
                for key, value in row.items()
            })

    _write_svg(rows)
    print("alpha | chaining success/theory | linear success/theory")
    for row in rows:
        print(
            f"{row['target_alpha']:.1f} | "
            f"{row['chain_successful']:.3f}/{row['chain_successful_theory']:.3f} | "
            f"{row['linear_successful']:.3f}/{row['linear_successful_theory']:.3f}"
        )
    print(f"\nCSV: {CSV_PATH}")
    print(f"SVG: {SVG_PATH}")


def _write_svg(rows):
    width, height = 1000, 560
    left, top = 80, 70
    plot_width, plot_height = 700, 410
    right, bottom = left + plot_width, top + plot_height
    fields = (
        "chain_successful",
        "chain_successful_theory",
        "chain_unsuccessful",
        "chain_unsuccessful_theory",
        "linear_successful",
        "linear_successful_theory",
        "linear_unsuccessful",
        "linear_unsuccessful_theory",
    )
    y_limit = max(10, int(max(row[field] for row in rows for field in fields)) + 2)

    def x(alpha):
        return left + (alpha - 0.1) / 0.8 * plot_width

    def y(value):
        return bottom - value / y_limit * plot_height

    series = (
        ("chain_successful", "Chaining successful", "#2563eb", ""),
        ("chain_successful_theory", "Chaining success theory", "#60a5fa", "8 5"),
        ("chain_unsuccessful", "Chaining unsuccessful", "#059669", ""),
        ("chain_unsuccessful_theory", "Chaining miss theory", "#34d399", "8 5"),
        ("linear_successful", "Linear successful", "#dc2626", ""),
        ("linear_successful_theory", "Linear success theory", "#f97316", "8 5"),
        ("linear_unsuccessful", "Linear unsuccessful", "#7c3aed", ""),
        ("linear_unsuccessful_theory", "Linear miss theory", "#a78bfa", "8 5"),
    )
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<text x="80" y="35" font-family="sans-serif" font-size="20">'
        "Search costs: chaining vs linear probing</text>",
        f'<line x1="{left}" y1="{bottom}" x2="{right}" y2="{bottom}" stroke="#111827"/>',
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{bottom}" stroke="#111827"/>',
        f'<text x="{left + plot_width / 2}" y="{height - 18}" text-anchor="middle">'
        "Load factor</text>",
    ]
    for tick in range(0, y_limit + 1, max(1, y_limit // 10)):
        yy = y(tick)
        parts.append(
            f'<line x1="{left}" y1="{yy:.2f}" x2="{right}" y2="{yy:.2f}" stroke="#e5e7eb"/>'
        )
        parts.append(
            f'<text x="{left - 12}" y="{yy + 4:.2f}" text-anchor="end">{tick}</text>'
        )
    for alpha in LOAD_FACTORS:
        xx = x(alpha)
        parts.append(
            f'<text x="{xx:.2f}" y="{bottom + 24}" text-anchor="middle">{alpha:.1f}</text>'
        )

    for index, (field, label, color, dash) in enumerate(series):
        points = [(x(row["target_alpha"]), y(row[field])) for row in rows]
        point_string = " ".join(f"{xx:.2f},{yy:.2f}" for xx, yy in points)
        dash_attribute = f' stroke-dasharray="{dash}"' if dash else ""
        parts.append(
            f'<polyline points="{point_string}" fill="none" stroke="{color}" '
            f'stroke-width="2"{dash_attribute}/>'
        )
        legend_y = top + 20 + index * 24
        parts.append(
            f'<line x1="{right + 24}" y1="{legend_y}" x2="{right + 58}" '
            f'y2="{legend_y}" stroke="{color}" stroke-width="2"{dash_attribute}/>'
        )
        parts.append(
            f'<text x="{right + 66}" y="{legend_y + 4}" font-size="11">{label}</text>'
        )
    parts.append("</svg>")
    SVG_PATH.write_text("\n".join(parts) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
