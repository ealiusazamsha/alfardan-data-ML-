"""Import approved local reference artwork without publishing source screenshots.
Usage (repository root): python frontend/scripts/import_reference_assets.py path/to/archive.zip
Requires Pillow. Only isolated artwork crops are copied into the ignored public folder.
"""
import argparse
import io
import zipfile
from pathlib import Path
from PIL import Image

# Coordinates are normalized to the reviewed 1648x928 reference display.
# Crop individual illustrations, never the entire dashboard as a UI.
CROPS={
    'S16': {'map':(255,232,830,451)},
    'S11': {'map':(255,678,430,855), **{f'thumb{i}':(259,260+i*32,298,284+i*32) for i in range(5)}},
    'S13': {f'thumb{i}':(261,498+i*28,303,522+i*28) for i in range(5)},
    'S14': {'property':(251,233,528,424)},
    "S08": {"banner":(231,81,805,184),"map":(1144,557,1436,733)},
    "S09": {"banner":(235,81,808,185)},
    "S10": {"avatar":(267,239,346,319),"car":(255,719,445,849)},
    "S01": {"logo":(22,11,63,54),"car":(253,570,367,711),"hotel":(601,570,713,712)},
    "S02": {"logo":(17,10,67,65),"car":(276,588,440,698),"hotel":(963,589,1142,698)},
}
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("archive",type=Path)
    args=ap.parse_args()
    out=Path(__file__).resolve().parents[1]/"public"/"reference-assets"
    out.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(args.archive) as z:
        for sid,crops in CROPS.items():
            names=[n for n in z.namelist() if n.replace("\\","/").endswith("/"+sid+".png") and "/screens/" in ("/"+n.replace("\\","/"))]
            if len(names)!=1: raise ValueError(f"Expected one screen for {sid}, got {names}")
            with Image.open(io.BytesIO(z.read(names[0]))) as im:
                im.load()
                for name,box in crops.items():
                    scaled=tuple(round(v*(im.width/1648 if i%2==0 else im.height/928)) for i,v in enumerate(box))
                    im.crop(scaled).save(out/f"{sid}-{name}.png")
    print("Imported local artwork into",out)
if __name__=="__main__": main()
