#!/usr/bin/env python3
"""상품 JSON 하나로 상세페이지·인스타 카드·블로그 초안을 만들고 금지 표현까지 검사한다.

쓰는 법 (marketing 폴더 기준):
  python3 tools/build.py products/예시_감귤.json                 # 전부
  python3 tools/build.py products/예시_감귤.json --only detail   # detail / cards / blog 중 골라서
  python3 tools/build.py link <스토어상품주소> --source instagram --medium reels --detail 감귤_0105
결과: out/<id>/ 아래 detail.png(860px 한 장) + detail_01.png…(나눠 올리기용) · card_1.png… · blog.md · 검사 결과
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlencode, urlsplit, urlunsplit, parse_qsl

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent          # marketing/
TOOLS = ROOT / "tools"
COLORS = {  # 품목군별 색 (main, soft)
    "과일": ("#E8772E", "#FFF4EA"),
    "수산물": ("#1F6FB2", "#EEF5FB"),
    "김·건어물·쌀": ("#5B6B2F", "#F4F5EC"),
    "채소·가공품": ("#3E8E41", "#EFF7EE"),
}
SPLIT_H = 1500  # 스마트에디터에 나눠 올릴 때 한 장 높이(px)


def nt_link(url, source, medium, detail=None, keyword=None):
    """스마트스토어 유입 추적 링크(NT 파라미터). source·medium 필수."""
    parts = urlsplit(url)
    q = dict(parse_qsl(parts.query))
    q.update({"nt_source": source, "nt_medium": medium})
    if detail:
        q["nt_detail"] = detail
    if keyword:
        q["nt_keyword"] = keyword
    return urlunsplit(parts._replace(query=urlencode(q)))


def env():
    e = Environment(loader=FileSystemLoader(ROOT / "templates"), undefined=StrictUndefined, autoescape=False)
    e.globals["img"] = lambda rel: (ROOT / rel).resolve().as_uri()
    e.globals["font_dir"] = (ROOT / "fonts").resolve().as_uri()
    return e


def render_png(mode, html, out, arg):
    r = subprocess.run(["node", str(TOOLS / "render.cjs"), mode, str(html), str(out), str(arg)],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"그림 만들기 실패: {r.stderr[-800:]}")
    return r.stdout.split()


def split_long(png, outdir):
    im = Image.open(png)
    files = []
    for i, top in enumerate(range(0, im.height, SPLIT_H), 1):
        f = outdir / f"detail_{i:02d}.png"
        im.crop((0, top, im.width, min(top + SPLIT_H, im.height))).save(f)
        files.append(f)
    return files


def check(paths, detail=False):
    args = [sys.executable, str(TOOLS / "check_copy.py")] + (["--detail"] if detail else []) + [str(p) for p in paths]
    r = subprocess.run(args, capture_output=True, text=True)
    return r.stdout


def build(product_path, only):
    p = json.loads(Path(product_path).read_text(encoding="utf-8"))
    out = ROOT / "out" / p["id"]
    out.mkdir(parents=True, exist_ok=True)
    main, soft = COLORS.get(p["품목군"], ("#333333", "#F5F5F5"))
    ctx = {"p": p, "color": {"main": main, "soft": soft}}
    e = env()
    report = []

    if "detail" in only:
        html = out / "detail.html"
        html.write_text(e.get_template("detail.html.j2").render(**ctx), encoding="utf-8")
        png = out / "detail.png"
        render_png("page", html, png, 860)
        parts = split_long(png, out)
        print(f"상세: {png} (나눔 {len(parts)}장)")
        report.append(check([html], detail=True))

    if "cards" in only:
        photos = p.get("카드사진") or (p["생산자"]["사진"] + ([p["크기사진"]] if p.get("크기사진") else []))
        html = out / "cards.html"
        html.write_text(e.get_template("card.html.j2").render(photos=photos, **ctx), encoding="utf-8")
        files = render_png("cards", html, out / "card", ".card")
        print(f"카드: {len(files)}장 → {out}/card_N.png")
        report.append(check([html]))

    if "blog" in only:
        b = p["블로그"]
        link = nt_link(b["링크"], "naver_blog", "post", p.get("nt_id", p["id"]))
        md = out / "blog.md"
        md.write_text(e.get_template("blog.md.j2").render(b=b, link=link, **ctx), encoding="utf-8")
        print(f"블로그: {md}")
        report.append(check([md]))

    (out / "검사결과.txt").write_text("\n".join(report), encoding="utf-8")
    print("\n".join(report))


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "link":
        ap = argparse.ArgumentParser()
        ap.add_argument("cmd"); ap.add_argument("url")
        ap.add_argument("--source", required=True, help="instagram / naver_clip / naver_blog / youtube / kakao")
        ap.add_argument("--medium", required=True, help="reels / story / bio / clip / post / message")
        ap.add_argument("--detail"); ap.add_argument("--keyword")
        a = ap.parse_args()
        print(nt_link(a.url, a.source, a.medium, a.detail, a.keyword))
        return
    ap = argparse.ArgumentParser()
    ap.add_argument("product")
    ap.add_argument("--only", default="detail,cards,blog")
    a = ap.parse_args()
    build(a.product, set(a.only.split(",")))


if __name__ == "__main__":
    main()
