import os
from PIL import Image
r="app/src/main/res"
os.makedirs(r+"/mipmap-anydpi-v26",exist_ok=True);os.makedirs(r+"/values",exist_ok=True)
im=Image.open("docs/icon.webp").convert("RGBA").resize((330,330),Image.LANCZOS)
m=Image.new("L",(330,330),0)
from PIL import ImageDraw
ImageDraw.Draw(m).ellipse((0,0,329,329),fill=255)
im.putalpha(m)
c=Image.new("RGBA",(432,432),(0,0,0,0));c.paste(im,(51,51),im)
c.save(r+"/mipmap-xxxhdpi/ic_launcher_foreground.png")
x='<?xml version="1.0" encoding="utf-8"?><adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android"><background android:drawable="@color/ic_bg"/><foreground android:drawable="@mipmap/ic_launcher_foreground"/></adaptive-icon>'
open(r+"/mipmap-anydpi-v26/ic_launcher.xml","w").write(x)
open(r+"/mipmap-anydpi-v26/ic_launcher_round.xml","w").write(x)
open(r+"/values/ic_bg.xml","w").write('<?xml version="1.0" encoding="utf-8"?><resources><color name="ic_bg">#0B0B0B</color></resources>')
