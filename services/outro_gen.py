import os
import qrcode
from PIL import Image, ImageDraw, ImageFont

def generate_outro(
    channel_name: str,
    channel_url: str,
    width: int = 1280,
    height: int = 720,
    output_path: str = "output/outro.png",
) -> str:
    img = Image.new("RGB", (width, height), (8, 8, 16))
    draw = ImageDraw.Draw(img)

    for y in range(height):
        t = y / height
        draw.line([(0, y), (width, y)], fill=(int(8+t*18), int(8+t*8), int(16+t*35)))

    try:
        f_big   = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 56)
        f_mid   = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 32)
        f_small = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 22)
    except OSError:
        f_big = f_mid = f_small = ImageFont.load_default()

    # Текст зверху по центру
    draw.text((width//2 - 300, 40), channel_name, font=f_big, fill=(255, 255, 255))
    draw.text((width//2 - 150, 120), "Subscribe!", font=f_mid, fill=(200, 200, 255))
    draw.text((width//2 - 200, 170), channel_url, font=f_small, fill=(140, 140, 210))

    # QR знизу по центру
    qr = qrcode.QRCode(version=2, box_size=7, border=2,
                       error_correction=qrcode.constants.ERROR_CORRECT_H)
    qr.add_data(channel_url)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="white", back_color=(12,12,24)).convert("RGB")
    qs = 260
    qr_img = qr_img.resize((qs, qs))
    qx = (width - qs) // 2
    qy = height - qs - 40
    img.paste(qr_img, (qx, qy))
    draw.text((qx + qs//2 - 40, qy + qs + 5), "Scan QR", font=f_small, fill=(180, 180, 255))

    img.save(output_path)
    return output_path