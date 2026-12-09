#!/usr/bin/env python3
"""Playwright UI, accessibility, responsive overflow, and visual regression audit."""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import math
import os
import re
import socketserver
import sys
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass


class ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


def start_server() -> tuple[ThreadedHTTPServer, str]:
    handler = functools.partial(QuietHandler, directory=str(DOCS_DIR))
    server = ThreadedHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{port}"


def parse_bezier(d: str) -> dict[str, float] | None:
    m = re.match(
        r"M\s*([-\d.]+),([-\d.]+)\s+C\s*([-\d.]+),([-\d.]+)\s+([-\d.]+),([-\d.]+)\s+([-\d.]+),([-\d.]+)",
        d.strip(),
    )
    if not m:
        return None
    vals = [float(x) for x in m.groups()]
    return {
        "x1": vals[0],
        "y1": vals[1],
        "cx1": vals[2],
        "cy1": vals[3],
        "cx2": vals[4],
        "cy2": vals[5],
        "x2": vals[6],
        "y2": vals[7],
    }


def check_wcag_contrast(page) -> list[dict]:
    js = r"""() => {
      function parseColor(str) {
        if (!str || str === 'transparent') return [0, 0, 0, 0];
        const m = str.match(/rgba?\(([^)]+)\)/);
        if (!m) return null;
        const parts = m[1].split(/[\s,/]+/).filter(Boolean).map(Number);
        return [parts[0], parts[1], parts[2], parts.length > 3 ? parts[3] : 1];
      }
      function blend(fg, bg) {
        const a = fg[3] + bg[3] * (1 - fg[3]);
        if (a === 0) return [255, 255, 255, 1];
        return [
          (fg[0] * fg[3] + bg[0] * bg[3] * (1 - fg[3])) / a,
          (fg[1] * fg[3] + bg[1] * bg[3] * (1 - fg[3])) / a,
          (fg[2] * fg[3] + bg[2] * bg[3] * (1 - fg[3])) / a,
          a
        ];
      }
      function relLum(rgb) {
        const lin = rgb.slice(0, 3).map(v => {
          const s = v / 255;
          return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
        });
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
      }
      function contrastRatio(c1, c2) {
        const l1 = relLum(c1), l2 = relLum(c2);
        return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
      }
      function effectiveBg(el) {
        const chain = [];
        let cur = el;
        while (cur && cur.nodeType === 1) {
          const cs = getComputedStyle(cur);
          if (cur instanceof SVGElement) {
            if (cur.classList.contains('mm-text')) {
              const card = cur.closest('a')?.querySelector('.mm-card');
              if (card) chain.push(parseColor(getComputedStyle(card).fill));
            } else if (cur.classList.contains('mm-toggle-text')) {
              const bg = cur.closest('.mm-toggle')?.querySelector('.mm-toggle-bg');
              if (bg) chain.push(parseColor(getComputedStyle(bg).fill));
            } else if (cur.classList.contains('mm-studied-mark')) {
              const badge = cur.closest('a')?.querySelector('.mm-studied-badge');
              const card = cur.closest('a')?.querySelector('.mm-card');
              if (badge) chain.push(parseColor(getComputedStyle(badge).fill));
              else if (card) chain.push(parseColor(getComputedStyle(card).fill));
            }
          } else {
            const bg = parseColor(cs.backgroundColor);
            if (bg && bg[3] > 0) chain.push(bg);
          }
          cur = cur.parentElement;
        }
        let res = [255, 255, 255, 1];
        for (let i = chain.length - 1; i >= 0; i--) {
          if (chain[i]) res = blend(chain[i], res);
        }
        return res;
      }
      function selectorOf(el) {
        if (el.id) return '#' + el.id;
        const cls = typeof el.className === 'string' ? el.className.trim().split(/\s+/).filter(Boolean).slice(0, 2).join('.') : '';
        return el.tagName.toLowerCase() + (cls ? '.' + cls : '');
      }
      const failures = [];
      const seen = new Set();
      const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      let node;
      while ((node = walker.nextNode())) {
        if (!node.textContent || !node.textContent.trim()) continue;
        const el = node.parentElement;
        if (!el || seen.has(el)) continue;
        if (el.closest('script, style, noscript, .katex, [hidden], [aria-hidden="true"]')) continue;
        const cs = getComputedStyle(el);
        if (cs.display === 'none' || cs.visibility === 'hidden' || Number(cs.opacity) === 0) continue;
        if (el.matches(':disabled') || el.closest(':disabled')) continue;
        const rect = el.getBoundingClientRect();
        if (rect.width === 0 || rect.height === 0) continue;
        if (el.tagName.toLowerCase() === 'title') continue;
        seen.add(el);
        let fg = parseColor(el instanceof SVGElement ? cs.fill : cs.color);
        if (!fg || fg[3] === 0) continue;
        const bg = effectiveBg(el);
        if (fg[3] < 1) fg = blend(fg, bg);
        const ratio = contrastRatio(fg, bg);
        const fs = parseFloat(cs.fontSize) || 16;
        const fw = parseInt(cs.fontWeight, 10) || 400;
        const isLarge = fs >= 24 || (fs >= 18.66 && fw >= 700);
        const req = isLarge ? 3.0 : 4.5;
        if (ratio < req) {
          failures.push({
            selector: selectorOf(el),
            text: el.textContent.trim().slice(0, 50),
            ratio: Number(ratio.toFixed(2)),
            required: req,
            fg: fg.map(v => Math.round(v)),
            bg: bg.map(v => Math.round(v)),
            fontSize: fs,
            fontWeight: fw,
          });
        }
      }
      return failures;
    }"""
    return page.evaluate(js)


def check_page_health(page, context_label: str) -> None:
    katex_errs = page.locator(".katex-error").count()
    assert katex_errs == 0, f"[{context_label}] Found {katex_errs} .katex-error elements"
    overflow = page.evaluate(
        "() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})"
    )
    assert overflow["sw"] <= overflow["cw"], (
        f"[{context_label}] Horizontal overflow: scrollWidth={overflow['sw']} > clientWidth={overflow['cw']}"
    )


def check_search_placeholder_fit(page, context_label: str) -> None:
    res = page.evaluate(
        """() => {
            const el = document.querySelector('#search');
            if (!el) return { ok: false, reason: 'missing #search' };
            const cs = getComputedStyle(el);
            const padL = parseFloat(cs.paddingLeft) || 0;
            const padR = parseFloat(cs.paddingRight) || 0;
            const innerW = el.clientWidth - padL - padR;
            const canvas = document.createElement('canvas');
            const ctx = canvas.getContext('2d');
            ctx.font = `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
            const textW = ctx.measureText(el.placeholder || '').width;
            return {
                ok: textW <= innerW - 1,
                placeholder: el.placeholder,
                textWidth: Number(textW.toFixed(1)),
                innerWidth: Number(innerW.toFixed(1))
            };
        }"""
    )
    assert res["ok"], f"[{context_label}] #search placeholder clips: {res}"


def save_shot(page, shots_dir: Path | None, name: str, **kwargs) -> None:
    if shots_dir is None:
        return
    shots_dir.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(shots_dir / name), **kwargs)


def audit_desktop(page, base_url: str, shots_dir: Path | None) -> dict:
    summary = {}
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto(base_url + "/", wait_until="networkidle")
    page.evaluate("() => { localStorage.clear(); }")
    page.reload(wait_until="networkidle")

    lang_attr = page.get_attribute("html", "lang")
    assert lang_attr == "zh-CN", f"Expected html[lang='zh-CN'], got {lang_attr}"
    check_page_health(page, "desktop-zh-top")
    check_search_placeholder_fit(page, "desktop-zh-top")

    hero_img_w = page.evaluate("() => document.querySelector('.hero-art img')?.naturalWidth || 0")
    assert hero_img_w > 0, f"Hero image failed to load (naturalWidth={hero_img_w})"
    save_shot(page, shots_dir, "desktop_zh_top.png")

    # Source grid symmetry: 7 links, row 1 has 3 cards, row 2 has 4 cards
    src_boxes = page.evaluate(
        """() => [...document.querySelectorAll('#sourceGrid a')].map(a => {
            const r = a.getBoundingClientRect();
            return {top: Math.round(r.top), left: Math.round(r.left), width: Math.round(r.width), bottom: Math.round(r.bottom)};
        })"""
    )
    assert len(src_boxes) == 7, f"Expected 7 source cards, got {len(src_boxes)}"
    top_row = [b for b in src_boxes if abs(b["top"] - src_boxes[0]["top"]) <= 6]
    bot_row = [b for b in src_boxes if abs(b["top"] - src_boxes[0]["top"]) > 6]
    assert len(top_row) == 3 and len(bot_row) == 4, f"Unexpected sourceGrid rows: {len(top_row)} + {len(bot_row)}"
    assert len({b["top"] for b in bot_row}) == 1 or max(b["top"] for b in bot_row) - min(b["top"] for b in bot_row) <= 4
    page.locator("#sources").scroll_into_view_if_needed()
    save_shot(page, shots_dir, "desktop_zh_sources.png")

    # Mindmap (ZH)
    page.locator("#mindmap").scroll_into_view_if_needed()
    page.wait_for_timeout(150)
    save_shot(page, shots_dir, "desktop_zh_mindmap.png")

    extra_txt = page.locator("#mindmap .mm-extra").inner_text()
    assert "选读类比（非证明依赖）" in extra_txt, f"Unexpected .mm-extra ZH text: {extra_txt}"
    assert page.locator("#mindmap defs marker#mm-cross-arrow").count() == 1, "Missing #mm-cross-arrow marker"
    assert page.locator("#mindmap defs marker#mm-cor-arrow").count() == 1, "Missing #mm-cor-arrow marker"

    # Verify 5 phase legend items (F, B1, B2, D, S)
    assert page.locator("#mindmap .mm-key .mm-level-key").count() == 5, "Expected 5 phase legend items"

    # Expand all
    page.click('#mindmap button[data-label="all"]')
    page.wait_for_timeout(120)
    count_txt = page.locator("#mindmap .mm-count").inner_text().strip()
    assert count_txt == "证明图已显示 85 / 85", f"Unexpected ZH mindmap count: {count_txt}"

    mm_metrics = page.evaluate(
        """() => {
            const svg = document.querySelector('#mindmap svg.mm-canvas');
            const cards = [...document.querySelectorAll('#mindmap .mm-node .mm-card')].map(c => {
                const r = c.getBoundingClientRect();
                const id = c.closest('.mm-node-link')?.getAttribute('data-id') || '';
                return { id, left: r.left, right: r.right, top: r.top, bottom: r.bottom };
            });
            const overlaps = [];
            for (let i = 0; i < cards.length; i++) {
                for (let j = i + 1; j < cards.length; j++) {
                    const a = cards[i], b = cards[j];
                    if (a.left + 1 < b.right && b.left + 1 < a.right && a.top + 1 < b.bottom && b.top + 1 < a.bottom) {
                        overlaps.push([a.id, b.id]);
                    }
                }
            }
            return {
                aspect: parseFloat(svg?.dataset.bboxAspect || '0'),
                zoom: parseFloat(svg?.dataset.zoom || '0'),
                cardCount: cards.length,
                overlaps
            };
        }"""
    )
    assert mm_metrics["cardCount"] == 85, f"Expected 85 cards on expand-all, got {mm_metrics['cardCount']}"
    assert 0.8 <= mm_metrics["aspect"] <= 2.5, f"Mindmap bbox aspect out of range: {mm_metrics}"
    assert mm_metrics["zoom"] >= 0.44, f"Mindmap desktop expand-all zoom too tiny (<0.44): {mm_metrics}"
    assert not mm_metrics["overlaps"], f"Overlapping mindmap cards found: {mm_metrics['overlaps']}"
    summary["zh_all_aspect"] = mm_metrics["aspect"]
    summary["zh_all_zoom"] = mm_metrics["zoom"]

    # Zero 1-char widows, zero Unicode Latin splits, and zero text-vs-toggle/card overlap across all 85 nodes (ZH)
    zh_text_issues = page.evaluate(
        """() => {
            const bad = [];
            for (const g of document.querySelectorAll('#mindmap .mm-node')) {
                const id = g.querySelector('.mm-node-link')?.getAttribute('data-id') || '';
                const txt = g.querySelector('text.mm-text');
                const card = g.querySelector('.mm-card');
                const tog = g.querySelector('.mm-toggle-bg');
                const tspans = [...txt.querySelectorAll('tspan')].map(t => t.textContent);
                if (tspans.length >= 2) {
                    for (const t of tspans) {
                        if (t.trim().length < 2) bad.push({id, kind: 'widow', lines: tspans});
                    }
                    for (let i = 0; i < tspans.length - 1; i++) {
                        if (/[\\p{Script=Latin}0-9_]$/u.test(tspans[i]) && /^[\\p{Script=Latin}0-9_]/u.test(tspans[i + 1])) {
                            bad.push({id, kind: 'latin-split', lines: tspans});
                        }
                    }
                }
                const tr = txt.getBoundingClientRect(), cr = card.getBoundingClientRect();
                if (tr.right > cr.right - 1.5) bad.push({id, kind: 'card-overflow', overflow: tr.right - cr.right});
                if (tog) {
                    const br = tog.getBoundingClientRect();
                    if (tr.right > br.left - 0.5) bad.push({id, kind: 'toggle-overlap', overlap: tr.right - br.left, lines: tspans});
                }
            }
            return bad;
        }"""
    )
    assert not zh_text_issues, f"Typography/clearance issues found in ZH mindmap: {zh_text_issues}"
    save_shot(page, shots_dir, "desktop_zh_mindmap_all.png")

    # Inspect cross-edges across all expanded nodes (hovering several nodes to verify marker-end and L->R gutter arcs)
    node_ids_with_cross = page.evaluate(
        """() => {
            const out = [];
            for (const [id] of COURSE.map(n => [n[0]])) {
                if (id === 'balance') continue;
                const el = document.querySelector(`#mindmap .mm-node-link[data-id="${id}"]`);
                if (el) out.push(id);
            }
            return out;
        }"""
    )
    cross_checked = 0
    for nid in node_ids_with_cross:
        page.dispatch_event(f'#mindmap .mm-node-link[data-id="{nid}"]', "pointerenter")
        edges = page.evaluate(
            """() => [...document.querySelectorAll('#mindmap path.mm-edge-cross')].map(p => ({
                d: p.getAttribute('d') || '',
                markerEnd: p.getAttribute('marker-end') || ''
            }))"""
        )
        for e in edges:
            cross_checked += 1
            assert e["markerEnd"] == "url(#mm-cross-arrow)", f"Missing marker-end on cross edge: {e}"
            pts = parse_bezier(e["d"])
            assert pts is not None, f"Could not parse bezier: {e['d']}"
            if abs(pts["x1"] - pts["x2"]) <= 5:
                assert pts["cx1"] > pts["x1"] + 14 and pts["cx2"] > pts["x1"] + 14, (
                    f"Same-column cross edge does not bow into gutter: {pts}"
                )
                peak_x = pts["x1"] + 0.75 * (pts["cx1"] - pts["x1"])
                assert peak_x < pts["x1"] + 36, (
                    f"Same-column cross edge intrudes into next column: peak_x={peak_x}, x1={pts['x1']}"
                )
        page.dispatch_event(f'#mindmap .mm-node-link[data-id="{nid}"]', "pointerleave")
    assert cross_checked > 0, "Expected at least one cross-edge during hover sweep"
    summary["cross_edges_checked"] = cross_checked

    # Verify progressive disclosure controls ("2 tiers" and "+1 tier") before returning to overview
    page.click('#mindmap button[data-label="two"]')
    page.wait_for_timeout(100)
    two_info = page.evaluate(
        """() => {
            const svg = document.querySelector('#mindmap svg.mm-canvas');
            const m = (document.querySelector('#mindmap .mm-count')?.textContent || '').match(/(\\d+)\\s*\\/\\s*85/);
            return { count: m ? parseInt(m[1], 10) : 0, zoom: parseFloat(svg?.dataset.zoom || '0') };
        }"""
    )
    assert 5 < two_info["count"] < 85, f"Unexpected 'two' tier visible count: {two_info}"
    assert two_info["zoom"] >= 0.65, f"Unexpectedly small zoom in 'two' view: {two_info}"
    page.click('#mindmap button[data-label="step"]')
    page.wait_for_timeout(100)
    step_count = page.evaluate(
        """() => {
            const m = (document.querySelector('#mindmap .mm-count')?.textContent || '').match(/(\\d+)\\s*\\/\\s*85/);
            return m ? parseInt(m[1], 10) : 0;
        }"""
    )
    assert step_count > two_info["count"], f"Expected '+1 tier' to expand nodes beyond {two_info['count']}, got {step_count}"

    # Auto-pan/zoom check on expanding a collapsed depth-1 node
    page.click('#mindmap button[data-label="overview"]')
    page.wait_for_timeout(80)
    collapsed_id = page.evaluate(
        """() => {
            const btn = document.querySelector('#mindmap [data-toggle][aria-expanded="false"]');
            return btn ? btn.getAttribute('data-toggle') : null;
        }"""
    )
    assert collapsed_id is not None, "Expected a collapsed depth-1 node on overview"
    page.click(f'#mindmap [data-toggle="{collapsed_id}"]')
    page.wait_for_timeout(120)
    in_view = page.evaluate(
        """(tid) => {
            const svgRect = document.querySelector('#mindmap svg.mm-canvas').getBoundingClientRect();
            const rhKids = COURSE.find(r => r[0] === 'rh')[4];
            // Collect toggled node + direct visible kids in BFS spanning tree
            const row = COURSE.find(r => r[0] === tid);
            const checkIds = [tid, ...(row ? row[4] : [])];
            const out = [];
            for (const id of checkIds) {
                const card = document.querySelector(`#mindmap .mm-node-link[data-id="${id}"] .mm-card`);
                if (!card) continue;
                const r = card.getBoundingClientRect();
                out.push({
                    id,
                    left: r.left - svgRect.left,
                    right: r.right - svgRect.left,
                    top: r.top - svgRect.top,
                    bottom: r.bottom - svgRect.top,
                    w: svgRect.width,
                    h: svgRect.height
                });
            }
            return out;
        }""",
        collapsed_id,
    )
    assert len(in_view) >= 2, f"Expected toggled node + visible children for {collapsed_id}"
    for box in in_view:
        assert box["left"] >= -4 and box["right"] <= box["w"] + 4, f"Child {box['id']} clipped horizontally: {box}"
        assert box["top"] >= -4 and box["bottom"] <= box["h"] + 4, f"Child {box['id']} clipped vertically: {box}"

    # Studied toggle + mindmap cross-edge screenshot on #node-sandwich
    page.goto(base_url + "/#node-sandwich", wait_until="networkidle")
    page.wait_for_timeout(120)
    page.click("#studied")
    assert page.get_attribute("#studied", "aria-pressed") == "true"
    assert "1 / 86" in page.locator("#progress").inner_text()
    page.click('#mindmap button[data-label="all"]')
    page.wait_for_timeout(150)
    studied_node = page.locator('#mindmap .mm-node:has(.mm-node-link[data-id="sandwich"])')
    assert "mm-studied" in (studied_node.get_attribute("class") or ""), "sandwich node missing .mm-studied"
    assert studied_node.locator(".mm-studied-mark").count() == 1, "sandwich node missing checkmark"
    page.locator("#mindmap").scroll_into_view_if_needed()
    save_shot(page, shots_dir, "desktop_zh_mindmap_cross.png")
    # Undo studied to keep clean state
    page.click("#studied")
    assert page.get_attribute("#studied", "aria-pressed") == "false"
    assert "mm-studied" not in (studied_node.get_attribute("class") or "")

    # Lesson sandwich checks: sticky catalog, .math-inline baseline, duplicate refs, screenshots
    page.locator("#lesson").scroll_into_view_if_needed()
    page.wait_for_timeout(150)
    check_page_health(page, "desktop-zh-sandwich")

    sticky_pos = page.evaluate("() => getComputedStyle(document.querySelector('.catalog')).position")
    assert sticky_pos == "sticky", f"Expected sticky catalog on desktop, got {sticky_pos}"

    math_checks = page.evaluate(
        """() => {
            const items = [...document.querySelectorAll('#lesson .math-inline')];
            const stylesOk = items.every(el => {
                const cs = getComputedStyle(el);
                return cs.display === 'inline' && cs.verticalAlign === 'baseline';
            });
            const shifts = [];
            for (const el of items) {
                const parent = el.closest('p, div, dd, dt, figcaption, li');
                if (!parent) continue;
                const katexHtml = el.querySelector('.katex-html') || el;
                const rects = [...katexHtml.getClientRects()].filter(r => r.width > 1 && r.height > 1 && r.height <= 32);
                const walker = document.createTreeWalker(parent, NodeFilter.SHOW_TEXT);
                const sibRects = [];
                let tn;
                while ((tn = walker.nextNode())) {
                    if (el.contains(tn) || !tn.textContent.trim()) continue;
                    const range = document.createRange();
                    range.selectNodeContents(tn);
                    for (const cr of range.getClientRects()) {
                        if (cr.width > 1 && cr.height > 1) sibRects.push(cr);
                    }
                }
                if (!sibRects.length) continue;
                for (const mr of rects) {
                    let bestDy = Infinity;
                    for (const cr of sibRects) {
                        const dy = ((mr.top + mr.bottom) / 2) - ((cr.top + cr.bottom) / 2);
                        if (Math.abs(dy) < Math.abs(bestDy)) bestDy = dy;
                    }
                    if (Number.isFinite(bestDy)) shifts.push(Number(bestDy.toFixed(2)));
                }
            }
            const refLinks = [...document.querySelectorAll('#lesson .lesson-refs a')].map(a => a.href);
            const refBases = refLinks.map(u => u.split('#')[0]);
            return {count: items.length, stylesOk, maxAbsShift: shifts.length ? Math.max(...shifts.map(Math.abs)) : 0, refLinks, refBases};
        }"""
    )
    assert math_checks["count"] > 0 and math_checks["stylesOk"], f"Inline math style issue: {math_checks}"
    assert math_checks["maxAbsShift"] <= 8.0, f"Inline math vertically misaligned: {math_checks['maxAbsShift']}px"
    assert len(set(math_checks["refLinks"])) == len(math_checks["refLinks"]), f"Duplicate ref links: {math_checks['refLinks']}"
    assert len(set(math_checks["refBases"])) == len(math_checks["refBases"]), f"Duplicate ref base URLs: {math_checks['refBases']}"

    # Verify archival #lesson-history card & TOC focus jump (ZH)
    hist_ok = page.evaluate(
        """() => {
            const sec = document.querySelector('#lesson-history.history-card');
            if (!sec) return { ok: false, reason: 'missing #lesson-history' };
            const facts = [...sec.querySelectorAll('.history-fact')];
            const factsOk = facts.length === 2 && facts.every(f => f.querySelector('dt')?.textContent.trim().length > 0 && f.querySelector('dd')?.textContent.trim().length > 0);
            const storyLen = (sec.querySelector('.history-story')?.textContent || '').trim().length;
            return { ok: factsOk && storyLen > 30, factsCount: facts.length, storyLen };
        }"""
    )
    assert hist_ok["ok"], f"Desktop ZH history card invalid on sandwich: {hist_ok}"
    page.click('.lesson-toc button[data-read-jump="lesson-history"]')
    page.wait_for_timeout(80)
    assert page.evaluate("() => document.activeElement === document.querySelector('#lesson-history h3')"), "History TOC jump did not focus #lesson-history h3 (ZH)"
    save_shot(page, shots_dir, "desktop_zh_lesson_sandwich.png")

    # Lab copy & screenshot
    page.locator("#lesson-lab").scroll_into_view_if_needed()
    page.click("#copy-lab")
    page.wait_for_function("() => document.querySelector('#lab-copy-status')?.textContent.trim().length > 0")
    copy_status = page.locator("#lab-copy-status").inner_text().strip()
    assert copy_status in ("已复制", "已选中，请手动复制"), f"Unexpected copy status: {copy_status}"
    save_shot(page, shots_dir, "desktop_zh_lab.png")

    # Search & clearQuery (including year & author search across history metadata)
    page.fill("#search", "主不等式")
    assert not page.locator("#clearQuery").is_hidden(), "#clearQuery should be visible when filtering"
    assert page.locator("#groups .node").count() >= 1
    page.fill("#search", "1859")
    m1859 = page.evaluate("() => [...document.querySelectorAll('#groups .node')].map(a => a.getAttribute('href'))")
    assert "#node-rh" in m1859 and "#node-functional" in m1859, f"Search '1859' missing expected nodes: {m1859}"
    page.fill("#search", "高斯")
    mgauss = page.evaluate("() => [...document.querySelectorAll('#groups .node')].map(a => a.getAttribute('href'))")
    assert {"#node-fta", "#node-mod", "#node-reciprocity", "#node-gauss"}.issubset(set(mgauss)), f"Search '高斯' missing expected nodes: {mgauss}"
    page.click("#clearQuery")
    assert page.locator("#clearQuery").is_hidden(), "#clearQuery should hide after clearing"
    assert page.locator("#groups .node").count() == 86

    # showGraph() 3-branch check (RH main tree, post-RH corollary-grh, and isolated balance intuition)
    dep_branch = page.evaluate(
        """() => {
            const topLis = [...document.querySelectorAll('#dependencyGraph > ul > li')];
            const crown = topLis[0];
            const corollary = topLis[1];
            const extra = topLis[2];
            const extraLinks = [...(extra?.querySelectorAll('a') || [])].map(a => a.getAttribute('href') || '');
            return {
                topCount: topLis.length,
                crownHasRh: !!crown?.querySelector('a[href="#node-rh"]'),
                crownHasGrh: !!crown?.querySelector('a[href="#node-grh-extension"]'),
                crownHasBalance: !!crown?.querySelector('a[href="#node-balance"]'),
                corHasDetails: !!corollary?.querySelector('details[data-node="corollary-grh"]'),
                corHasGrh: !!corollary?.querySelector('a[href="#node-grh-extension"]'),
                extraLinks
            };
        }"""
    )
    assert (
        dep_branch["topCount"] == 3
        and dep_branch["crownHasRh"]
        and not dep_branch["crownHasGrh"]
        and not dep_branch["crownHasBalance"]
        and dep_branch["corHasDetails"]
        and dep_branch["corHasGrh"]
        and dep_branch["extraLinks"] == ["#node-balance"]
    ), f"Unexpected showGraph 3-branch layout: {dep_branch}"

    # Slider isolation check: square-root has NO slider and links to balance; balance HAS slider
    page.goto(base_url + "/#node-square-root", wait_until="networkidle")
    assert page.locator("#mSlider").count() == 0, "square-root should NOT render #mSlider"
    assert page.locator('#lesson a[href="#node-balance"]').count() >= 1, "square-root should link to #node-balance"

    page.goto(base_url + "/#node-balance", wait_until="networkidle")
    assert page.locator("#mSlider").count() == 1, "balance must render #mSlider"
    page.locator("#mSlider").fill("5")
    page.locator("#mSlider").dispatch_event("input")
    m_val = page.locator("#mValue").inner_text().strip()
    assert m_val == "m=5 · 25.00", f"Unexpected slider output: {m_val}"
    assert page.locator('#lesson a[href="#node-square-root"]').count() >= 1, "balance should link to #node-square-root"

    # WCAG AA contrast check in ZH across balance (F) and B1/B2 bridges
    zh_contrast = check_wcag_contrast(page)
    assert not zh_contrast, f"WCAG AA contrast failures (ZH): {json.dumps(zh_contrast, ensure_ascii=False)}"
    for phase_id in ("analytic-cont", "abc-blueprint"):
        page.goto(base_url + "/#node-" + phase_id, wait_until="networkidle")
        pc = check_wcag_contrast(page)
        assert not pc, f"WCAG AA contrast failure on ZH {phase_id}: {json.dumps(pc, ensure_ascii=False)}"

    # English mode checks
    page.evaluate("() => window.scrollTo(0, 0)")
    page.locator("#language").select_option("0" if page.locator("#language").input_value() == "1" else "1")
    page.wait_for_timeout(120)
    assert page.get_attribute("html", "lang") == "en"
    brand_txt = page.locator("#brand").inner_text()
    assert "Riemann Proof Atlas" in brand_txt, f"Unexpected EN #brand text: {brand_txt}"
    en_font = page.evaluate("() => getComputedStyle(document.body).fontFamily")
    assert "Noto Sans CJK SC" not in en_font.split(",")[0], f"EN body font starts with CJK: {en_font}"
    check_page_health(page, "desktop-en-top")
    check_search_placeholder_fit(page, "desktop-en-top")
    page.evaluate("() => window.scrollTo(0, 0)")
    save_shot(page, shots_dir, "desktop_en_top.png")

    page.click('#mindmap button[data-label="all"]')
    page.wait_for_timeout(120)
    en_count = page.locator("#mindmap .mm-count").inner_text().strip()
    assert en_count == "Proof graph 85 / 85", f"Unexpected EN mindmap count: {en_count}"
    en_extra = page.locator("#mindmap .mm-extra").inner_text()
    assert "not a proof dependency" in en_extra and "Also required" not in en_extra, f"Unexpected EN .mm-extra: {en_extra}"
    en_trunc = page.evaluate(
        """() => [...document.querySelectorAll('#mindmap text.mm-text tspan')]
            .map(t => t.textContent).filter(s => s.includes('…'))"""
    )
    assert not en_trunc, f"EN desktop mindmap truncations found: {en_trunc}"
    en_clear_issues = page.evaluate(
        """() => {
            const bad = [];
            for (const g of document.querySelectorAll('#mindmap .mm-node')) {
                const id = g.querySelector('.mm-node-link')?.getAttribute('data-id') || '';
                const txt = g.querySelector('text.mm-text');
                const card = g.querySelector('.mm-card');
                const tog = g.querySelector('.mm-toggle-bg');
                const tspans = [...txt.querySelectorAll('tspan')].map(t => t.textContent);
                const tr = txt.getBoundingClientRect(), cr = card.getBoundingClientRect();
                if (tr.right > cr.right - 1.5) bad.push({id, kind: 'card-overflow', overflow: tr.right - cr.right, lines: tspans});
                if (tog) {
                    const br = tog.getBoundingClientRect();
                    if (tr.right > br.left - 0.5) bad.push({id, kind: 'toggle-overlap', overlap: tr.right - br.left, lines: tspans});
                }
            }
            return bad;
        }"""
    )
    assert not en_clear_issues, f"EN desktop mindmap clearance issues: {en_clear_issues}"
    page.locator("#mindmap").scroll_into_view_if_needed()
    save_shot(page, shots_dir, "desktop_en_mindmap.png")

    page.locator("#sources").scroll_into_view_if_needed()
    save_shot(page, shots_dir, "desktop_en_sources.png")

    page.goto(base_url + "/#node-cs", wait_until="networkidle")
    page.locator("#lesson").scroll_into_view_if_needed()
    check_page_health(page, "desktop-en-cs")
    en_hist = page.evaluate(
        """() => {
            const sec = document.querySelector('#lesson-history.history-card');
            if (!sec) return { ok: false };
            const facts = [...sec.querySelectorAll('.history-fact')];
            const factsOk = facts.length === 2 && facts.every(f => f.querySelector('dt')?.textContent.trim().length > 0 && f.querySelector('dd')?.textContent.trim().length > 0);
            const storyLen = (sec.querySelector('.history-story')?.textContent || '').trim().length;
            return { ok: factsOk && storyLen > 30 };
        }"""
    )
    assert en_hist["ok"], f"Desktop EN history card invalid on cs: {en_hist}"
    page.click('.lesson-toc button[data-read-jump="lesson-history"]')
    page.wait_for_timeout(80)
    assert page.evaluate("() => document.activeElement === document.querySelector('#lesson-history h3')"), "History TOC jump did not focus #lesson-history h3 (EN)"
    save_shot(page, shots_dir, "desktop_en_lesson_cs.png")

    page.fill("#search", "Gauss")
    en_gauss = page.evaluate("() => [...document.querySelectorAll('#groups .node')].map(a => a.getAttribute('href'))")
    assert {"#node-fta", "#node-mod", "#node-reciprocity", "#node-gauss"}.issubset(set(en_gauss)), f"EN search 'Gauss' missing expected nodes: {en_gauss}"
    page.click("#clearQuery")

    page.goto(base_url + "/#node-rh", wait_until="networkidle")
    page.locator("#lesson").scroll_into_view_if_needed()
    check_page_health(page, "desktop-en-rh")
    save_shot(page, shots_dir, "desktop_en_lesson_rh.png")

    en_contrast = check_wcag_contrast(page)
    assert not en_contrast, f"WCAG AA contrast failures (EN): {json.dumps(en_contrast, ensure_ascii=False)}"
    for phase_id in ("analytic-cont", "abc-blueprint"):
        page.goto(base_url + "/#node-" + phase_id, wait_until="networkidle")
        pc = check_wcag_contrast(page)
        assert not pc, f"WCAG AA contrast failure on EN {phase_id}: {json.dumps(pc, ensure_ascii=False)}"

    # Reduced motion check
    page.emulate_media(reduced_motion="reduce")
    rm = page.evaluate(
        """() => ({
            scrollBehavior: getComputedStyle(document.documentElement).scrollBehavior,
            mmAnim: getComputedStyle(document.querySelector('#mindmap .mm-items')).animationName
        })"""
    )
    assert rm["scrollBehavior"] == "auto", f"Expected scrollBehavior auto under reduced-motion, got {rm}"
    assert rm["mmAnim"] == "none", f"Expected mindmap animationName none under reduced-motion, got {rm}"
    page.emulate_media(reduced_motion="no-preference")

    # Reset back to Chinese for tablet/mobile passes
    page.locator("#language").select_option("0" if page.locator("#language").input_value() == "1" else "1")
    return summary


def audit_tablet(page, base_url: str, shots_dir: Path | None) -> None:
    page.set_viewport_size({"width": 820, "height": 1180})
    page.goto(base_url + "/#node-sandwich", wait_until="networkidle")
    page.evaluate("() => window.scrollTo(0, 0)")
    check_page_health(page, "tablet-zh")
    check_search_placeholder_fit(page, "tablet-zh")
    assert page.evaluate("() => getComputedStyle(document.querySelector('.catalog')).position") == "sticky", "Expected sticky catalog on 820px tablet"
    save_shot(page, shots_dir, "tablet_zh_top.png")

    # Verify #route has 3+2 balanced rows and zero orphan slot
    route_boxes = page.evaluate(
        """() => [...document.querySelectorAll('#route a')].map(a => {
            const r = a.getBoundingClientRect();
            return {top: Math.round(r.top), width: Math.round(r.width)};
        })"""
    )
    assert len(route_boxes) == 5
    r1 = [b for b in route_boxes if abs(b["top"] - route_boxes[0]["top"]) <= 6]
    r2 = [b for b in route_boxes if abs(b["top"] - route_boxes[0]["top"]) > 6]
    assert len(r1) == 3 and len(r2) == 2, f"Expected 3+2 #route rows on tablet, got {len(r1)}+{len(r2)}"
    page.locator("#route").scroll_into_view_if_needed()
    save_shot(page, shots_dir, "tablet_zh_route.png")

    # Verify #sourceGrid 2-col layout with 7th spanning full width
    src_boxes = page.evaluate(
        """() => [...document.querySelectorAll('#sourceGrid a')].map(a => {
            const r = a.getBoundingClientRect();
            return {width: Math.round(r.width)};
        })"""
    )
    assert len(src_boxes) == 7
    assert src_boxes[6]["width"] > src_boxes[0]["width"] * 1.6, f"7th source card should span full 2-col row on tablet: {src_boxes}"

    page.locator("#mindmap").scroll_into_view_if_needed()
    save_shot(page, shots_dir, "tablet_zh_mindmap.png")

    page.locator("#lesson").scroll_into_view_if_needed()
    save_shot(page, shots_dir, "tablet_zh_lesson_sandwich.png")

    # Verify EN tablet search placeholder fit, then restore ZH before mobile sweep
    page.locator("#language").select_option("0" if page.locator("#language").input_value() == "1" else "1")
    page.wait_for_timeout(120)
    check_search_placeholder_fit(page, "tablet-en")
    page.locator("#language").select_option("0" if page.locator("#language").input_value() == "1" else "1")
    page.wait_for_timeout(120)


def audit_mobile_and_sweep(page, base_url: str, shots_dir: Path | None) -> int:
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base_url + "/#node-sandwich", wait_until="networkidle")
    page.evaluate("() => window.scrollTo(0, 0)")
    check_page_health(page, "mobile-390-zh-top")
    save_shot(page, shots_dir, "mobile_zh_top.png")

    # Tap target height checks on 390px mobile
    tap_issues = page.evaluate(
        """() => {
            const sels = ['#language', '.primary', '.secondary', '.lesson-toc button', '#studied', '.mm-button'];
            const bad = [];
            for (const s of sels) {
                for (const el of document.querySelectorAll(s)) {
                    const cs = getComputedStyle(el);
                    if (cs.display === 'none' || el.disabled) continue;
                    const r = el.getBoundingClientRect();
                    if (r.height < 36) bad.push({sel: s, h: Math.round(r.height), text: el.textContent.trim()});
                }
            }
            return bad;
        }"""
    )
    assert not tap_issues, f"Tap target height < 36px: {tap_issues}"

    page.locator("#route").scroll_into_view_if_needed()
    save_shot(page, shots_dir, "mobile_zh_route.png")

    page.locator("#mindmap").scroll_into_view_if_needed()
    mob_zh_wrap = page.evaluate(
        """() => {
            const bad = [];
            for (const g of document.querySelectorAll('#mindmap .mm-node')) {
                const id = g.querySelector('.mm-node-link')?.getAttribute('data-id') || '';
                const tspans = [...g.querySelectorAll('text.mm-text tspan')].map(t => t.textContent);
                if (tspans.length >= 2) {
                    for (const t of tspans) if (t.trim().length < 2) bad.push({id, kind: 'widow', lines: tspans});
                    for (let i = 0; i < tspans.length - 1; i++) {
                        if (/[\\p{Script=Latin}0-9_]$/u.test(tspans[i]) && /^[\\p{Script=Latin}0-9_]/u.test(tspans[i + 1])) {
                            bad.push({id, kind: 'latin-split', lines: tspans});
                        }
                    }
                }
            }
            return bad;
        }"""
    )
    assert not mob_zh_wrap, f"Mobile ZH mindmap wrapping defects: {mob_zh_wrap}"
    save_shot(page, shots_dir, "mobile_zh_mindmap.png")

    page.locator("#lesson").scroll_into_view_if_needed()
    save_shot(page, shots_dir, "mobile_zh_lesson_sandwich.png")

    page.locator("#lesson-lab").scroll_into_view_if_needed()
    save_shot(page, shots_dir, "mobile_zh_lab.png")

    # EN mobile top screenshot + single-line nav control checks
    page.locator("#language").select_option("0" if page.locator("#language").input_value() == "1" else "1")
    page.evaluate("() => window.scrollTo(0, 0)")
    check_page_health(page, "mobile-390-en-top")
    nav_wrap = page.evaluate(
        """() => {
            const bad = [];
            for (const el of document.querySelectorAll('.nav nav a, #language')) {
                const r = el.getBoundingClientRect();
                if (r.height > 46) bad.push({text: el.textContent.trim(), height: Math.round(r.height)});
            }
            return bad;
        }"""
    )
    assert not nav_wrap, f"Mobile EN header controls wrapped vertically: {nav_wrap}"
    save_shot(page, shots_dir, "mobile_en_top.png")
    page.locator("#language").select_option("0" if page.locator("#language").input_value() == "1" else "1")

    # Exhaustive 86 x 2 x 2 width sweep (390px & 360px, ZH & EN) + verify all 86 Manim .webp images
    node_ids = page.evaluate("() => COURSE.map(r => r[0])")
    assert len(node_ids) == 86, f"Expected 86 COURSE nodes, got {len(node_ids)}"
    imgs_verified = 0
    sweep_failures = []

    for width, height in [(390, 844), (360, 780)]:
        page.set_viewport_size({"width": width, "height": height})
        for target_lang in (0, 1):
            cur_lang = 1 if page.get_attribute("html", "lang") == "en" else 0
            if cur_lang != target_lang:
                page.locator("#language").select_option("0" if page.locator("#language").input_value() == "1" else "1")
            lang_name = "en" if target_lang else "zh"
            for nid in node_ids:
                page.evaluate(
                    """(id) => {
                        location.hash = '#node-' + id;
                    }""",
                    nid,
                )
                # Open all <details> inside #lesson so answers & solutions are rendered & measured
                info = page.evaluate(
                    """async (wantImg) => {
                        for (const d of document.querySelectorAll('#lesson details')) d.open = true;
                        let imgOk = true;
                        let imgChecked = false;
                        if (wantImg) {
                            const img = document.querySelector('#lesson .manim-figure img');
                            if (img) {
                                img.loading = 'eager';
                                if (!img.complete) {
                                    await new Promise(res => {
                                        img.addEventListener('load', res, {once: true});
                                        img.addEventListener('error', res, {once: true});
                                        setTimeout(res, 4000);
                                    });
                                }
                                imgOk = img.naturalWidth > 0;
                                imgChecked = true;
                            }
                        }
                        const sw = document.documentElement.scrollWidth;
                        const cw = document.documentElement.clientWidth;
                        const katexErr = document.querySelectorAll('.katex-error').length;
                        const hSec = document.querySelector('#lesson-history.history-card');
                        const hStory = (hSec?.querySelector('.history-story')?.textContent || '').trim();
                        const histOk = !!hSec && hStory.length > 30;
                        let offender = null;
                        if (sw > cw) {
                            for (const el of document.querySelectorAll('body *')) {
                                if (el.closest('.math-scroll, pre, svg')) continue;
                                const r = el.getBoundingClientRect();
                                if (r.right > cw + 1) {
                                    offender = {
                                        tag: el.tagName.toLowerCase(),
                                        cls: typeof el.className === 'string' ? el.className : '',
                                        right: Math.round(r.right),
                                        text: (el.textContent || '').trim().slice(0, 60)
                                    };
                                    break;
                                }
                            }
                        }
                        return {sw, cw, katexErr, imgOk, imgChecked, histOk, offender};
                    }""",
                    (width == 390 and target_lang == 0),
                )
                if width == 390 and target_lang == 0 and nid == "rh":
                    page.locator("#lesson").scroll_into_view_if_needed()
                    save_shot(page, shots_dir, "mobile_zh_lesson_rh.png")
                if info["imgChecked"]:
                    assert info["imgOk"], f"Manim figure failed to load for {nid}"
                    imgs_verified += 1
                if info["katexErr"] > 0 or info["sw"] > info["cw"] or not info["histOk"]:
                    sweep_failures.append(
                        {"id": nid, "lang": lang_name, "width": width, **info}
                    )

    assert not sweep_failures, "Mobile 86x2 sweep failures:\n" + json.dumps(
        sweep_failures, ensure_ascii=False, indent=2
    )
    assert imgs_verified == 86, f"Expected 86 Manim figures verified, got {imgs_verified}"
    return imgs_verified


def run_audit(screenshots_dir: str | None) -> int:
    shots_path = Path(screenshots_dir).resolve() if screenshots_dir else None
    server, base_url = start_server()
    page_errors: list[str] = []
    console_errors: list[str] = []
    failed_requests: list[str] = []
    bad_responses: list[str] = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            context = browser.new_context()
            try:
                page = context.new_page()
                try:
                    context.grant_permissions(["clipboard-read", "clipboard-write"], origin=base_url)
                except Exception:
                    pass

                page.on("pageerror", lambda err: page_errors.append(str(err)))
                page.on(
                    "console",
                    lambda msg: console_errors.append(msg.text)
                    if msg.type == "error"
                    else None,
                )
                page.on(
                    "requestfailed",
                    lambda req: failed_requests.append(f"{req.url}: {req.failure}"),
                )
                page.on(
                    "response",
                    lambda resp: bad_responses.append(f"{resp.status} {resp.url}")
                    if resp.url.startswith(base_url) and resp.status >= 400
                    else None,
                )

                summary = audit_desktop(page, base_url, shots_path)
                audit_tablet(page, base_url, shots_path)
                imgs_verified = audit_mobile_and_sweep(page, base_url, shots_path)

                assert not page_errors, f"pageerror events: {page_errors}"
                assert not console_errors, f"console.error events: {console_errors}"
                assert not failed_requests, f"Failed requests: {failed_requests}"
                assert not bad_responses, f"HTTP >= 400 responses: {bad_responses}"

                print(
                    f"UI audit passed: 86x2 lessons x 2 mobile widths (390px, 360px) clean, "
                    f"{imgs_verified}/86 Manim figures loaded, {summary['cross_edges_checked']} cross-edge checks passed, "
                    f"5-phase WCAG AA contrast, 0% EN truncation, 0 ZH wrap defects & reduced-motion verified, 0 console/page/HTTP errors."
                )
                return 0
            finally:
                browser.close()
    finally:
        server.shutdown()


def main() -> int:
    parser = argparse.ArgumentParser(description="Playwright UI audit for Riemann Proof Atlas")
    parser.add_argument(
        "--screenshots",
        help="Optional directory to save screenshots (never inside docs/ or git repo)",
        default=None,
    )
    args = parser.parse_args()
    return run_audit(args.screenshots)


if __name__ == "__main__":
    sys.exit(main())
