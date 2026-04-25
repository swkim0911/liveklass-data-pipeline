from __future__ import annotations

import argparse
import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mysql.connector


EVENT_TYPE_LABELS = {
    "course_detail_view": "Detail View",
    "preview_play": "Preview Play",
    "purchase": "Purchase",
    "system_error": "System Error",
}

ERROR_STAGE_LABELS = {
    "detail_load": "Content Load",
    "preview_play": "Preview Play",
    "internal": "Internal",
    "unknown": "Unknown",
}

PURCHASE_PATH_LABELS = {
    "after_preview": "After Preview",
    "direct_purchase": "Direct Purchase",
}

COLORS = {
    "blue": "#4E79A7",
    "orange": "#F28E2B",
    "green": "#59A14F",
    "red": "#E15759",
    "teal": "#76B7B2",
    "purple": "#B07AA1",
}


def configure_matplotlib() -> None:
    plt.rcParams["font.family"] = ["DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["figure.facecolor"] = "white"
    plt.rcParams["axes.facecolor"] = "white"
    plt.rcParams["font.size"] = 11
    plt.rcParams["axes.titlesize"] = 16
    plt.rcParams["axes.labelsize"] = 12


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate chart images from MySQL results.")
    parser.add_argument("--host", default=os.getenv("MYSQL_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("MYSQL_PORT", "3306")))
    parser.add_argument("--user", default=os.getenv("MYSQL_USER", "root"))
    parser.add_argument("--password", default=os.getenv("MYSQL_PASSWORD", ""))
    parser.add_argument("--database", default=os.getenv("MYSQL_DATABASE", "liveklass"))
    parser.add_argument("--output-dir", default="output/charts")
    parser.add_argument("--queries-dir", default="queries")
    return parser.parse_args()


def mysql_connection(args: argparse.Namespace) -> mysql.connector.MySQLConnection:
    return mysql.connector.connect(
        host=args.host,
        port=args.port,
        user=args.user,
        password=args.password,
        database=args.database,
    )


def fetch_all(cursor: mysql.connector.cursor.MySQLCursor, query: str) -> list[tuple]:
    cursor.execute(query)
    return cursor.fetchall()


def read_sql(path: Path) -> str:
    # SQL 파일을 읽어 단일 구문 문자열로 반환한다. 끝의 세미콜론은 제거한다.
    return path.read_text(encoding="utf-8").strip().rstrip(";")


def read_sql_statements(path: Path) -> list[str]:
    # 여러 구문이 담긴 SQL 파일을 세미콜론 단위로 분리해 반환한다.
    content = path.read_text(encoding="utf-8")
    return [s.strip() for s in content.split(";") if s.strip()]


def add_count_labels_to_barh(ax: plt.Axes, values: list[int]) -> None:
    max_value = max(values) if values else 0
    offset = max(max_value * 0.015, 1)
    for index, value in enumerate(values):
        ax.text(value + offset, index, f"{value:,}", va="center", fontsize=11)


def save_event_type_chart(rows: list[tuple], output_dir: Path) -> None:
    labels = [EVENT_TYPE_LABELS.get(row[0], row[0]) for row in rows]
    values = [row[1] for row in rows]
    colors = [COLORS["blue"], COLORS["orange"], COLORS["green"], COLORS["red"]]
    total = sum(values) or 1

    fig, ax = plt.subplots(figsize=(8, 6))
    wedges, _ = ax.pie(
        values,
        startangle=90,
        colors=colors[: len(values)],
        wedgeprops={"width": 0.42, "edgecolor": "white"},
    )

    legend_labels = [
        f"{label}: {value:,} ({value / total * 100:.1f}%)"
        for label, value in zip(labels, values)
    ]
    ax.legend(
        wedges,
        legend_labels,
        title="Event Type",
        loc="center left",
        bbox_to_anchor=(1.02, 0.5),
        frameon=False,
    )
    ax.text(0, 0.07, "Total\nEvents", ha="center", va="center", fontsize=13, fontweight="bold")
    ax.text(0, -0.13, f"{total:,}", ha="center", va="center", fontsize=18, fontweight="bold")
    ax.set_title("Event Distribution", pad=18)
    fig.tight_layout()
    fig.savefig(output_dir / "event_type_counts.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def save_funnel_chart(row: tuple, output_dir: Path) -> None:
    # 파일의 쿼리가 추가 컬럼(preview_rate, purchase_rate)을 포함하므로 인덱스로 접근한다.
    detail_views, preview_plays, purchases = row[0], row[1], row[2]
    stages = ["Detail View", "Preview Play", "Purchase"]
    values = [detail_views, preview_plays, purchases]
    colors = [COLORS["blue"], COLORS["orange"], COLORS["green"]]

    fig, ax = plt.subplots(figsize=(10, 5.8))
    bars = ax.barh(stages, values, color=colors, height=0.62)
    ax.invert_yaxis()
    ax.set_title("Funnel Conversion", pad=16)
    ax.set_xlabel("Event Count")
    ax.grid(axis="x", linestyle="--", alpha=0.25)

    for idx, (bar, value) in enumerate(zip(bars, values)):
        rate = 100.0 if idx == 0 or detail_views == 0 else value / detail_views * 100
        ax.text(
            value * 0.5,
            bar.get_y() + bar.get_height() / 2,
            f"{value:,}\n({rate:.1f}%)",
            ha="center",
            va="center",
            color="white",
            fontweight="bold",
            fontsize=11,
        )

    fig.text(
        0.13,
        0.02,
        "Detail View is used as the baseline for preview and purchase conversion.",
        fontsize=10,
        color="#555555",
    )
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(output_dir / "funnel_conversion.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def save_purchase_path_chart(rows: list[tuple], output_dir: Path) -> None:
    counts_by_key = {row[0]: row[1] for row in rows}
    labels = ["After Preview", "Direct Purchase"]
    values = [
        counts_by_key.get("after_preview", 0),
        counts_by_key.get("direct_purchase", 0),
    ]
    total = sum(values) or 1

    fig, ax = plt.subplots(figsize=(8.8, 3.8))
    left = 0
    colors = [COLORS["green"], COLORS["red"]]

    for label, value, color in zip(labels, values, colors):
        ax.barh(["Purchase Path"], [value], left=left, color=color, height=0.48, label=label)
        share = value / total * 100
        ax.text(
            left + value / 2,
            0,
            f"{label}\n{value:,} ({share:.1f}%)",
            ha="center",
            va="center",
            color="white",
            fontweight="bold",
            fontsize=11,
        )
        left += value

    ax.set_xlim(0, total)
    ax.set_title("Purchase Path Comparison", pad=16)
    ax.set_xlabel("Purchase Count")
    ax.set_yticks([])
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2, frameon=False)
    ax.grid(False)
    for spine in ax.spines.values():
        spine.set_visible(False)

    fig.text(
        0.13,
        0.02,
        "Purchases are split by whether the session included a preview play before purchase.",
        fontsize=10,
        color="#555555",
    )
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(output_dir / "purchase_path_comparison.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def save_error_stage_chart(rows: list[tuple], output_dir: Path, error_ratio: float = 0.0) -> None:
    labels = [ERROR_STAGE_LABELS.get(row[0], row[0]) for row in rows]
    values = [row[1] for row in rows]
    y_positions = list(range(len(labels)))

    fig, ax = plt.subplots(figsize=(9.5, 5.5))
    ax.hlines(y_positions, [0], values, color=COLORS["red"], linewidth=3, alpha=0.35)
    ax.scatter(values, y_positions, color=COLORS["red"], s=130, zorder=3)
    ax.set_yticks(y_positions)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_title("Error Count by Stage", pad=16)
    ax.set_xlabel("Error Count")
    ax.grid(axis="x", linestyle="--", alpha=0.25)
    ax.tick_params(axis="y", length=0)
    add_count_labels_to_barh(ax, values)

    for spine in ["top", "right", "left"]:
        ax.spines[spine].set_visible(False)

    fig.text(
        0.13,
        0.02,
        f"Error rate: {error_ratio}% of all events. Grouped by the stage where the problem occurred.",
        fontsize=10,
        color="#555555",
    )
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(output_dir / "error_stage_counts.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    configure_matplotlib()

    queries_dir = Path(args.queries_dir)
    connection = mysql_connection(args)
    cursor = connection.cursor()

    try:
        event_type_rows = fetch_all(cursor, read_sql(queries_dir / "event_type_counts.sql"))
        funnel_rows = fetch_all(cursor, read_sql(queries_dir / "funnel_conversion.sql"))
        purchase_path_rows = fetch_all(cursor, read_sql(queries_dir / "purchase_path_comparison.sql"))

        # error_analysis.sql은 두 개의 구문을 포함한다. 첫 번째는 비율, 두 번째는 단계별 건수다.
        error_statements = read_sql_statements(queries_dir / "error_analysis.sql")
        error_ratio_rows = fetch_all(cursor, error_statements[0])
        error_stage_rows = fetch_all(cursor, error_statements[1])

        save_event_type_chart(event_type_rows, output_dir)
        if funnel_rows:
            save_funnel_chart(funnel_rows[0], output_dir)
        if purchase_path_rows:
            save_purchase_path_chart(purchase_path_rows, output_dir)

        error_ratio = float(error_ratio_rows[0][0]) if error_ratio_rows else 0.0
        if error_stage_rows:
            save_error_stage_chart(error_stage_rows, output_dir, error_ratio)

        print(f"Saved chart images to: {output_dir}")
    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    main()
