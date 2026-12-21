# tests/conftest.py
"""Global pytest fixtures for bharatbazaro test suite.

Isolation: the generators resolve the repo root from ``__file__`` and write the
live site (index.html, category pages, data/*.json, data/state.sqlite3). Every
test gets a private output dir (``BB_OUTPUT_DIR``) and ``DATABASE_PATH``, and
any generator call aimed at the repo root is redirected there, so a pytest run
leaves the git tree unchanged.
"""
import functools
import os
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent


def _is_repo_root(value) -> bool:
    if not isinstance(value, (str, Path)):
        return False
    try:
        return Path(value).resolve() == REPO_ROOT
    except OSError:
        return False


def _redirect_root(fn, out_dir: Path):
    """Wrap a generator so a root_dir that is the repo root (or None) becomes out_dir."""

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        args = tuple(out_dir if _is_repo_root(a) else a for a in args)
        if "root_dir" in kwargs and (kwargs["root_dir"] is None or _is_repo_root(kwargs["root_dir"])):
            kwargs["root_dir"] = out_dir
        return fn(*args, **kwargs)

    return wrapper


@pytest.fixture(autouse=True)
def setup_test_environment(monkeypatch, tmp_path):
    """Daytime posting simulation, no production writes, no live-site overwrite."""
    monkeypatch.setenv("TELEGRAM_24X7", "true")

    out_dir = tmp_path / "bb_site_out"
    (out_dir / "data").mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("BB_OUTPUT_DIR", str(out_dir))
    monkeypatch.setenv("DATABASE_PATH", str(out_dir / "data" / "state.sqlite3"))

    try:
        from dealbot import web_exporter
    except Exception:
        return
    for name in ("pre_render_all_pages", "ensure_og_banner"):
        fn = getattr(web_exporter, name, None)
        if callable(fn):
            monkeypatch.setattr(web_exporter, name, _redirect_root(fn, out_dir))
    # Network pull from the DealDash repo that overwrites data/deals.db and data/state.sqlite3.
    if hasattr(web_exporter, "sync_telegram_deals_from_dealdash"):
        monkeypatch.setattr(web_exporter, "sync_telegram_deals_from_dealdash", lambda *a, **k: 0)
    try:
        from dealbot import deal_ingestion
        monkeypatch.setattr(deal_ingestion, "ROOT_DIR", out_dir)  # deal/*.html + sitemap.xml
        monkeypatch.setattr(deal_ingestion, "DEFAULT_DB_PATH", out_dir / "data" / "state.sqlite3")
        monkeypatch.setattr(deal_ingestion, "DEFAULT_JSON_PATH", out_dir / "data" / "live_deals.json")
    except Exception:
        pass
    try:
        from dealbot import image_resolver
        monkeypatch.setattr(
            image_resolver, "resolve_deal_images",
            _redirect_root(image_resolver.resolve_deal_images, out_dir),
        )
    except Exception:
        pass
