D=/tmp/claude-1000/s/006972465993/scratchpad/intro30/z
$D/run.sh google-chrome --headless=new --user-data-dir=$D/p1 --no-first-run --allow-file-access-from-files --hide-scrollbars --force-device-scale-factor=2 --window-size=2600,528 --virtual-time-budget=4000 --screenshot=$D/scene.png file://$D/scene.html 2>&1 | tail -1
python3 - <<'P'
from PIL import Image,ImageFilter; import os
D='/tmp/claude-1000/s/006972465993/scratchpad/intro30/z/'
im=Image.open(D+'scene.png').convert('RGB'); tot=0
for i,n in enumerate(('life','quiz','fortune','game','tool')):
    c=im.crop((i*1000,0,i*1000+960,1056)).resize((480,528),Image.LANCZOS)
    p=f'/home/fortae/winteri/winteri-intro/img/home-{n}.webp'; c.save(p,'WEBP',quality=80,method=6,use_sharp_yuv=True); tot+=os.path.getsize(p); print(n,os.path.getsize(p))
print(tot)
im.resize((1950,396)).save(D+'view.png')
P
