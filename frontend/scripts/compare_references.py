"""Compare private source PNGs with Playwright auto-theme viewport captures.
Run after npm run test:visual. Requires Pillow. Never marks a screen accepted.
"""
import argparse,csv,io,zipfile
from pathlib import Path
from PIL import Image,ImageChops,ImageStat

def main():
    p=argparse.ArgumentParser()
    p.add_argument("archive",type=Path)
    p.add_argument("--captures",type=Path,default=Path("frontend/test-results"))
    p.add_argument("--out",type=Path,default=Path("frontend/visual-review"))
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    rows=[]
    with zipfile.ZipFile(args.archive) as z:
        for i in range(1,41):
            sid=f"S{i:02}"
            refs=[n for n in z.namelist() if n.endswith("/"+sid+".png") and "/screens/" in "/"+n]
            captures=list(args.captures.rglob(sid+"-auto.png"))
            row={"screen":sid,"status":"missing or ambiguous","reference_size":"","capture_size":"","mean_rgb_difference":"","review":"pending"}
            if len(refs)==len(captures)==1:
                with Image.open(io.BytesIO(z.read(refs[0]))) as a, Image.open(captures[0]) as b:
                    a,b=a.convert("RGB"),b.convert("RGB")
                    row.update(reference_size=f"{a.width}x{a.height}",capture_size=f"{b.width}x{b.height}")
                    if a.size==b.size:
                        diff=ImageChops.difference(a,b)
                        row.update(status="compared",mean_rgb_difference=round(sum(ImageStat.Stat(diff).mean)/3,4))
                        diff.save(args.out/(sid+"-diff.png"))
                    else:
                        row["status"]="dimension mismatch"
                    canvas=Image.new("RGB",(a.width+b.width,max(a.height,b.height)),(24,24,24))
                    canvas.paste(a,(0,0));canvas.paste(b,(a.width,0))
                    canvas.save(args.out/(sid+"-side-by-side.png"))
            rows.append(row)
    with (args.out/"review.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print("Compared",sum(r["status"]=="compared" for r in rows),"of 40; human acceptance pending.")
if __name__=="__main__":main()
