"""Frontend Phase 9.4 product image integration & safety tests."""

from __future__ import annotations

import shutil
import subprocess

import pytest

from src.config import PROJECT_ROOT


def test_frontend_views_and_css_integrate_product_images_with_correct_scope() -> None:
    js_dir = PROJECT_ROOT / "frontend" / "assets" / "js"
    css_dir = PROJECT_ROOT / "frontend" / "assets" / "css"

    dashboard_src = (js_dir / "views" / "dashboard.js").read_text(encoding="utf-8")
    rec_src = (js_dir / "views" / "recommendations.js").read_text(encoding="utf-8")
    ast_src = (js_dir / "views" / "assistant.js").read_text(encoding="utf-8")

    assert "renderProductThumbnail" in dashboard_src
    assert rec_src.count("renderProductThumbnail") >= 3  # recent, featured cards, ranked table
    assert ast_src.count("renderProductThumbnail") >= 2  # retrieved & recommended

    # Unrelated views must not render product images
    for view_name in ("next-action.js", "ab-testing.js", "evaluation.js"):
        src = (js_dir / "views" / view_name).read_text(encoding="utf-8")
        assert "renderProductThumbnail" not in src

    css_src = (css_dir / "components.css").read_text(encoding="utf-8")
    for cls in (
        ".nx-product-media",
        ".nx-product-media-thumb",
        ".nx-product-media-card",
        ".nx-product-img",
        "object-fit: cover",
        "prefers-reduced-motion",
    ):
        assert cls in css_src


def test_components_js_image_helper_safety_and_fallback_via_node() -> None:
    node_exe = shutil.which("node")
    if not node_exe:
        pytest.skip("Node.js executable not found in PATH")

    components_uri = (PROJECT_ROOT / "frontend" / "assets" / "js" / "components.js").as_uri()
    node_script = f"""
    class StubNode {{
      constructor(tag) {{
        this.tagName = tag.toUpperCase();
        this.className = '';
        this.textContent = '';
        this.attrs = {{}};
        this.dataset = {{}};
        this.children = [];
        this.listeners = {{}};
        this.classList = {{
          add: (c) => {{
            const parts = new Set(this.className.split(/\\s+/).filter(Boolean));
            parts.add(c);
            this.className = [...parts].join(' ');
          }},
        }};
      }}
      setAttribute(k, v) {{
        this.attrs[k] = String(v);
        if (k === 'src') this.src = String(v);
      }}
      getAttribute(k) {{
        return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null;
      }}
      appendChild(child) {{
        this.children.push(child);
        return child;
      }}
      addEventListener(evt, fn) {{
        this.listeners[evt] = this.listeners[evt] || [];
        this.listeners[evt].push(fn);
      }}
      dispatch(evt) {{
        for (const fn of this.listeners[evt] || []) fn();
      }}
      set src(v) {{
        this.attrs.src = String(v);
      }}
      get src() {{
        return this.attrs.src || '';
      }}
    }}

    globalThis.Node = StubNode;
    globalThis.document = {{
      createElement: (tag) => new StubNode(tag),
      createTextNode: (t) => ({{ textContent: String(t) }}),
    }};
    globalThis.window = {{}};

    const mod = await import({components_uri!r});
    const {{
      PLACEHOLDER_IMAGE_URL,
      resolveSafeImageUrl,
      renderProductThumbnail,
      renderTable,
    }} = mod;

    // 1. Valid same-origin URLs pass; unsafe/external URLs fall back to placeholder
    if (resolveSafeImageUrl('/product-images/cat_ceramic_jar.webp') !== '/product-images/cat_ceramic_jar.webp') {{
      throw new Error('valid product-images path rejected');
    }}
    for (const bad of [
      null,
      undefined,
      '',
      '   ',
      'https://evil.example/img.webp',
      'http://evil.example/img.webp',
      '//evil.example/img.webp',
      'data:image/png;base64,AAAA',
      'javascript:alert(1)',
      '/product-images/../secret.webp',
      'C:\\\\temp\\\\img.webp',
    ]) {{
      if (resolveSafeImageUrl(bad) !== PLACEHOLDER_IMAGE_URL) {{
        throw new Error('unsafe url was not rejected: ' + String(bad));
      }}
    }}

    // 2. Valid thumbnail attributes + broken image error fallback without loop
    const cardWrap = renderProductThumbnail(
      {{
        StockCode: '23166',
        Description: '<script>alert(1)</script> STORAGE JAR',
        image_url: '/product-images/cat_ceramic_jar.webp',
        image_alt: '<script>alert(1)</script> STORAGE JAR',
        image_is_placeholder: false,
        image_match_type: 'category_fallback',
        image_attribution: 'Author / CC BY 4.0',
      }},
      {{ variant: 'card', showMatchBadge: true }}
    );
    const img = cardWrap.children[0];
    if (img.getAttribute('src') !== '/product-images/cat_ceramic_jar.webp') throw new Error('unexpected src');
    if (img.getAttribute('loading') !== 'lazy') throw new Error('missing lazy loading');
    if (img.getAttribute('decoding') !== 'async') throw new Error('missing async decoding');
    if (img.getAttribute('width') !== '240' || img.getAttribute('height') !== '150') throw new Error('missing card dimensions');
    if (!cardWrap.children.some((c) => c.textContent === 'Category')) throw new Error('missing Category tag');

    // Trigger error once -> switches to placeholder; second error -> no loop
    img.dispatch('error');
    if (img.src !== PLACEHOLDER_IMAGE_URL || img.dataset.fallbackApplied !== '1') {{
      throw new Error('error fallback failed');
    }}
    let srcSetCount = 0;
    const origDesc = Object.getOwnPropertyDescriptor(StubNode.prototype, 'src');
    Object.defineProperty(img, 'src', {{
      get() {{ return this.attrs.src || ''; }},
      set(v) {{ srcSetCount += 1; this.attrs.src = String(v); }},
    }});
    img.dispatch('error');
    if (srcSetCount !== 0) throw new Error('error handler looped on placeholder');

    // 3. renderTable safe DOM node rendering + textContent escaping for XSS payload
    const tableWrap = renderTable({{
      columns: [
        {{ key: 'image_url', label: 'Image', render: (_v, row) => renderProductThumbnail(row) }},
        {{ key: 'StockCode', label: 'StockCode', mono: true }},
        {{ key: 'Description', label: 'Description' }},
      ],
      rows: [
        {{ StockCode: '<img src=x>', Description: '<script>xss</script>', image_url: 'https://evil.example/x.png' }},
      ],
    }});
    const tbody = tableWrap.children[0].children[1];
    const rowCells = tbody.children[0].children;
    if (rowCells[0].children[0].children[0].src !== PLACEHOLDER_IMAGE_URL) {{
      throw new Error('table external image did not fall back to placeholder');
    }}
    if (rowCells[1].textContent !== '<img src=x>' || rowCells[2].textContent !== '<script>xss</script>') {{
      throw new Error('textContent escaping failed');
    }}
    console.log('NODE_PHASE94_OK');
    """

    proc = subprocess.run(
        [node_exe, "--input-type=module", "-e", node_script],
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert proc.returncode == 0, proc.stderr
    assert "NODE_PHASE94_OK" in proc.stdout
