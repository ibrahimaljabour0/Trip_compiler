"""Download 24 deterministic illustrative hotel photographs, retaining valid local copies."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen

DIRECTORY = Path(__file__).resolve().parents[1] / "static/images/hotels"
PHOTOS = (
    "1566073771259-6a8506099945", "1564507592333-c60657eea523", "1618773928121-c32242e63f39",
    "1611892440504-42a792e24d32", "1582719478250-c89cae4dc85b", "1551882547-ff40c63fe5fa",
    "1590490360182-c33d57733427", "1542314831-068cd1dbfeeb", "1571896349842-33c89424de2d",
    "1445019980597-93fa8acb246c", "1520250497591-112f2f40a3f4", "1568084680786-a84f91d1153c",
)

def download(index: int) -> str:
    path = DIRECTORY / f"stay-{index:02}.jpg"
    if path.exists() and path.read_bytes().endswith(b"\xff\xd9"):
        return f"Ready {path.name}"
    photo = PHOTOS[(index - 1) % len(PHOTOS)]
    crop = "center" if index <= len(PHOTOS) else "top"
    url = f"https://images.unsplash.com/photo-{photo}?fm=jpg&fit=crop&w=640&h=400&crop={crop}&q=68"
    try:
        with urlopen(Request(url, headers={"User-Agent": "TripCompiler/1.0"}), timeout=25) as response:
            data = response.read()
        if not data.startswith(b"\xff\xd8") or not data.endswith(b"\xff\xd9"):
            raise ValueError("Incomplete JPEG")
        path.write_bytes(data)
        return f"Saved {path.name}"
    except (OSError, ValueError) as exc:
        return f"Gradient fallback for {path.name} ({exc})"

if __name__ == "__main__":
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=6) as pool:
        for message in pool.map(download, range(1, 25)):
            print(message)
