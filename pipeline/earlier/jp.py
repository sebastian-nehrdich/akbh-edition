"""jp.py TAG FIRST LAST  -> the Gemini OCR of pages FIRST..LAST (PDF page numbers, 1-based) of a Japanese volume.
The OCR damages diacritics in romanized Sanskrit and can drop or garble notes: check the page image (img.py) for every note you report."""
import sys, os
T, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
d = f"{os.path.expanduser('~')}/data/akbh-pradhan-ocr/jp_ocr/{T}"
if not os.path.isdir(d): sys.exit(f"no OCR for {T}: read the page images with img.py")
for i in range(a, b + 1):
    f = f"{d}/p{i:04d}.txt"
    print(f"\n##### PDF page {i} #####\n" + (open(f).read() if os.path.exists(f) else "(missing: use img.py)"))
