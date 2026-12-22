"""img.py TAG PAGE [PART]  -> renders PDF page PAGE (1-based) of a Japanese volume to PNG and prints the path; open it with Read.
PART: 0 = whole page (default), 1/2 = top/bottom half, l/r = left/right half (for vertical text and two-page spreads), at higher zoom."""
import sys, os, fitz
VOL = {
 "ch12_sakurabe1969": "AKBh 倶舎論の研究 界・根品.pdf", "ch12_genten": "AKBh 倶舎論の原典解明　界・根品 1 and 2.pdf",
 "ch3_sekenhon": "AKBh 倶舎論 世間品 3.PDF", "ch4_funahashi": "AKBh 倶舎論の原典解明 業品.PDF",
 "ch5_odani_honjo": "AKBh 倶舎論の原典研究 随眠品 5章.pdf", "ch6_sakurabe_odani": "AKBh 倶舎論の原典解明 賢聖品 桜部 小谷 6.PDF",
 "ch78_sakurabe_odani_honjo": "AKBh 倶舍論の原典解明　智品　定品.pdf", "ch9_sakurabe1959": "AKBh 破我品の研究@Sakurabe_櫻部建_1959_大谷大學研究年報12-3.pdf",
 "kk_123": "AKBh 阿毘達磨倶舎論本頌の研究 界品 根品 世間品.pdf", "kk_45": "AKBh 阿毘達磨倶舎論本頌の研究 業品 随眠品.pdf",
 "ch9_murakami1993a": "Murakami_村上真完_1993a_倶舎論破我品訳注1.pdf", "ch9_murakami1993b": "Murakami_村上真完_1993b_倶舎論破我品訳注2.pdf",
 "ch2_nasu2007": "Nasu_那須良彦_2007_倶舎論根品心不相応行論―世親本論と諸注釈の和訳研究（２）.pdf",
 "hirakawa1973": "~/data/akbh-jp-emend/hirakawa/83c59fd539512a55.pdf",
 "ch5_nasu2007": 'Nasu_那須円照_2007_『倶舎論』とその諸注釈における作用をめぐる論争.pdf',
}
T, n = sys.argv[1], int(sys.argv[2]); part = sys.argv[3] if len(sys.argv) > 3 else "0"
d = fitz.open(VOL[T] if VOL[T].startswith("/") else f"{os.path.expanduser('~')}/data/dharmanexus-modern-japanese/from-kengo/{VOL[T]}")
ROT = {"ch6_sakurabe_odani": 90}  # PIL degrees counter-clockwise
from PIL import Image
pg = d[n - 1]; r = pg.rect
out = f"{os.path.expanduser('~')}/data/akbh-jp-emend/img/{T}_p{n:04d}_{part}.png"
if not os.path.exists(out):
    z = min(8, 3800 / max(r.width, r.height))
    pm = pg.get_pixmap(matrix=fitz.Matrix(z, z))
    im = Image.frombytes("RGB", (pm.width, pm.height), pm.samples)
    if ROT.get(T): im = im.rotate(ROT[T], expand=True)
    W, Hh = im.size
    box = {"0": (0, 0, W, Hh), "1": (0, 0, W, int(Hh * .55)), "2": (0, int(Hh * .45), W, Hh), "l": (0, 0, int(W * .55), Hh), "r": (int(W * .45), 0, W, Hh)}[part]
    im = im.crop(box); im.thumbnail((1900, 1900)); im.save(out)
print(out)
