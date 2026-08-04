import tkinter as tk
from tkinter import simpledialog, messagebox
import os
import cv2
import numpy as np
import hashlib
from PIL import Image, ImageTk

PW_FILE = os.path.join(os.path.dirname(__file__), "password.hash")
FACES_DIR = os.path.join(os.path.dirname(__file__), "faces")
os.makedirs(FACES_DIR, exist_ok=True)

face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

last_gray = None
last_faces = []

def capture_face():
    global last_gray, last_faces
    if last_gray is None or len(last_faces) == 0:
        return None
    x, y, w, h = last_faces[0]
    return last_gray[y:y+h, x:x+w]

def compare_faces(img1, img2):
    if img1 is None or img2 is None:
        return False
    if img1.shape[0] < 30 or img1.shape[1] < 30:
        return False
    size = (100, 100)
    img1 = cv2.equalizeHist(cv2.resize(img1, size))
    img2 = cv2.equalizeHist(cv2.resize(img2, size))
    hist1 = cv2.calcHist([img1], [0], None, [256], [0, 256])
    hist2 = cv2.calcHist([img2], [0], None, [256], [0, 256])
    cv2.normalize(hist1, hist1)
    cv2.normalize(hist2, hist2)
    score = cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL)
    mse = np.mean((img1.astype("float") - img2.astype("float")) ** 2)
    print(f"hist_score={score:.3f} mse={mse:.1f}")
    return score > 0.7 and mse < 2500

def check_face():
    saved = os.listdir(FACES_DIR)
    if len(saved) == 0:
        return False
    face = capture_face()
    if face is None:
        return False
    for fname in saved:
        ref = cv2.imread(os.path.join(FACES_DIR, fname), cv2.IMREAD_GRAYSCALE)
        if ref is not None and compare_faces(face, ref):
            return True
    return False

def set_password(pw):
    with open(PW_FILE, "w") as f:
        f.write(hashlib.sha256(pw.encode()).hexdigest())

def check_password(pw):
    if not os.path.exists(PW_FILE):
        return True
    with open(PW_FILE) as f:
        stored = f.read().strip()
    return hashlib.sha256(pw.encode()).hexdigest() == stored

root = tk.Tk()
root.title("Face Unlock")
root.resizable(False, False)
root.configure(bg="#1a1a2e")

ul_cv = tk.Label(root, bg="#1a1a2e")
ul_cv.pack(pady=10)

ul_status = tk.Label(root, text="Camera loading...", font=("Arial", 12), fg="white", bg="#1a1a2e")
ul_status.pack(fill=tk.X, pady=5)

pw_frame = tk.Frame(root, bg="#1a1a2e")
pw_frame.pack(pady=5)
tk.Label(pw_frame, text="Password:", font=("Arial", 12), fg="white", bg="#1a1a2e").pack(side=tk.LEFT, padx=5)
pw_entry = tk.Entry(pw_frame, show="*", font=("Arial", 12), width=20)
pw_entry.pack(side=tk.LEFT, padx=5)

btn_frame = tk.Frame(root, bg="#1a1a2e")
btn_frame.pack(pady=10)

def on_unlock():
    if check_password(pw_entry.get()):
        ul_status.config(text="ACCESS GRANTED!", fg="#00d26a")
        root.update()
        root.after(500, lambda: (cap.release(), cv2.destroyAllWindows(), root.destroy(), print("Unlocked via password")))
        return
    if check_face():
        ul_status.config(text="ACCESS GRANTED!", fg="#00d26a")
        root.update()
        root.after(500, lambda: (cap.release(), cv2.destroyAllWindows(), root.destroy(), print("Unlocked via face")))
        return
    ul_status.config(text="ACCESS DENIED!", fg="#ff4757")

def add_face():
    pw = simpledialog.askstring("Password", "Enter admin password:", show="*", parent=root)
    if pw is None:
        return
    if not check_password(pw):
        messagebox.showerror("Error", "Wrong password!")
        return
    if last_gray is None or len(last_faces) == 0:
        messagebox.showerror("Error", "No face detected! Look at the camera.")
        return
    x, y, w, h = last_faces[0]
    face = last_gray[y:y+h, x:x+w]
    idx = len(os.listdir(FACES_DIR)) + 1
    cv2.imwrite(os.path.join(FACES_DIR, f"face_{idx}.png"), face)
    messagebox.showinfo("Success", f"Face {idx} added!")
    ul_status.config(text=f"Face {idx} saved!", fg="#00d26a")

tk.Button(btn_frame, text="Unlock", command=on_unlock, font=("Arial", 11), bg="#00d26a", fg="white", width=10).pack(side=tk.LEFT, padx=5)
tk.Button(btn_frame, text="Add Face", command=add_face, font=("Arial", 11), bg="#16213e", fg="white", width=10).pack(side=tk.LEFT, padx=5)
pw_entry.bind("<Return>", lambda e: on_unlock())

if not os.path.exists(PW_FILE):
    first_pw = simpledialog.askstring("Setup", "No password set. Enter a new password:", show="*", parent=root)
    if first_pw:
        set_password(first_pw)
        messagebox.showinfo("Done", "Password saved!")

auto_unlocked = False
auto_check_frame = 0

def update_cam():
    global last_gray, last_faces, auto_unlocked, auto_check_frame
    if not cap.isOpened():
        return
    ret, frame = cap.read()
    if ret:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.1, 5)
        valid_faces = [(x, y, w, h) for (x, y, w, h) in faces if w >= 40 and h >= 40]
        last_gray = gray
        last_faces = valid_faces
        for (x, y, w, h) in valid_faces:
            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
        saved = os.listdir(FACES_DIR)
        auto_check_frame += 1
        if len(valid_faces) > 0 and len(saved) > 0 and not auto_unlocked and auto_check_frame % 5 == 0:
            if check_face():
                auto_unlocked = True
                ul_status.config(text="ACCESS GRANTED!", fg="#00d26a")
                root.update()
                root.after(300, lambda: (cap.release(), cv2.destroyAllWindows(), root.destroy(), print("Unlocked via face")))
                return
        if len(valid_faces) > 0:
            if len(saved) == 0:
                ul_status.config(text="Face detected! Use 'Add Face' to register first", fg="#ffa500")
            else:
                ul_status.config(text="Face detected!", fg="#00d26a")
        else:
            if len(saved) == 0:
                ul_status.config(text="No faces registered. Add one via 'Add Face' button", fg="#ffa500")
            else:
                ul_status.config(text="Camera ready - look at camera", fg="white")
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(frame_rgb)
        imgtk = ImageTk.PhotoImage(image=img)
        ul_cv.imgtk = imgtk
        ul_cv.configure(image=imgtk)
    root.after(30, update_cam)

update_cam()
root.protocol("WM_DELETE_WINDOW", lambda: (cap.release(), cv2.destroyAllWindows(), root.destroy()))
root.mainloop()
