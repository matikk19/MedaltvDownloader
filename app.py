import os
import re
import sys
import threading
import customtkinter as ctk
from tkinter import filedialog, messagebox
from PIL import Image, ImageDraw, ImageFont

ctk.set_appearance_mode("dark")


def resource_path(relative_path):
    """Vrátí správnou cestu k souboru při spuštění z Pythonu i ze zabaleného PyInstaller .exe."""
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)


def create_gradient_image(
    width,
    height,
    color1=(255, 145, 0),    # Sytá oranžová
    color2=(88, 28, 135),    # Tmavší fialová
    color3=(46, 16, 101),    # Hluboká temná fialová
    split_point=0.52,
    radius=0,
    border_width=0,
    inner_bg=(18, 18, 22, 255),
    text=None,
):
    """Vygeneruje oranžovo-tmavě fialový gradient (plný nebo průhledný s gradientovým rámečkem)."""
    scale = 2
    w, h = width * scale, height * scale
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    for x in range(w):
        ratio = x / max(1, w - 1)
        if ratio < split_point:
            local_r = ratio / split_point
            r = int(color1[0] + (color2[0] - color1[0]) * local_r)
            g = int(color1[1] + (color2[1] - color1[1]) * local_r)
            b = int(color1[2] + (color2[2] - color1[2]) * local_r)
        else:
            local_r = (ratio - split_point) / (1.0 - split_point)
            r = int(color2[0] + (color3[0] - color2[0]) * local_r)
            g = int(color2[1] + (color3[1] - color2[1]) * local_r)
            b = int(color2[2] + (color3[2] - color2[2]) * local_r)
        draw.line([(x, 0), (x, h)], fill=(r, g, b, 255))

    if border_width > 0:
        bw = border_width * scale
        inner_radius = max(0, (radius - border_width) * scale)
        draw.rounded_rectangle(
            [(bw, bw), (w - 1 - bw, h - 1 - bw)],
            radius=inner_radius,
            fill=inner_bg,
        )

    if radius > 0:
        mask = Image.new("L", (w, h), 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.rounded_rectangle([(0, 0), (w - 1, h - 1)], radius=radius * scale, fill=255)
        img.putalpha(mask)

    if text:
        try:
            font = ImageFont.truetype("segoeuib.ttf", 15 * scale)
        except Exception:
            font = ImageFont.load_default()
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        tx = (w - tw) / 2
        ty = (h - th) / 2 - (2 * scale)
        draw.text((tx, ty), text, fill=(255, 255, 255, 255), font=font)

    return img.resize((width, height), Image.Resampling.LANCZOS)


def get_or_create_app_icon():
    """Najde přibalenou ikonu nebo vygeneruje vlastní gradientovou ikonu se šipkou dolů."""
    bundled_icon = resource_path("app_icon.ico")
    if os.path.exists(bundled_icon):
        return bundled_icon

    local_icon = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app_icon.ico")
    if not os.path.exists(local_icon):
        size = 128
        img = create_gradient_image(
            size,
            size,
            color1=(255, 145, 0),
            color2=(88, 28, 135),
            color3=(46, 16, 101),
            radius=28,
        )
        draw = ImageDraw.Draw(img)

        cx = size // 2
        draw.rounded_rectangle([cx - 8, 30, cx + 8, 72], radius=4, fill=(255, 255, 255, 255))
        draw.polygon([(cx - 24, 66), (cx + 24, 66), (cx, 92)], fill=(255, 255, 255, 255))
        draw.rounded_rectangle([cx - 26, 98, cx + 26, 106], radius=4, fill=(255, 255, 255, 255))

        img.save(local_icon, format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128)])

    return local_icon


class MedalDownloaderApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Medal Clip Downloader")
        self.geometry("540x360")
        self.resizable(False, False)
        self.configure(fg_color="#121216")

        try:
            icon_file = get_or_create_app_icon()
            self.iconbitmap(icon_file)
        except Exception:
            pass

        self.save_dir = os.path.join(os.path.expanduser("~"), "Downloads")
        self.is_downloading = False

        # Horní dekorativní gradient pruh
        top_grad_pil = create_gradient_image(540, 5, radius=0)
        self.top_grad_img = ctk.CTkImage(light_image=top_grad_pil, dark_image=top_grad_pil, size=(540, 5))
        self.top_bar = ctk.CTkLabel(self, text="", image=self.top_grad_img, height=5)
        self.top_bar.pack(fill="x", side="top")

        # Nadpis a podnadpis
        self.label_title = ctk.CTkLabel(
            self,
            text="Medal.tv Downloader",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color="#FFFFFF",
        )
        self.label_title.pack(pady=(22, 4))

        self.label_sub = ctk.CTkLabel(
            self,
            text="Paste a clip link to download clean MP4 without watermark",
            font=ctk.CTkFont(size=13),
            text_color="#9CA3AF",
        )
        self.label_sub.pack(pady=(0, 18))

        # Vstupní pole pro URL
        self.url_entry = ctk.CTkEntry(
            self,
            placeholder_text="https://medal.tv/games/...",
            width=460,
            height=40,
            corner_radius=10,
            fg_color="#1C1C24",
            border_color="#3B2F4A",
            border_width=2,
            text_color="#FFFFFF",
            placeholder_text_color="#6B7280",
        )
        self.url_entry.pack(pady=5)

        # Výběr cílové složky
        self.folder_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.folder_frame.pack(pady=12)

        self.folder_label = ctk.CTkLabel(
            self.folder_frame,
            text=f"Save to: {self.shorten_path(self.save_dir)}",
            width=340,
            anchor="w",
            text_color="#D1D5DB",
            font=ctk.CTkFont(size=12),
        )
        self.folder_label.pack(side="left", padx=(0, 10))

        self.folder_btn = ctk.CTkButton(
            self.folder_frame,
            text="Browse",
            width=110,
            height=30,
            corner_radius=8,
            fg_color="#23232E",
            hover_color="#322942",
            border_width=1,
            border_color="#4C3866",
            text_color="#E5E7EB",
            command=self.choose_folder,
        )
        self.folder_btn.pack(side="right")

        # Průhledné tlačítko Download Clip s gradientovým rámečkem kolem
        btn_w, btn_h = 460, 44
        grad_normal_pil = create_gradient_image(
            btn_w,
            btn_h,
            radius=10,
            border_width=2,
            inner_bg=(18, 18, 22, 255),
            text="Download Clip",
        )
        grad_hover_pil = create_gradient_image(
            btn_w,
            btn_h,
            color1=(255, 165, 25),
            color2=(107, 33, 168),
            color3=(59, 7, 100),
            radius=10,
            border_width=2,
            inner_bg=(30, 27, 38, 255),
            text="Download Clip",
        )
        grad_disabled_pil = create_gradient_image(
            btn_w,
            btn_h,
            color1=(130, 75, 10),
            color2=(55, 20, 85),
            color3=(30, 10, 60),
            radius=10,
            border_width=2,
            inner_bg=(18, 18, 22, 255),
            text="Downloading...",
        )

        self.btn_img_normal = ctk.CTkImage(light_image=grad_normal_pil, dark_image=grad_normal_pil, size=(btn_w, btn_h))
        self.btn_img_hover = ctk.CTkImage(light_image=grad_hover_pil, dark_image=grad_hover_pil, size=(btn_w, btn_h))
        self.btn_img_disabled = ctk.CTkImage(
            light_image=grad_disabled_pil, dark_image=grad_disabled_pil, size=(btn_w, btn_h)
        )

        self.download_btn = ctk.CTkLabel(
            self,
            text="",
            image=self.btn_img_normal,
            width=btn_w,
            height=btn_h,
            cursor="hand2",
        )
        self.download_btn.pack(pady=(6, 14))

        self.download_btn.bind("<Button-1>", lambda e: self.start_download_thread())
        self.download_btn.bind("<Enter>", lambda e: self.on_btn_hover(True))
        self.download_btn.bind("<Leave>", lambda e: self.on_btn_hover(False))

        # Vlastní gradientový Progress Bar
        self.pb_width = 460
        self.pb_height = 8
        self.pb_container = ctk.CTkFrame(
            self, width=self.pb_width, height=self.pb_height, corner_radius=4, fg_color="#1E1E28"
        )
        self.pb_container.pack(pady=(2, 8))
        self.pb_container.pack_propagate(False)

        pb_grad_pil = create_gradient_image(self.pb_width, self.pb_height, radius=4)
        self.pb_grad_img = ctk.CTkImage(
            light_image=pb_grad_pil, dark_image=pb_grad_pil, size=(self.pb_width, self.pb_height)
        )
        self.pb_fill = ctk.CTkLabel(self.pb_container, text="", image=self.pb_grad_img, width=0, height=self.pb_height)
        self.pb_fill.place(x=0, y=0)

        # Status text
        self.status_label = ctk.CTkLabel(
            self, text="Ready", text_color="#9CA3AF", font=ctk.CTkFont(size=12)
        )
        self.status_label.pack()

    def on_btn_hover(self, entering):
        if not self.is_downloading:
            self.download_btn.configure(image=self.btn_img_hover if entering else self.btn_img_normal)

    def set_btn_enabled(self, enabled):
        self.is_downloading = not enabled
        if enabled:
            self.download_btn.configure(image=self.btn_img_normal, cursor="hand2")
        else:
            self.download_btn.configure(image=self.btn_img_disabled, cursor="arrow")

    def set_progress(self, value):
        value = max(0.0, min(1.0, value))
        fill_w = int(self.pb_width * value)
        self.pb_fill.configure(width=fill_w)

    def shorten_path(self, path, max_len=38):
        return path if len(path) <= max_len else "..." + path[-(max_len - 3):]

    def choose_folder(self):
        selected = filedialog.askdirectory(initialdir=self.save_dir)
        if selected:
            self.save_dir = selected
            self.folder_label.configure(text=f"Save to: {self.shorten_path(self.save_dir)}")

    def start_download_thread(self):
        if self.is_downloading:
            return

        url = self.url_entry.get().strip()
        if not url or "medal.tv" not in url:
            messagebox.showwarning("Invalid Link", "Please enter a valid Medal.tv clip URL.")
            return

        self.set_btn_enabled(False)
        self.set_progress(0)
        self.status_label.configure(text="Fetching clip info...", text_color="#E5E7EB")

        threading.Thread(target=self.download_clip, args=(url,), daemon=True).start()

    def progress_hook(self, d):
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            downloaded = d.get("downloaded_bytes", 0)
            if total > 0:
                progress = downloaded / total
                percent = int(progress * 100)
                self.after(0, self.set_progress, progress)
                self.after(0, lambda: self.status_label.configure(text=f"Downloading... {percent}%", text_color="#E5E7EB"))
        elif d["status"] == "finished":
            self.after(0, self.set_progress, 1.0)
            self.after(0, lambda: self.status_label.configure(text="Finalizing file...", text_color="#E5E7EB"))

    def get_unique_outtmpl(self, raw_title):
        safe_title = re.sub(r'[\\/*?:"<>|]', "", raw_title).strip()[:60] or "medal_clip"
        base_path = os.path.join(self.save_dir, safe_title)
        candidate = base_path
        counter = 1
        while os.path.exists(f"{candidate}.mp4"):
            candidate = f"{base_path}_{counter}"
            counter += 1
        return f"{candidate}.%(ext)s"

    def download_clip(self, url):
        try:
            import yt_dlp

            with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "noplaylist": True}) as ydl:
                info = ydl.extract_info(url, download=False)
                raw_title = info.get("title", "medal_clip")

            outtmpl = self.get_unique_outtmpl(raw_title)

            ydl_opts = {
                "outtmpl": outtmpl,
                "format": "best[ext=mp4]/best",
                "noplaylist": True,
                "quiet": True,
                "no_warnings": True,
                "progress_hooks": [self.progress_hook],
            }

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                filename = ydl.prepare_filename(info)
                short_name = os.path.basename(filename)

            self.update_ui(f"Done! Saved as {short_name}", "#4ADE80", 1.0, enable_btn=True)
            self.after(0, lambda: self.url_entry.delete(0, "end"))

        except Exception as e:
            err_msg = str(e).splitlines()[-1] if str(e) else "Unknown error"
            self.update_ui(f"Error: {err_msg[:55]}", "#F87171", 0, enable_btn=True)

    def update_ui(self, text, color, progress, enable_btn=False):
        def _update():
            self.status_label.configure(text=text, text_color=color)
            self.set_progress(progress)
            if enable_btn:
                self.set_btn_enabled(True)

        self.after(0, _update)


if __name__ == "__main__":
    app = MedalDownloaderApp()
    app.mainloop()