import cv2, json, sys
cap = cv2.VideoCapture('base.mp4'); fps = cap.get(cv2.CAP_PROP_FPS)
casc = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
out = []; i = 0
while True:
    ok = cap.grab()
    if not ok: break
    if i % 6 == 0:
        ok, fr = cap.retrieve()
        g = cv2.cvtColor(cv2.resize(fr, (540, 960)), cv2.COLOR_BGR2GRAY)
        f = casc.detectMultiScale(g, 1.1, 6, minSize=(90, 90))
        if len(f):
            x, y, w, h = max(f, key=lambda r: r[2]*r[3])
            out.append([i/fps, float((x+w/2)*2), float((y+h/2)*2), float(w*2)])
    i += 1
json.dump(out, open('faces.json', 'w'))
print(len(out), i)
