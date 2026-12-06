"""重建本示例自行绘制的图标；不读取、提取或复制游戏美术。

python tools/build_icons.py --texture-converter "<TextureConverter.exe>"
需要 Pillow，以及本机官方 Mod Tools 的 TextureConverter。
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import argparse
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def picture(kind, mint=False, size=128):
    image = Image.new("RGBA", (size, size))
    draw = ImageDraw.Draw(image)
    scale = size / 128
    def box(x): return tuple(round(n * scale) for n in x)
    palette = json.loads((ROOT / "source-art/palette.json").read_text(encoding="utf-8"))
    fill = palette["mint" if mint else "default"]
    edge = palette["outline"]
    if kind == "token":
        draw.polygon([box(p) for p in [(30, 22), (85, 14), (110, 66), (75, 110), (20, 83)]], fill=fill, outline=edge, width=max(1, round(5 * scale)))
        draw.line([box(p) for p in [(37, 36), (69, 47), (82, 87)]], fill="white", width=max(1, round(5 * scale)))
    elif kind == "blade":
        draw.polygon([box(p) for p in [(68, 9), (91, 46), (68, 61), (45, 46)]], fill=fill, outline=edge, width=max(1, round(4 * scale)))
        draw.line([box(p) for p in [(68, 54), (39, 116)]], fill=edge, width=max(1, round(12 * scale)))
        draw.line([box(p) for p in [(68, 54), (39, 116)]], fill=fill, width=max(1, round(6 * scale)))
    elif kind == "hat":
        draw.ellipse(box((13, 76, 115, 110)), fill=fill, outline=edge, width=max(1, round(4 * scale)))
        draw.rectangle(box((33, 20 if mint else 48, 95, 89)), fill=fill, outline=edge, width=max(1, round(4 * scale)))
        draw.rectangle(box((37, 68, 91, 80)), fill="white")
    else:
        draw.ellipse(box((21, 14, 107, 101)), fill=fill, outline=edge, width=max(1, round(5 * scale)))
        draw.ellipse(box((40, 48, 50, 63)), fill=edge)
        draw.ellipse(box((78, 48, 88, 63)), fill=edge)
        draw.arc(box((48, 65, 80, 83)), 0, 180, fill=edge, width=max(1, round(3 * scale)))
        draw.polygon([box(p) for p in [(46, 103), (82, 103), (105, 124), (23, 124)]], fill=fill, outline=edge)
    return image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--texture-converter", required=True)
    args = parser.parse_args()
    source = ROOT / "source-art/generated"
    source.mkdir(parents=True, exist_ok=True)

    def emit(relative, image, elements):
        target = ROOT / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        png = source / (relative.replace("/", "__") + ".png")
        image.save(png)
        subprocess.run([args.texture_converter, "-i", str(png), "-o", str(target.with_suffix(".tex")), "-p", "opengl", "-f", "bc3", "--mipmap", "--premultiply"], check=True)
        xml = ['<Atlas>', f'  <Texture filename="{target.name}.tex" />', '  <Elements>']
        for name, uv in elements:
            xml.append(f'    <Element name="{name}" u1="{uv[0]}" u2="{uv[1]}" v1="{uv[2]}" v2="{uv[3]}" />')
        xml.extend(['  </Elements>', '</Atlas>'])
        target.with_suffix(".xml").write_text("\n".join(xml) + "\n", encoding="utf-8", newline="\n")

    atlas = Image.new("RGBA", (512, 128))
    elements = []
    icons = [("kbskin_demo", "face", False), ("kbskin_demo_mint", "face", True)]
    for kind in ["token", "blade", "hat"]:
        for mint in [False, True]:
            icons.append((f"kbskin_demo_{kind}" + ("_mint" if mint else ""), kind, mint))
    for i, (name, kind, mint) in enumerate(icons):
        atlas.paste(picture(kind, mint, 64), (i * 64, 32))
        # 半像素内缩，避免相邻小图漏色；图集从左到右各占 1/8。
        elements.append((name + ".tex", ((i * 64 + .5) / 512, ((i + 1) * 64 - .5) / 512, 32.5 / 128, 95.5 / 128)))
    emit("images/inventoryimages/kbskin_demo", atlas, elements)
    for name, mint in [("kbskin_demo", False), ("kbskin_demo_none", False), ("kbskin_demo_mint", True)]:
        emit("bigportraits/" + name, picture("face", mint, 256), [(name + ".tex", (0, 1, 0, 1)), (name + "_oval.tex", (0, 1, 0, 1))])
    for name in ["avatar_kbskin_demo", "avatar_ghost_kbskin_demo", "self_inspect_kbskin_demo"]:
        emit("images/avatars/" + name, picture("face", "ghost" in name, 64), [(name + ".tex", (0, 1, 0, 1))])
    emit("images/map_icons/kbskin_demo", picture("face", False, 64), [("kbskin_demo.tex", (0, 1, 0, 1))])
    title = Image.new("RGBA", (512, 128))
    draw = ImageDraw.Draw(title)
    draw.text((15, 32), "SKIN DEMO", fill=(233, 220, 190), font=ImageFont.load_default(size=54))
    emit("images/names_kbskin_demo", title, [("kbskin_demo.tex", (0, 1, 0, 1))])
    # 与公开仓库的 LF 策略一致，避免克隆后清单中的文本字节发生变化。
    files = [
        {"path": file.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(file.read_bytes()).hexdigest()}
        for file in sorted(ROOT.rglob("*"))
        if file.is_file() and file.name != "BUILD-MANIFEST.json"
    ]
    (ROOT / "BUILD-MANIFEST.json").write_text(
        json.dumps({"version": "0.1.0", "source_build": "765779", "files": files}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )
    print("Generated original example icons and portraits.")


if __name__ == "__main__":
    main()
