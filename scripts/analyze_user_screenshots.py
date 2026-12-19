from PIL import Image
import numpy as np

f1 = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d\.user_uploaded\media_1792928955167_5f9aa80c.png"
f2 = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d\.user_uploaded\media_1792928962288_e1c109c1.png"

im1 = Image.open(f1).convert("RGB")
im2 = Image.open(f2).convert("RGB")
print("Image 1 size:", im1.size)
print("Image 2 size:", im2.size)

arr1 = np.array(im1)
arr2 = np.array(im2)
diff = np.abs(arr1.astype(int) - arr2.astype(int)).max(axis=2)
print("Total differing pixels:", (diff > 10).sum())

# Find bounding box where diff > 10
rows = np.where(diff.max(axis=1) > 10)[0]
cols = np.where(diff.max(axis=0) > 10)[0]
if len(rows) > 0:
    print(f"Diff bbox: X from {cols[0]} to {cols[-1]}, Y from {rows[0]} to {rows[-1]}")
    # Crop the differing area from both images
    im1.crop((cols[0]-10, rows[0]-10, cols[-1]+10, rows[-1]+10)).save(r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d\diff_im1.png")
    im2.crop((cols[0]-10, rows[0]-10, cols[-1]+10, rows[-1]+10)).save(r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d\diff_im2.png")
    print("Saved diff_im1.png and diff_im2.png")
