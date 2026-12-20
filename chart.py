"""Render signed differences between the final first and second candidates."""
from html import escape


def draw(db, target):
    rows = db.execute("""SELECT * FROM contests WHERE evm_leader <> winner
                         ORDER BY closeness_rank""").fetchall()
    if not rows:
        raise ValueError("Review the published comparison against this release")
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{140+208*len(rows)}" '
        f'viewBox="0 0 960 {140+208*len(rows)}" role="img" aria-labelledby="title">',
        '<title id="title">Races where the electronic vote leader differs from the winner</title>',
        '<rect width="100%" height="100%" fill="#F3F7F8" rx="12"/>',
        '<g font-family="DejaVu Sans, Arial, sans-serif">',
    ]

    def label(x, y, value, size=17, color="#163040", weight=400, anchor="start"):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
                     f'font-weight="{weight}" text-anchor="{anchor}">{escape(value)}</text>')

    def bar(x, y, width, height, color):
        parts.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="{color}"/>')

    label(32, 37, "LOK SABHA   /   2024                                      VOTES   ·   WINNER MINUS RUNNER-UP",
          15, "#395867", 700)
    label(31, 75, "Where electronic and final leads differed", 29, weight=700)
    for i, row in enumerate(rows):
        y = 96 + 208 * i
        bar(24, y, 912, 192, "#FFFFFF")
        label(44, y + 37, row["constituency"], 23, weight=700)
        label(911, y + 37, row["state"], 18, "#395867", anchor="end")
        origin = 358
        bar(origin, y + 56, 1, 118, "#8EA4AC")
        scale = 402 / row["postal_gap"]
        items = [("Electronic", "evm_gap", "#81566B"),
                 ("Postal", "postal_gap", "#087A72"), ("Final margin", "margin", "#163040")]
        for index, (name, key, color) in enumerate(items):
            value = row[key]
            center = y + 75 + index * 40
            label(45, center + 6, name, 17, weight=700 if index == 2 else 400)
            width = round(abs(value) * scale, 2)
            x = origin if value > 0 else origin - width
            bar(x, center - 9, width, 18, color)
            label(907, center + 6, f"{value:+,}".replace("-", "−"), 19, color, 700, "end")
    label(31, 119 + 208 * len(rows),
          "Each panel has its own scale. Negative values mean the final winner trailed on that method.",
          16, "#395867")
    target.write_text("\n".join(parts + ["</g></svg>"]) + "\n", encoding="utf-8")
