import sys
from PIL import Image
# sheet.py out.png file1 [file2 ...] : cuts each tall picture into screen-high slices, lays them side by side
out,files=sys.argv[1],sys.argv[2:]
H=844
slices=[]
for f in files:
    im=Image.open(f).convert('RGB')
    for y in range(0,im.height,H): slices.append(im.crop((0,y,im.width,min(im.height,y+H))))
w=slices[0].width
sheet=Image.new('RGB',(len(slices)*(w+12)-12,H),'#555')
for i,s in enumerate(slices): sheet.paste(s,(i*(w+12),0))
sheet.save(out)
print(out,sheet.size)
