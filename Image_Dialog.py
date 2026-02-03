import tkinter as tk
from tkinter import ttk
import threading
import socket
from PIL import Image, ImageTk
import os, time

def center_window(window, width, height):
    screen_width = window.winfo_screenwidth()
    screen_height = window.winfo_screenheight()
    x = (screen_width // 2) - (width // 2)
    y = (screen_height // 2) - (height // 2)
    window.geometry(f'{width}x{height}+{x}+{y}')

class LedApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Check MAC LED")
        center_window(self.root, 200, 200)

        self.last_address = None # Lưu địa chỉ máy gửi lệnh để phản hồi
        self.sender_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        
        self.barcode_buffer = "" # Bộ nhớ đệm cho súng scan
        
        # Giao diện
        self.DUT_label = tk.Label(self.root, text="READY", font=("Arial", 25, "bold"), fg="blue")
        self.DUT_label.pack(pady=10)

        self.image_label = tk.Label(self.root)
        self.image_label.pack(pady=10)
        
        self.status_label = tk.Label(self.root, text="Waiting...", font=("Arial", 14))
        self.status_label.pack(pady=5)

        # Nút bấm (Lưu thành thuộc tính để có thể đổi màu/hiệu ứng)
        self.button_frame = tk.Frame(self.root)
        self.btn_yes = tk.Button(self.button_frame, text="OK", width=15, bg="green", fg="white", 
                                 font=("Arial", 12, "bold"), command=lambda: self.send_response("OK"))
        self.btn_yes.pack(side=tk.LEFT, padx=10)
        
        self.btn_no = tk.Button(self.button_frame, text="NG", width=15, bg="red", fg="white", 
                                font=("Arial", 12, "bold"), command=lambda: self.send_response("NG"))
        self.btn_no.pack(side=tk.LEFT, padx=10)

        # Bắt sự kiện bàn phím toàn cục từ súng scan
        self.root.bind_all('<Key>', self.on_key_press)

        # Khung nhập MAC
        self.mac_frame = tk.Frame(self.root)
        self.entry_mac = tk.Entry(self.mac_frame, width=20, font=("Arial", 14))
        self.entry_mac.pack(side=tk.LEFT, padx=5)
        self.entry_mac.bind('<Return>', lambda e: self.send_response(self.entry_mac.get()))

        threading.Thread(target=self.udp_server, daemon=True).start()
    
    def on_key_press(self, event):
        """Hứng dữ liệu từ súng scan"""
        if event.keysym == 'Return': # Súng scan kết thúc bằng phím Enter
            self.process_scan_data(self.barcode_buffer)
            self.barcode_buffer = ""
        else:
            if len(event.char) > 0:
                self.barcode_buffer += event.char

    def process_scan_data(self, data):
        data = data.strip().upper()
        print (data)
        if not data:
            return

        if data in ["YES", "OK", "PASS"]:
            # Sử dụng hàm flash và truyền hành động tiếp theo vào callback
            self.flash_button(self.btn_yes, lambda: self.send_response("OK"))
        elif data in ["NO", "FAIL", "NG"]:
            self.flash_button(self.btn_no, lambda: self.send_response("NO"))
        elif self.status_label.cget("text") == 'Scan MAC Address':
                self.send_response(data)
        else:
            return
        
    def flash_button(self, button, callback):
        """Hiệu ứng nhấp nháy và thực hiện lệnh sau khi kết thúc hiệu ứng"""
        original_color = button.cget("bg")
        
        # 1. Đổi sang màu vàng
        button.config(bg="yellow")
        
        # 2. Ép Tkinter vẽ lại giao diện ngay lập tức
        self.root.update_idletasks() 
        
        # 3. Chờ 300ms rồi trả về màu cũ và thực hiện gửi dữ liệu
        def finish_flash():
            button.config(bg=original_color)
            self.root.update_idletasks()
            callback() # Thực hiện gửi dữ liệu sau khi đã nháy xong

        self.root.after(300, finish_flash)
    
    def send_response(self, data):
        """Gửi dữ liệu trả về cho script gọi nó"""
        if self.last_address:
            self.sender_sock.sendto(data.encode('utf-8'), self.last_address)
            # Reset giao diện sau khi gửi
            self.button_frame.pack_forget()
            self.mac_frame.pack_forget()
            self.entry_mac.delete(0, tk.END)
            self.status_label.config(text="Data Sent!")

    def update_gui(self, dut, status, img_path):
        self.DUT_label.config(text=dut)
        self.status_label.config(text=status)
        
        if os.path.exists(img_path):
            if status == 'Scan MAC Address':
                img = Image.open(img_path).resize((250, 150), Image.Resampling.LANCZOS)
                tk_img = ImageTk.PhotoImage(img)
                self.image_label.config(image=tk_img)
                self.image_label.image = tk_img
            else:
                img = Image.open(img_path).resize((150, 250), Image.Resampling.LANCZOS)
                tk_img = ImageTk.PhotoImage(img)
                self.image_label.config(image=tk_img)
                self.image_label.image = tk_img
        if status == 'Scan MAC Address':
            center_window(self.root, 300, 350)
            self.button_frame.pack_forget()
            self.mac_frame.pack(pady=20)
            self.entry_mac.focus_set()
        else:
            center_window(self.root, 300, 500)
            self.mac_frame.pack_forget()
            self.button_frame.pack(pady=20)

    def udp_server(self):
        server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        server.bind(("", 1808))
        while True:
            data, addr = server.recvfrom(1024)
            self.last_address = addr # Ghi nhớ để gửi trả đúng chỗ
            msg = data.decode('utf-8')
            if ";" in msg:
                parts = msg.split(';')
                parts[0] = "DUT " + parts[0]
                self.root.after(0, self.update_gui, parts[0], parts[1], parts[2].strip())

if __name__ == "__main__":
    root = tk.Tk()
    app = LedApp(root)
    root.mainloop()