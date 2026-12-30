# quadretti.py uscita altezza passo foto:x0,y0,x1,y1 ...  -> ritagli affiancati con le coordinate in pixel della foto
import cv2, numpy as np, sys
o, H, st = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); T = []
for q in sys.argv[4:]:
    f, r = q.rsplit(':', 1); x0, y0, x1, y1 = map(int, r.split(',')); a = cv2.imread('dati/foto/' + f)[y0:y1, x0:x1]; s = H / a.shape[0]; a = cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC if s > 1 else cv2.INTER_AREA)
    for x in range((x0 // st + 1) * st, x1, st): X = int((x - x0) * s); cv2.line(a, (X, 0), (X, H), (0, 0, 255) if x % (st * 5) == 0 else (0, 220, 255), 1); cv2.putText(a, str(x), (X + 2, 11), 0, .4, (0, 0, 255), 1)
    for y in range((y0 // st + 1) * st, y1, st): Y = int((y - y0) * s); cv2.line(a, (0, Y), (a.shape[1], Y), (0, 0, 255) if y % (st * 5) == 0 else (0, 220, 255), 1); cv2.putText(a, str(y), (2, Y - 2), 0, .4, (0, 0, 255), 1)
    T.append(a); T.append(np.full((H, 6, 3), 255, np.uint8))
cv2.imwrite(o, np.concatenate(T, 1))
