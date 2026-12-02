"""Draw the desktop brand mark as an ICO with native size variants."""
from PIL import Image, ImageDraw
from pathlib import Path
def main():
    image=Image.new("RGBA",(256,256),"#113e36");d=ImageDraw.Draw(image)
    d.polygon([(48,48),(224,48),(195,208),(20,208)],fill="#c2f273")
    d.polygon([(59,86),(88,86),(111,94),(121,111),(115,145),(98,165),(80,171),(42,171)],fill="#113e36")
    d.polygon([(73,103),(86,103),(98,110),(100,118),(95,141),(82,153),(62,153)],fill="#c2f273")
    d.polygon([(136,86),(153,86),(146,119),(171,119),(178,86),(196,86),(178,171),(161,171),(168,138),(142,138),(135,171),(118,171)],fill="#113e36")
    image.save(Path(__file__).resolve().parents[1]/"windows/football.ico",sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
if __name__=="__main__":main()

