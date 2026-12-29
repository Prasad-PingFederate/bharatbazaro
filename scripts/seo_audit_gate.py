#!/usr/bin/env python3
"""
Standalone, zero-dependency SEO & Affiliate Hygiene Regression Gate for BharatBazaro.

Checks all HTML files in the repository (skipping .git, node_modules, tests, etc.) in <3s:
  P0 (CI blockers — non-zero exit if any fail):
    - Valid JSON-LD syntax (zero parse errors)
    - BreadcrumbList schema on all indexable subpages (non-root, non-noindex, non-redirect)
    - canonical + hreflang="en-IN" present and consistent on all indexable pages
    - 0 render-blocking Google Fonts stylesheets (excluding <noscript> and preload/onload)
    - 0 <img> missing width/height on local assets or hub (non-/deal/) pages
    - 0 internal <a href> links hitting vercel.json permanent (308) redirects or missing files
    - 0 indexable orphan pages (0 inbound internal links from non-redirect HTML pages)
    - 0 noindex pages listed in sitemap.xml
    - 0 Amazon URLs routed through Cuelinks (linksredirect.com / clnk.in)

  P1 (warnings — reported honestly, do not force exit 1):
    - Decoded <title> <= 68 chars
    - Decoded <meta name="description"> <= 165 chars
    - <img> missing width/height on /deal/ external images
    - Missing RSS alternate / og:image:width|height / twitter:* cards on hub pages

Usage:
  python scripts/seo_audit_gate.py
  python scripts/seo_audit_gate.py --json
  python scripts/seo_audit_gate.py --root C:\\B4igoAnti\\bharatbazaro
"""

from __future__ import annotations

import argparse
import html as html_lib
import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
from urllib.parse import parse_qs, unquote, urlparse

SITE_HOSTS = {"bharatbazaro.com", "www.bharatbazaro.com"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".vercel", ".pytest_cache", "tests", ".github"}
TITLE_MAX = 68
META_DESC_MAX = 165
NON_HTML_EXTS = {
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".ico", ".avif",
    ".css", ".js", ".mjs", ".json", ".xml", ".txt", ".pdf", ".woff", ".woff2",
    ".map", ".webmanifest", ".csv",
}
KNOWN_REWRITE_PREFIXES = ("/api/", "/api", "/go/", "/go", "/a/", "/a", "/out", "/admin", "/db")

# Precompiled regexes (fast across 500+ files)
RE_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
RE_SCRIPT_STYLE = re.compile(r"<(script|style)\b[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)
RE_NOSCRIPT = re.compile(r"<noscript\b[^>]*>.*?</noscript>", re.IGNORECASE | re.DOTALL)
RE_JSONLD = re.compile(
    r'<script\b[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.IGNORECASE | re.DOTALL,
)
RE_TITLE = re.compile(r"<title\b[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
RE_TAG = re.compile(r"<(meta|link|img|a)\b[^>]*>", re.IGNORECASE)
RE_ATTR = re.compile(r'([a-zA-Z_:][-a-zA-Z0-9_:.]*)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s"\'=<>`]+))')
RE_META_REFRESH = re.compile(r'http-equiv\s*=\s*["\']?refresh["\']?', re.IGNORECASE)
RE_AMAZON_HOST = re.compile(r"(?:^|\.)(?:amazon\.(?:in|com)|amzn\.(?:to|in))$", re.IGNORECASE)
RE_CUELINKS_HOST = re.compile(r"(?:^|\.)(?:linksredirect\.com|clnk\.in)$", re.IGNORECASE)


def parse_attrs(tag: str) -> Dict[str, str]:
    attrs: Dict[str, str] = {}
    for m in RE_ATTR.finditer(tag):
        key = m.group(1).lower()
        val = m.group(2) if m.group(2) is not None else (m.group(3) if m.group(3) is not None else m.group(4))
        attrs[key] = html_lib.unescape(val or "")
    return attrs


def has_schema_type(obj: Any, target: str) -> bool:
    if isinstance(obj, dict):
        t = obj.get("@type")
        if t == target or (isinstance(t, list) and target in t):
            return True
        for v in obj.values():
            if has_schema_type(v, target):
                return True
    elif isinstance(obj, list):
        for item in obj:
            if has_schema_type(item, target):
                return True
    return False


def compile_vercel_redirects(root: Path) -> Tuple[Set[str], List[re.Pattern[str]], Set[str]]:
    """Return (exact_permanent_sources, regex_permanent_sources, exact_rewrite_paths)."""
    exact: Set[str] = set()
    patterns: List[re.Pattern[str]] = []
    rewrites: Set[str] = set()
    vj = root / "vercel.json"
    if not vj.exists():
        return exact, patterns, rewrites
    data = json.loads(vj.read_text(encoding="utf-8"))
    for rule in data.get("redirects", []):
        if not rule.get("permanent"):
            continue
        # Host-scoped redirects (e.g. admin.bharatbazaro.com) do not apply to main site links
        if rule.get("has"):
            continue
        src = str(rule.get("source") or "").strip()
        if not src:
            continue
        if ":" in src or "(" in src:
            # Convert Vercel pattern /deal/:asin([A-Za-z0-9]{10}) -> ^/deal/([A-Za-z0-9]{10})$
            rx = re.sub(r":[A-Za-z0-9_]+(\([^)]*\))", r"\1", src)
            rx = re.sub(r":[A-Za-z0-9_]+", r"[^/]+", rx)
            try:
                patterns.append(re.compile(f"^{rx}$"))
            except re.error:
                pass
        else:
            exact.add(src)
    for rw in data.get("rewrites", []):
        src = str(rw.get("source") or "").strip()
        if src and "(" not in src and ":" not in src:
            rewrites.add(src)
    return exact, patterns, rewrites


def hits_permanent_redirect(path: str, exact: Set[str], patterns: List[re.Pattern[str]]) -> bool:
    if path in exact:
        return True
    return any(p.match(path) for p in patterns)


def path_to_rel_url(file_path: Path, root: Path) -> str:
    rel = file_path.relative_to(root).as_posix()
    return f"/{rel}"


def normalize_internal_href(href: str, current_url: str) -> Optional[str]:
    raw = (href or "").strip()
    if not raw or raw.startswith(("#", "mailto:", "tel:", "javascript:", "data:", "sms:", "whatsapp:")):
        return None
    if raw.startswith("//"):
        raw = f"https:{raw}"
    parsed = urlparse(raw)
    if parsed.scheme in ("http", "https"):
        if (parsed.hostname or "").lower() not in SITE_HOSTS:
            return None
        path = parsed.path or "/"
    elif parsed.scheme:
        return None
    else:
        path = parsed.path
        if not path:
            return None
        if not path.startswith("/"):
            base_dir = current_url.rsplit("/", 1)[0]
            if not base_dir:
                base_dir = ""
            parts: List[str] = []
            for seg in f"{base_dir}/{path}".split("/"):
                if not seg or seg == ".":
                    continue
                if seg == "..":
                    if parts:
                        parts.pop()
                else:
                    parts.append(seg)
            path = "/" + "/".join(parts)
    if len(path) > 1 and path.endswith("/"):
        # Preserve trailing slash only for directory check
        return path
    return path


def build_file_index(root: Path) -> Tuple[Set[str], List[Path]]:
    """Walk repo once to build an in-memory set of URL paths and HTML file list (avoids thousands of stat calls)."""
    file_urls: Set[str] = set()
    html_files: List[Path] = []
    stack: List[Path] = [root]
    import os
    while stack:
        cur = stack.pop()
        try:
            with os.scandir(cur) as it:
                for entry in it:
                    name = entry.name
                    if entry.is_dir(follow_symlinks=False):
                        if name not in SKIP_DIRS:
                            stack.append(Path(entry.path))
                    elif entry.is_file(follow_symlinks=False):
                        p = Path(entry.path)
                        rel_url = "/" + p.relative_to(root).as_posix()
                        file_urls.add(rel_url)
                        if name.endswith(".html"):
                            html_files.append(p)
        except OSError:
            continue
    html_files.sort()
    return file_urls, html_files


def resolve_in_index(url_path: str, file_urls: Set[str]) -> Optional[str]:
    clean = unquote(url_path) if "%" in url_path else url_path
    if clean == "/":
        return "/index.html" if "/index.html" in file_urls else None
    if clean.endswith("/"):
        cand = clean + "index.html"
        return cand if cand in file_urls else None
    if clean in file_urls:
        return clean
    cand = clean + "/index.html"
    return cand if cand in file_urls else None


def is_amazon_via_cuelinks(href: str) -> bool:
    parsed = urlparse((href or "").strip())
    host = (parsed.hostname or "").lower()
    if not RE_CUELINKS_HOST.search(host):
        return False
    qs = parse_qs(parsed.query)
    candidates: List[str] = []
    for k in ("url", "u", "dest", "redirect", "target", "to"):
        candidates.extend(qs.get(k, []))
    if not candidates:
        candidates.append(parsed.query)
    for raw_target in candidates:
        cur = raw_target
        for _ in range(3):
            dec = unquote(cur)
            if dec == cur:
                break
            cur = dec
        tp = urlparse(cur)
        thost = (tp.hostname or "").lower()
        if thost and RE_AMAZON_HOST.search(thost):
            return True
        if "amazon.in" in cur.lower() or "amzn.to" in cur.lower():
            # Verify it's actually a URL target and not a product slug mentioning amazon
            if re.search(r"https?://(?:[^/]*\.)?(?:amazon\.(?:in|com)|amzn\.(?:to|in))(?:/|$|\?)", cur, re.IGNORECASE):
                return True
    return False


def load_sitemap_urls(root: Path) -> List[str]:
    sm = root / "sitemap.xml"
    if not sm.exists():
        return []
    tree = ET.parse(sm)
    xml_root = tree.getroot()
    locs: List[str] = []
    for elem in xml_root.iter():
        if elem.tag.endswith("loc") and elem.text:
            locs.append(elem.text.strip())
    return locs


def is_canonical_url_match(canonical: str, hreflang_url: str) -> bool:
    c = (canonical or "").strip()
    h = (hreflang_url or "").strip()
    if not c or not h:
        return False
    return c == h


def _scan_one_file(
    fp: Path,
    root: Path,
    exact_redirects: Set[str],
    regex_redirects: List[re.Pattern[str]],
    exact_rewrites: Set[str],
    file_urls: Set[str],
) -> Dict[str, Any]:
    rel_url = path_to_rel_url(fp, root)
    is_deal_page = rel_url.startswith("/deal/")
    is_daily_archive = rel_url.startswith("/deals/") and rel_url != "/deals/"
    is_hub_page = not is_deal_page and not is_daily_archive and rel_url not in ("/404.html", "/promote.html", "/db-explorer.html", "/track-b.html")

    res: Dict[str, Any] = {
        "rel_url": rel_url,
        "is_indexable": False,
        "is_noindex": False,
        "p0": defaultdict(list),
        "p1": defaultdict(list),
        "inbound": set(),
    }

    try:
        raw = fp.read_text(encoding="utf-8")
    except Exception as exc:
        res["p0"]["jsonld_parse_errors"].append({"page": rel_url, "detail": f"read error: {exc}"})
        return res

    no_comments = RE_COMMENT.sub("", raw) if "<!--" in raw else raw
    is_redirect_stub = hits_permanent_redirect(rel_url, exact_redirects, regex_redirects) or bool(
        len(no_comments) < 4000 and RE_META_REFRESH.search(no_comments)
    )

    # 1. JSON-LD validation
    has_breadcrumb = False
    if "ld+json" in no_comments.lower():
        for idx, jm in enumerate(RE_JSONLD.finditer(no_comments), 1):
            payload = jm.group(1).strip()
            if not payload:
                res["p0"]["jsonld_parse_errors"].append({"page": rel_url, "detail": f"empty JSON-LD block #{idx}"})
                continue
            try:
                parsed_ld = json.loads(payload)
                if has_schema_type(parsed_ld, "BreadcrumbList"):
                    has_breadcrumb = True
            except json.JSONDecodeError as exc:
                res["p0"]["jsonld_parse_errors"].append({"page": rel_url, "detail": f"block #{idx}: {exc}"})

    # Strip <script>, <style> for HTML tag checks
    html_body_no_js = RE_SCRIPT_STYLE.sub("", no_comments)
    # Track <noscript> ranges via blanking them only for <link> font checks (keeps single pass!)
    noscript_spans: List[Tuple[int, int]] = []
    if "<noscript" in html_body_no_js.lower():
        noscript_spans = [m.span() for m in RE_NOSCRIPT.finditer(html_body_no_js)]

    def _in_noscript(pos: int) -> bool:
        return any(s <= pos < e for s, e in noscript_spans)

    robots_content = ""
    meta_desc = ""
    og_img_w = False
    og_img_h = False
    tw_fields: Set[str] = set()
    canonical = ""
    hreflang_en_in = ""
    has_rss = False

    # Single-pass scan for <meta>, <link>, <img>, <a>
    for tm in RE_TAG.finditer(html_body_no_js):
        tag_name = tm.group(1).lower()
        tag_text = tm.group(0)
        if tag_name == "meta":
            a = parse_attrs(tag_text)
            name = a.get("name", "").lower()
            prop = a.get("property", "").lower()
            content = a.get("content", "")
            if name == "robots":
                robots_content = content.lower()
            elif name == "description" and not meta_desc:
                meta_desc = content.strip()
            elif prop == "og:image:width" and content.strip():
                og_img_w = True
            elif prop == "og:image:height" and content.strip():
                og_img_h = True
            elif name in ("twitter:title", "twitter:description", "twitter:image") and content.strip():
                tw_fields.add(name)
        elif tag_name == "link":
            if _in_noscript(tm.start()):
                continue
            a = parse_attrs(tag_text)
            rel_tokens = set(a.get("rel", "").lower().split())
            href = a.get("href", "").strip()
            if "canonical" in rel_tokens and href:
                canonical = href
            if "alternate" in rel_tokens and a.get("hreflang", "").lower() == "en-in" and href:
                hreflang_en_in = href
            if "alternate" in rel_tokens and a.get("type", "").lower() == "application/rss+xml":
                has_rss = True
            if "fonts.googleapis.com" in href.lower() and "stylesheet" in rel_tokens:
                if "onload" not in a and a.get("media", "").lower() != "print":
                    res["p0"]["render_blocking_google_fonts"].append({"page": rel_url, "detail": href})
        elif tag_name == "img":
            a = parse_attrs(tag_text)
            src = a.get("src", "").strip()
            if not src or src.startswith("data:"):
                continue
            w = a.get("width", "").strip()
            h = a.get("height", "").strip()
            if not w or not h:
                parsed_src = urlparse(src)
                is_local = (not parsed_src.scheme) or ((parsed_src.hostname or "").lower() in SITE_HOSTS)
                if is_local or not is_deal_page:
                    res["p0"]["img_missing_dimensions_local_or_hub"].append({
                        "page": rel_url,
                        "detail": f"src={src[:80]} width={w or '-'} height={h or '-'}",
                    })
                else:
                    res["p1"]["img_missing_dimensions_deal_external"].append({
                        "page": rel_url,
                        "detail": f"src={src[:80]} width={w or '-'} height={h or '-'}",
                    })
        elif tag_name == "a" and not is_redirect_stub:
            a = parse_attrs(tag_text)
            href = a.get("href", "").strip()
            if not href:
                continue
            if is_amazon_via_cuelinks(href):
                res["p0"]["amazon_via_cuelinks"].append({"page": rel_url, "detail": href[:120]})
            norm = normalize_internal_href(href, rel_url)
            if not norm:
                continue
            if norm in exact_rewrites or any(norm.startswith(pref) for pref in ("/api/", "/go/", "/a/", "/admin/")):
                continue
            if norm in ("/api", "/go", "/a", "/out", "/admin", "/db"):
                continue
            if hits_permanent_redirect(norm, exact_redirects, regex_redirects):
                res["p0"]["internal_links_to_308_redirects"].append({"page": rel_url, "detail": norm})
                continue
            ext = Path(norm).suffix.lower()
            resolved_url = resolve_in_index(norm, file_urls)
            if resolved_url is None:
                res["p0"]["internal_links_missing_files"].append({"page": rel_url, "detail": norm})
                continue
            if ext in NON_HTML_EXTS:
                continue
            if resolved_url != rel_url:
                res["inbound"].add(resolved_url)

    is_noindex = ("noindex" in robots_content) or (rel_url in ("/404.html", "/promote.html", "/db-explorer.html", "/track-b.html"))
    res["is_noindex"] = is_noindex

    is_indexable = (not is_noindex) and (not is_redirect_stub)
    res["is_indexable"] = is_indexable
    if is_indexable:
        if rel_url != "/index.html" and not has_breadcrumb:
            res["p0"]["missing_breadcrumb_indexable_subpages"].append({"page": rel_url, "detail": "missing BreadcrumbList JSON-LD"})
        if not canonical or not hreflang_en_in:
            res["p0"]["hreflang_canonical_mismatch"].append({
                "page": rel_url,
                "detail": f"canonical={canonical or '<missing>'} hreflang_en_IN={hreflang_en_in or '<missing>'}",
            })
        elif not is_canonical_url_match(canonical, hreflang_en_in):
            res["p0"]["hreflang_canonical_mismatch"].append({
                "page": rel_url,
                "detail": f"mismatch canonical={canonical} vs hreflang_en_IN={hreflang_en_in}",
            })
        title_match = RE_TITLE.search(html_body_no_js)
        if title_match:
            title_dec = re.sub(r"\s+", " ", html_lib.unescape(title_match.group(1))).strip()
            if len(title_dec) > TITLE_MAX:
                res["p1"]["title_over_68"].append({"page": rel_url, "detail": f"len={len(title_dec)}: {title_dec[:80]}"})
        if meta_desc:
            desc_dec = re.sub(r"\s+", " ", meta_desc).strip()
            if len(desc_dec) > META_DESC_MAX:
                res["p1"]["meta_desc_over_165"].append({"page": rel_url, "detail": f"len={len(desc_dec)}: {desc_dec[:80]}"})
        if is_hub_page:
            if not has_rss:
                res["p1"]["missing_rss_on_hub"].append({"page": rel_url, "detail": "missing RSS alternate link"})
            if not (og_img_w and og_img_h):
                res["p1"]["missing_og_image_dims_on_hub"].append({"page": rel_url, "detail": f"width={og_img_w} height={og_img_h}"})
            missing_tw = {"twitter:title", "twitter:description", "twitter:image"} - tw_fields
            if missing_tw:
                res["p1"]["missing_twitter_card_fields_on_hub"].append({"page": rel_url, "detail": f"missing {sorted(missing_tw)}"})

    return res


def run_audit(root: Path) -> Dict[str, Any]:
    t0 = time.perf_counter()
    exact_redirects, regex_redirects, exact_rewrites = compile_vercel_redirects(root)
    sitemap_urls = load_sitemap_urls(root)
    file_urls, html_files = build_file_index(root)

    p0: Dict[str, List[Dict[str, str]]] = {
        "jsonld_parse_errors": [],
        "missing_breadcrumb_indexable_subpages": [],
        "hreflang_canonical_mismatch": [],
        "render_blocking_google_fonts": [],
        "img_missing_dimensions_local_or_hub": [],
        "internal_links_to_308_redirects": [],
        "internal_links_missing_files": [],
        "orphan_indexable_pages": [],
        "noindex_in_sitemap": [],
        "amazon_via_cuelinks": [],
    }
    p1: Dict[str, List[Dict[str, str]]] = {
        "title_over_68": [],
        "meta_desc_over_165": [],
        "img_missing_dimensions_deal_external": [],
        "missing_rss_on_hub": [],
        "missing_og_image_dims_on_hub": [],
        "missing_twitter_card_fields_on_hub": [],
    }

    inbound_links: Dict[str, Set[str]] = defaultdict(set)
    indexable_pages: Set[str] = set()
    noindex_urls: Set[str] = set()

    results = [
        _scan_one_file(fp, root, exact_redirects, regex_redirects, exact_rewrites, file_urls)
        for fp in html_files
    ]

    for res in results:
        rel_url = res["rel_url"]
        if res["is_noindex"]:
            noindex_urls.add(rel_url)
        if res["is_indexable"]:
            indexable_pages.add(rel_url)
        for k, items in res["p0"].items():
            p0[k].extend(items)
        for k, items in res["p1"].items():
            p1[k].extend(items)
        for tgt in res["inbound"]:
            inbound_links[tgt].add(rel_url)

    # 7. Orphan indexable pages (0 inbound internal links, excluding /index.html)
    for url in sorted(indexable_pages):
        if url == "/index.html":
            continue
        if len(inbound_links.get(url, ())) == 0:
            p0["orphan_indexable_pages"].append({"page": url, "detail": "0 inbound internal links"})

    # 8. Noindex pages in sitemap.xml
    for sm_url in sitemap_urls:
        parsed = urlparse(sm_url)
        sm_path = parsed.path or "/"
        if sm_path == "/":
            sm_path = "/index.html"
        if sm_path in noindex_urls:
            p0["noindex_in_sitemap"].append({"page": sm_path, "detail": sm_url})
        else:
            resolved_url = resolve_in_index(sm_path, file_urls)
            if resolved_url is not None and resolved_url in noindex_urls:
                p0["noindex_in_sitemap"].append({"page": resolved_url, "detail": sm_url})

    elapsed = time.perf_counter() - t0
    p0_total = sum(len(v) for v in p0.values())
    p1_total = sum(len(v) for v in p1.values())
    return {
        "root": str(root),
        "elapsed_seconds": round(elapsed, 3),
        "html_files_scanned": len(html_files),
        "indexable_pages": len(indexable_pages),
        "noindex_pages": len(noindex_urls),
        "sitemap_urls": len(sitemap_urls),
        "p0_total": p0_total,
        "p1_total": p1_total,
        "exit_code": 0 if p0_total == 0 else 1,
        "p0": p0,
        "p1": p1,
    }


def print_report(report: Dict[str, Any], max_samples: int = 8) -> None:
    print(f"BharatBazaro SEO Audit Gate — {report['root']}")
    print(
        f"Scanned {report['html_files_scanned']} HTML files "
        f"({report['indexable_pages']} indexable, {report['noindex_pages']} noindex, "
        f"{report['sitemap_urls']} sitemap URLs) in {report['elapsed_seconds']:.3f}s"
    )
    print("-" * 78)
    print("P0 CHECKS (exit 1 if > 0):")
    for key, items in report["p0"].items():
        status = "PASS" if not items else f"FAIL ({len(items)})"
        print(f"  [{status:>11}] {key}")
        for sample in items[:max_samples]:
            print(f"      - {sample['page']} :: {sample['detail']}")
        if len(items) > max_samples:
            print(f"      ... and {len(items) - max_samples} more")
    print("-" * 78)
    print("P1 WARNINGS (non-blocking):")
    for key, items in report["p1"].items():
        status = "OK" if not items else f"WARN ({len(items)})"
        print(f"  [{status:>11}] {key}")
        for sample in items[:max_samples]:
            print(f"      - {sample['page']} :: {sample['detail']}")
        if len(items) > max_samples:
            print(f"      ... and {len(items) - max_samples} more")
    print("-" * 78)
    verdict = "PASS (0 P0 defects)" if report["exit_code"] == 0 else f"FAIL ({report['p0_total']} P0 defects, {report['p1_total']} P1 warnings)"
    print(f"VERDICT: {verdict}")


def main() -> int:
    parser = argparse.ArgumentParser(description="BharatBazaro standalone SEO regression gate")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent, help="Repo root path")
    parser.add_argument("--json", action="store_true", help="Output full JSON report")
    parser.add_argument("--max-samples", type=int, default=8, help="Max sample rows per defect category in table mode")
    args = parser.parse_args()

    report = run_audit(args.root.resolve())
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print_report(report, max_samples=args.max_samples)
    return int(report["exit_code"])


if __name__ == "__main__":
    sys.exit(main())
