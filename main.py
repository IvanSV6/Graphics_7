import tkinter as tk
from tkinter import ttk, filedialog, messagebox

class FilterImage():
    def __init__(self, root):
        self.root = root
        self.root.title("Преобразование изображений")
        self.root.geometry("1100x350")
        self.control_frame1 = tk.Frame(root)
        self.control_frame1.grid(row=0, column=0)
        self.control_frame2 = tk.Frame(root)
        self.control_frame2.grid(row=0, column=1, padx=10)
        self.control_frame3 = tk.Frame(root)
        self.control_frame3.grid(row=0, column=2, padx=10)
        ttk.Button(self.control_frame1, text="Загрузить", command=self.open_image).pack()
        ttk.Button(self.control_frame2, text="ФНЧ", command=self.low_convert).grid(row=0, column=0)
        ttk.Button(self.control_frame2, text="Сохранить", command=lambda: self.save_result("low")).grid(row=0, column=1)
        ttk.Button(self.control_frame3, text="ФВЧ (Лапласиан)", command=self.high_convert).grid(row=0, column=0)
        ttk.Button(self.control_frame3, text="Сохранить", command=lambda: self.save_result("high")).grid(row=0, column=1)
        self.f1 = tk.Frame(self.control_frame1, width=340, height=240, relief="solid", bg="white")
        self.f1.pack()
        self.f1.pack_propagate(False)
        self.f2 = tk.Frame(self.control_frame2, width=340, height=240, relief="solid", bg="white")
        self.f2.grid(row=1, columnspan=2, column=0)
        self.f2.pack_propagate(False)
        self.f3 = tk.Frame(self.control_frame3, width=340, height=240, relief="solid", bg="white")
        self.f3.grid(row=1, columnspan=2, column=0)
        self.f3.pack_propagate(False)
        self.frame1 = tk.Label(self.f1, bg="white")
        self.frame1.pack(expand=True)
        self.frame2 = tk.Label(self.f2, bg="white")
        self.frame2.pack(expand=True)
        self.frame3 = tk.Label(self.f3, bg="white")
        self.frame3.pack(expand=True)
        self.image = None
        self.image_bytes = None
        self.image_low = None
        self.image_high = None

    def open_image(self):
        file_path = filedialog.askopenfilename(
            title="Выберите PPM файл",
            filetypes=[("PPM files", "*.ppm"), ("All files", "*.*")]
        )
        if not file_path:
            return

        self.image = tk.PhotoImage(file=file_path)
        self.frame1.config(image=self.image)
        self.frame1.image = self.image
        self.image_bytes = self.get_file_bytes(file_path)

    def get_file_bytes(self, file_path):
        with open(file_path, 'rb') as f:
            signature = f.readline().strip()
            if signature != b'P6':
                raise ValueError("Это не PPM файл")
            width, height = map(int, f.readline().split())
            f.readline()
            pixels = list(bytearray(f.read()))
        return width, height, pixels

    def brightness(self, r, g, b):
        return 0.299 * r + 0.587 * g + 0.114 * b

    def saturation(self, r, g, b):
        return max(r, g, b) - min(r, g, b)

    def low_convert(self):
        if not self.image_bytes:
            messagebox.showwarning("Ошибка", "Сначала загрузите изображение.")
            return

        width, height, pixels = self.image_bytes
        new_pixels = pixels.copy()
        half = width // 2

        def get_rgb(x, y):
            if 0 <= x < width and 0 <= y < height:
                idx = (y * width + x) * 3
                return pixels[idx:idx + 3]
            return [0, 0, 0]

        for y in range(height):
            for x in range(width):
                r_sum, g_sum, b_sum = 0, 0, 0
                vals = []
                for ky in range(-1, 2):
                    for kx in range(-1, 2):
                        r, g, b = get_rgb(x + kx, y + ky)
                        if x < half:
                            vals.append(self.brightness(r, g, b))
                        else:
                            vals.append(self.saturation(r, g, b))

                        r_sum += r
                        g_sum += g
                        b_sum += b

                avg_val = sum(vals) / len(vals)
                idx = (y * width + x) * 3
                r, g, b = get_rgb(x, y)

                if x < half:
                    factor = avg_val / (self.brightness(r, g, b) + 1e-5)
                    rgb = [max(0, min(255, int(v * factor))) for v in (r, g, b)]
                else:
                    mean = (r + g + b) / 3
                    s = avg_val / (self.saturation(r, g, b) + 1e-5)
                    rgb = [max(0, min(255, int(mean + (v - mean) * s))) for v in (r, g, b)]

                new_pixels[idx:idx + 3] = rgb

        self.image_low = (width, height, new_pixels)
        img = tk.PhotoImage(data=self.ppm_from_bytes(width, height, new_pixels))
        self.frame2.config(image=img)
        self.frame2.image = img

    def high_convert(self):
        if not self.image_bytes:
            messagebox.showwarning("Ошибка", "Сначала загрузите изображение.")
            return

        width, height, pixels = self.image_bytes
        new_pixels = pixels.copy()
        half = width // 2

        log_kernel = [
            [-1, -2, -3, -2, -1],
            [-2, 0, 4, 0, -2],
            [-3, 4, 16, 4, -3],
            [-2, 0, 4, 0, -2],
            [-1, -2, -3, -2, -1]
        ]
        ksize = len(log_kernel)
        offset = ksize // 2
        kernel_sum = sum(abs(w) for row in log_kernel for w in row)  # для нормализации

        def get_rgb(x, y):
            if 0 <= x < width and 0 <= y < height:
                idx = (y * width + x) * 3
                return pixels[idx:idx + 3]
            return [0, 0, 0]

        for y in range(height):
            for x in range(width):
                acc = 0
                for ky in range(ksize):
                    for kx in range(ksize):
                        r, g, b = get_rgb(x + kx - offset, y + ky - offset)
                        w = log_kernel[ky][kx]
                        if x < half:
                            acc += self.brightness(r, g, b) * w
                        else:
                            acc += self.saturation(r, g, b) * w

                acc /= kernel_sum
                idx = (y * width + x) * 3
                r, g, b = get_rgb(x, y)

                if x < half:
                    val = max(0, min(255, int(self.brightness(r, g, b) + acc)))
                    rgb = [val] * 3
                else:
                    mean = (r + g + b) / 3
                    diff = acc
                    rgb = [max(0, min(255, int(mean + (v - mean) * (1 + diff)))) for v in (r, g, b)]

                new_pixels[idx:idx + 3] = rgb

        self.image_high = (width, height, new_pixels)
        img = tk.PhotoImage(data=self.ppm_from_bytes(width, height, new_pixels))
        self.frame3.config(image=img)
        self.frame3.image = img

    def save_result(self, mode="low"):
        data = self.image_low if mode == "low" else self.image_high
        if not data:
            messagebox.showwarning("Ошибка", "Нет данных для сохранения.")
            return

        width, height, pixels = data
        file_path = filedialog.asksaveasfilename(
            defaultextension=".ppm",
            filetypes=[("PPM files", "*.ppm"), ("All files", "*.*")],
            title="Сохранить результат"
        )
        if not file_path:
            return

        with open(file_path, 'wb') as f:
            f.write(f"P6\n{width} {height}\n255\n".encode())
            f.write(bytearray(pixels))

        messagebox.showinfo("Успех", f"Изображение сохранено в {file_path}")

    def ppm_from_bytes(self, width, height, pixels):
        header = f"P6\n{width} {height}\n255\n".encode()
        return header + bytearray(pixels)

def main():
    root = tk.Tk()
    pt = FilterImage(root)
    root.mainloop()


if __name__ == '__main__':
    main()