import urllib.request
import zipfile
from pathlib import Path

URL = ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
       "hand_landmarker/float16/1/hand_landmarker.task")
TARGET = Path(__file__).parent / "models" / "hand_landmarker.task"


def main():
    TARGET.parent.mkdir(exist_ok=True)
    temporary = TARGET.with_suffix(".tmp")
    try:
        urllib.request.urlretrieve(URL, temporary)
        if temporary.stat().st_size < 1_000_000 or not zipfile.is_zipfile(temporary):
            raise SystemExit("Download is incomplete or invalid. Try again.")
        temporary.replace(TARGET)
        print(f"Saved {TARGET}")
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
