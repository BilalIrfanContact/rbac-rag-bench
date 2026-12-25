"""Work out where the beads go so that 330 of them read as "330". Writes site/shapes.json.

    PYTHONPATH=. uv run python site/shapes.py    # takes a minute or so, and needs Google Chrome

Only needed when a big number on the page changes. Chrome draws each number in the page's own font,
then the beads are spread evenly over the digits.
"""

import base64
import html
import json
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from build import SITE, secrets_story, story
from build_next import numbers
from scipy.ndimage import distance_transform_edt, maximum_filter
from scipy.spatial import cKDTree

WIDTH, HEIGHT = 560, 460
STRETCHES = ("1", "1.55")  # digit height, for wide screens and for phones
FEW = 40  # with fewer beads than this, taller digits fall apart, so phones get the wide ones too
GAP = 2.04  # distance between bead centres, in radii; 2 would touch

DRAW = """<pre></pre><script>
const font = new FontFace("F", "url(data:font/woff2;base64,FONT)", {weight: "300 900"});
font.load().then(() => {
  document.fonts.add(font);
  const drawn = JOBS.map(([text, stretch]) => {
    const canvas = document.createElement("canvas");
    [canvas.width, canvas.height] = [WIDTH, HEIGHT];
    const g = canvas.getContext("2d", {willReadFrequently: true});
    [g.font, g.textAlign, g.letterSpacing] = ["800 260px F", "center", "4px"];
    g.scale(1, stretch);
    g.fillText(text, 282, 230);
    return Array.from(g.getImageData(0, 0, WIDTH, HEIGHT).data)
      .filter((_, i) => i % 4 === 3).map(alpha => +(alpha > 127)).join("");
  });
  document.querySelector("pre").textContent = drawn.join(" ");
});
</script>"""


def draw(jobs: list[tuple[str, str]]) -> list[np.ndarray]:
    """Which pixels each (text, stretch) covers."""
    font = base64.b64encode((SITE / "font" / "figtree.woff2").read_bytes()).decode()
    page = DRAW.replace("JOBS", json.dumps([[text, float(stretch)] for text, stretch in jobs]))
    page = page.replace("WIDTH", str(WIDTH)).replace("HEIGHT", str(HEIGHT)).replace("FONT", font)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "draw.html"
        path.write_text(page)
        command = ["google-chrome", "--headless=new", f"--user-data-dir={folder}/profile"]
        command += ["--virtual-time-budget=10000", "--dump-dom", path.as_uri()]
        shown = subprocess.run(command, capture_output=True, text=True, check=True, timeout=60)
    drawn = re.search(r"<pre>([01 ]+)</pre>", html.unescape(shown.stdout))
    if drawn is None:
        raise RuntimeError("Chrome drew nothing")
    return [
        np.array(list(bits), "U1").reshape(HEIGHT, WIDTH) == "1" for bits in drawn[1].split()
    ]


def spread(mask: np.ndarray, count: int) -> np.ndarray:
    """`count` evenly spaced points inside the mask, centred, in units of one bead's radius."""
    # Sized by area, so a bead is equally big in every number.
    radius = np.sqrt(mask.sum() / count / (4 * 0.866 * 1.10))
    depth = distance_transform_edt(mask)
    # Bead centres stay this far inside the digits; few beads are big, so they may go nearer.
    margin = radius * (0.8 if count < 200 else 0.92)
    inside = depth >= np.minimum(margin, 0.98 * maximum_filter(depth, int(radius * 3)))
    pixels = np.argwhere(mask)[:, ::-1].astype(float)
    allowed = np.argwhere(inside)[:, ::-1].astype(float)
    nearest_allowed = cKDTree(allowed)

    # Start along a snake through the digits, then move each point to the middle of its area.
    line = np.floor(pixels[:, 1] / (radius * 1.8))
    snake = np.lexsort((np.where(line % 2 == 0, pixels[:, 0], -pixels[:, 0]), line))
    pixels = pixels[snake]
    points = pixels[np.linspace(0, len(pixels) - 1, count).astype(int)]
    points = points + np.random.default_rng(3).random((count, 2))
    for turn in range(150):
        owner = cKDTree(points).query(pixels)[1]
        owned = np.bincount(owner, minlength=count)
        middle = np.stack(
            [np.bincount(owner, pixels[:, axis], count) / np.maximum(owned, 1) for axis in (0, 1)],
            axis=1,
        )
        step = (middle - points) * (1.6 if turn < 120 else 1)
        points = np.where(owned[:, None] > 0, points + step, points)

    # Push apart beads that still overlap, and pull back the ones pushed out of the digits.
    for turn in range(500):
        pairs = cKDTree(points).query_pairs(GAP * radius, output_type="ndarray")
        if len(pairs):
            apart = points[pairs[:, 0]] - points[pairs[:, 1]]
            distance = np.hypot(*apart.T) + 1e-6
            strength = (0.4 if turn < 350 else 0.25) / 1.6
            push = (apart / distance[:, None]) * (GAP * radius - distance)[:, None] * strength
            np.add.at(points, pairs[:, 0], push)
            np.add.at(points, pairs[:, 1], -push)
        outside, closest = nearest_allowed.query(points)
        points = np.where((outside > 0.8)[:, None], allowed[closest], points)

    edges = np.argwhere(mask)
    centre = ((edges.min(0) + edges.max(0)) / 2)[::-1]
    return (points - centre) / radius


def main() -> None:
    beads = {text: int(flags.sum()) for text, flags in story() + secrets_story()} | numbers()
    jobs = [(text, stretch) for stretch in STRETCHES for text in beads]
    shapes: dict[str, dict[str, list]] = {stretch: {} for stretch in STRETCHES}
    drawn = draw([(text, "1" if beads[text] < FEW else stretch) for text, stretch in jobs])
    for (text, stretch), mask in zip(jobs, drawn, strict=True):
        shapes[stretch][text] = spread(mask, beads[text]).round(2).tolist()
    (SITE / "shapes.json").write_text(json.dumps(shapes, separators=(",", ":")))


if __name__ == "__main__":
    main()
