"""
Native Live Camera Viewer for Blister AI System.
Reads the authoritative live preview frames from canonical runtime and displays
smoothly in a dedicated high-performance window without camera lock conflicts.
"""
import sys
import time
from pathlib import Path
import tkinter as tk
from PIL import Image, ImageTk

ROOT = Path(__file__).resolve().parents[1]
PREVIEWS_DIR = ROOT / ".runtime" / "canonical_runtime" / "previews"
CANONICAL_STATUS = ROOT / ".runtime" / "canonical_runtime" / "active_status.json"

class LiveCameraViewer:
    def __init__(self, root):
        self.root = root
        self.root.title("BLISTER AI — LIVE CAMERA VISION (YOLOv26)")
        self.root.geometry("1020x820")
        self.root.configure(bg="#101923")
        
        # Header info
        self.header_var = tk.StringVar(value="Camera: Basler acA1300-30gm | Model: yolo26n.pt | Status: STREAMING")
        header = tk.Label(root, textvariable=self.header_var, bg="#172431", fg="#4bd8d0", 
                          font=("Segoe UI", 12, "bold"), pady=8)
        header.pack(fill="x")
        
        # Image canvas / label
        self.image_label = tk.Label(root, bg="#0d1117")
        self.image_label.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Footer status
        self.footer_var = tk.StringVar(value="Đang kết nối luồng hình ảnh camera...")
        footer = tk.Label(root, textvariable=self.footer_var, bg="#172431", fg="#dbe6ef", 
                          font=("Segoe UI", 10), pady=6)
        footer.pack(fill="x")
        
        self.last_file = None
        self.photo = None
        self.frame_count = 0
        self.fps_time = time.time()
        self.fps = 0.0
        
        # Start update loop (30ms interval = ~33 FPS)
        self.update_frame()

    def update_frame(self):
        try:
            # Find the newest preview jpeg
            files = list(PREVIEWS_DIR.glob("*.jpg"))
            if files:
                newest = max(files, key=lambda f: f.stat().st_mtime)
                if newest != self.last_file or self.photo is None:
                    self.last_file = newest
                    # Open and resize to fit window
                    img = Image.open(newest)
                    # Target display width ~980, height ~735 (4:3 aspect ratio)
                    img_resized = img.resize((980, 735), Image.Resampling.BILINEAR)
                    self.photo = ImageTk.PhotoImage(img_resized)
                    self.image_label.configure(image=self.photo)
                    
                    self.frame_count += 1
                    now = time.time()
                    if now - self.fps_time >= 1.0:
                        self.fps = self.frame_count / (now - self.fps_time)
                        self.frame_count = 0
                        self.fps_time = now
                    
                    self.footer_var.set(f"Frame: {newest.name} | Display FPS: {self.fps:.1f} | Resolution: 1280x960 (Mono8)")
        except Exception as e:
            self.footer_var.set(f"Lỗi đọc frame: {e}")
            
        self.root.after(30, self.update_frame)

def main():
    root = tk.Tk()
    app = LiveCameraViewer(root)
    root.mainloop()

if __name__ == "__main__":
    main()
