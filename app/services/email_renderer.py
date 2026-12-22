from html import escape
import re
from typing import Any

from app.schemas.design import DesignPlan
from app.services.image_search import DesignImage

MAX_EMAIL_BYTES = 100 * 1024
SAFE_IMAGE_URL_RE = re.compile(r"^(?:https?://|data:image/)", re.IGNORECASE)
SAFE_FONT_STACK = "Arial, Helvetica, sans-serif"


def _text(value: Any) -> str:
    return str(value).strip() if value is not None else ""


def _paragraphs_html(text: str, *, color: str, font_size: int = 15) -> str:
    parts = [part.strip() for part in text.splitlines() if part.strip()]
    if not parts:
        return ""
    rendered = []
    for index, part in enumerate(parts):
        margin_bottom = "0" if index == len(parts) - 1 else "12px"
        rendered.append(
            f'<p style="margin:0 0 {margin_bottom};font-family:{SAFE_FONT_STACK};'
            f'font-size:{font_size}px;line-height:1.6;color:{color};">{escape(part)}</p>'
        )
    return "".join(rendered)


def _key_points_html(
    items: list[Any],
    *,
    accent: str,
    text_color: str,
    surface: str,
    border: str,
) -> str:
    clean = [_text(item) for item in items if _text(item)]
    if not clean:
        return ""
    rows = []
    for index, item in enumerate(clean):
        row_border = "" if index == len(clean) - 1 else f"border-bottom:1px solid {border};"
        rows.append(
            f'<tr>'
            f'<td width="22" valign="top" style="padding:10px 8px 10px 0;{row_border}'
            f'font-family:{SAFE_FONT_STACK};font-size:14px;line-height:1.5;color:{accent};font-weight:bold;">&#9679;</td>'
            f'<td valign="top" style="padding:10px 0;{row_border}'
            f'font-family:{SAFE_FONT_STACK};font-size:14px;line-height:1.55;color:{text_color};">{escape(item)}</td>'
            f'</tr>'
        )
    return (
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
        f'style="width:100%;border-collapse:collapse;background-color:{surface};'
        f'border:1px solid {border};margin:0 0 20px;">'
        f'<tr><td style="padding:4px 18px;">'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
        f'style="width:100%;border-collapse:collapse;">{"".join(rows)}</table>'
        f'</td></tr></table>'
    )


def _hero_image_html(
    image: DesignImage | None,
    *,
    muted_text: str,
    border: str,
) -> str:
    if image is None or not SAFE_IMAGE_URL_RE.match(image.url or ""):
        return ""
    alt_text = "Hình ảnh minh họa chiến dịch Đại học Gia Định"
    credit = ""
    if image.photographer and image.photographer not in {"GDU"}:
        if image.is_ai_generated or image.photographer == "AI Illustration":
            credit_text = "Hình ảnh minh họa được tạo bằng AI"
        else:
            credit_text = f"Ảnh: {image.photographer}"
        credit = (
            f'<tr><td style="padding:6px 24px 0;font-family:{SAFE_FONT_STACK};'
            f'font-size:11px;line-height:1.4;color:{muted_text};text-align:right;'
            f'border-bottom:1px solid {border};">{escape(credit_text)}</td></tr>'
        )
    return (
        f'<tr><td style="padding:0;line-height:0;font-size:0;">'
        f'<img src="{escape(image.url, quote=True)}" alt="{escape(alt_text, quote=True)}" '
        f'width="600" style="display:block;width:100%;max-width:600px;height:auto;border:0;outline:none;text-decoration:none;">'
        f'</td></tr>{credit}'
    )


def render_email_html(
    content: dict[str, Any],
    plan: DesignPlan,
    images: dict[str, DesignImage] | None = None,
) -> tuple[str, list[str]]:
    """Render email-client-compatible table-based HTML with inline CSS only."""
    tokens = plan.palette.tokens
    primary = tokens["primary"]
    accent = tokens["accent"]
    background = tokens["background"]
    surface = tokens["surface"]
    text_color = tokens["text"]
    muted_text = tokens["muted_text"]
    on_primary = tokens["on_primary"]
    on_accent = tokens["on_accent"]
    border = tokens["border"]

    subjects = content.get("subject_options", [])
    subject = _text(subjects[0]) if isinstance(subjects, list) and subjects else ""
    preheader = _text(content.get("preheader"))
    heading = _text(content.get("heading")) or subject or "Thông tin từ Đại học Gia Định"
    body_text = _text(content.get("body"))
    key_points = content.get("key_points") if isinstance(content.get("key_points"), list) else []
    cta_label = _text(content.get("cta_label"))
    closing = _text(content.get("closing"))

    hero_image = None
    if images:
        for slot in ("email_header", "email_body", "key_points", "cta"):
            if slot in images:
                hero_image = images[slot]
                break
        if hero_image is None:
            hero_image = next(iter(images.values()), None)

    preheader_block = (
        f'<div style="display:none;max-height:0;overflow:hidden;opacity:0;'
        f'font-size:1px;line-height:1px;color:{background};">{escape(preheader)}</div>'
        if preheader
        else ""
    )

    eyebrow_block = (
        f'<p style="margin:0 0 8px;font-family:{SAFE_FONT_STACK};font-size:12px;'
        f'line-height:1.4;font-weight:bold;letter-spacing:0.6px;text-transform:uppercase;'
        f'color:{accent};">{escape(subject)}</p>'
        if subject
        else ""
    )

    key_points_block = _key_points_html(
        key_points,
        accent=accent,
        text_color=text_color,
        surface=background,
        border=border,
    )

    cta_block = (
        f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 24px;">'
        f'<tr><td align="center" bgcolor="{accent}" style="background-color:{accent};border-radius:6px;">'
        f'<a href="{{{{link_cta}}}}" target="_blank" '
        f'style="display:inline-block;padding:13px 26px;font-family:{SAFE_FONT_STACK};'
        f'font-size:14px;line-height:1.2;font-weight:bold;color:{on_accent};text-decoration:none;'
        f'border-radius:6px;">{escape(cta_label)}</a>'
        f'</td></tr></table>'
        if cta_label
        else ""
    )

    closing_block = (
        f'<p style="margin:0;padding-top:16px;border-top:1px solid {border};'
        f'font-family:{SAFE_FONT_STACK};font-size:14px;line-height:1.6;color:{muted_text};">'
        f'{escape(closing)}</p>'
        if closing
        else ""
    )

    html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="X-UA-Compatible" content="IE=edge">
<title>{escape(subject or heading)}</title>
</head>
<body style="margin:0;padding:0;background-color:{background};color:{text_color};font-family:{SAFE_FONT_STACK};">
{preheader_block}
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="{background}" style="width:100%;border-collapse:collapse;background-color:{background};">
<tr>
<td align="center" style="padding:24px 12px;">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" bgcolor="{surface}" style="width:100%;max-width:600px;border-collapse:collapse;background-color:{surface};border:1px solid {border};">
<tr>
<td bgcolor="{primary}" style="background-color:{primary};padding:22px 28px;border-bottom:4px solid {accent};">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%;border-collapse:collapse;">
<tr>
<td width="44" valign="middle">
<table role="presentation" width="34" height="34" cellpadding="0" cellspacing="0" border="0" style="border:2px solid {accent};border-collapse:collapse;">
<tr><td align="center" valign="middle" style="font-family:{SAFE_FONT_STACK};font-size:15px;font-weight:bold;color:{accent};line-height:1;">G</td></tr>
</table>
</td>
<td valign="middle" style="font-family:{SAFE_FONT_STACK};font-size:13px;font-weight:bold;letter-spacing:0.8px;text-transform:uppercase;color:{on_primary};line-height:1.3;">
Trường Đại học Gia Định
</td>
</tr>
</table>
</td>
</tr>
{_hero_image_html(hero_image, muted_text=muted_text, border=border)}
<tr>
<td style="padding:28px 28px 24px;">
{eyebrow_block}
<h1 style="margin:0 0 16px;font-family:{SAFE_FONT_STACK};font-size:24px;line-height:1.3;font-weight:bold;color:{text_color};">{escape(heading)}</h1>
<div style="margin:0 0 20px;">{_paragraphs_html(body_text, color=text_color, font_size=15)}</div>
{key_points_block}
{cta_block}
{closing_block}
</td>
</tr>
<tr>
<td bgcolor="{background}" style="background-color:{background};padding:18px 28px;border-top:1px solid {border};font-family:{SAFE_FONT_STACK};font-size:12px;line-height:1.6;color:{muted_text};text-align:center;">
Bạn nhận email này vì đã đồng ý nhận thông tin từ Trường Đại học Gia Định.<br>
<a href="{{{{link_huy}}}}" target="_blank" style="color:{primary};text-decoration:underline;">Hủy đăng ký nhận tin</a>
</td>
</tr>
</table>
</td>
</tr>
</table>
</body>
</html>"""

    warnings: list[str] = []
    byte_size = len(html.encode("utf-8"))
    if byte_size > MAX_EMAIL_BYTES:
        kb = round(byte_size / 1024)
        warnings.append(
            f"HTML email nặng {kb} KB (> 100 KB); Gmail có thể cắt bớt phần cuối email."
        )
    return html, warnings
