"""Recompresse les images des PDF (brochures, panneau) : 150 dpi, JPEG qualité 80.
Usage : python tools/vues/compresser_pdf.py fichier.pdf [...]"""
import sys, os, pymupdf
for f in sys.argv[1:]:
    before = os.path.getsize(f)
    d = pymupdf.open(f)
    d.rewrite_images(dpi_threshold=170, dpi_target=150, quality=80, lossy=True, lossless=True)
    tmp = f + '.tmp'
    d.save(tmp, garbage=4, deflate=True, clean=True); d.close()
    os.replace(tmp, f)
    print(os.path.basename(f), before // 1024, '->', os.path.getsize(f) // 1024, 'Ko')
