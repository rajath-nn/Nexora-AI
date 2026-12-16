"""Phase 10.2 Design Tokens, Theme Engine, Switcher, and Plotly Theme Tests."""

from __future__ import annotations

import shutil
import subprocess

import pytest

from src.config import PROJECT_ROOT


def test_css_semantic_tokens_and_html_theme_bootstrap() -> None:
    css_dir = PROJECT_ROOT / "frontend" / "assets" / "css"
    vars_css = (css_dir / "variables.css").read_text(encoding="utf-8")

    # Light theme semantic tokens
    for token in (
        "color-scheme: light;",
        "--nx-bg: #f7f7f4;",
        "--nx-surface: #ffffff;",
        "--nx-surface-alt: #f1f1ec;",
        "--nx-surface-hover: #eaeae4;",
        "--nx-sidebar: #171a22;",
        "--nx-text: #171a22;",
        "--nx-primary: #635bdb;",
        "--nx-primary-solid: #635bdb;",
        "--nx-muted: #59606d;",
        "--nx-success: #16a085;",
        "--nx-chart-text:",
        "--nx-chart-grid:",
        "--nx-text-xs: 0.75rem;",
        "--nx-text-xl: 1.5rem;",
    ):
        assert token in vars_css

    # Dark theme semantic tokens
    assert "[data-theme='dark']" in vars_css
    for dark_token in (
        "color-scheme: dark;",
        "--nx-bg: #0f1117;",
        "--nx-surface: #171a22;",
        "--nx-surface-alt: #1e222d;",
        "--nx-surface-hover: #252a37;",
        "--nx-sidebar: #111319;",
        "--nx-text: #f3f4f6;",
        "--nx-primary: #7a73ff;",
        "--nx-primary-solid: #5b53d6;",
        "--nx-primary-solid-hover: #4e46c8;",
        "--nx-success: #2dd4bf;",
    ):
        assert dark_token in vars_css

    # Early inline boot script appears before variables.css and switcher exists in topbar
    index_html = (PROJECT_ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    boot_pos = index_html.find("window.__NEXORA_THEME_BOOT__")
    vars_pos = index_html.find("/assets/css/variables.css")
    assert boot_pos != -1 and vars_pos != -1 and boot_pos < vars_pos

    for attr in (
        'id="nx-theme-switch"',
        'role="group"',
        'aria-label="Color theme"',
        'data-theme-pref="light"',
        'data-theme-pref="dark"',
        'data-theme-pref="system"',
        'id="nx-health-pill"',
    ):
        assert attr in index_html


def test_theme_engine_and_plotly_reactivity_via_node() -> None:
    node_exe = shutil.which("node")
    if not node_exe:
        pytest.skip("Node.js executable not found in PATH")

    theme_uri = (PROJECT_ROOT / "frontend" / "assets" / "js" / "theme.js").as_uri()
    state_uri = (PROJECT_ROOT / "frontend" / "assets" / "js" / "state.js").as_uri()
    charts_uri = (PROJECT_ROOT / "frontend" / "assets" / "js" / "charts.js").as_uri()

    node_script = f"""
    const storageMap = new Map();
    let prefersDark = false;
    const mediaListeners = [];

    function makeButton(pref) {{
      const classes = new Set();
      const attrs = {{}};
      return {{
        dataset: {{ themePref: pref }},
        classList: {{
          toggle: (cls, force) => (force ? classes.add(cls) : classes.delete(cls)),
          contains: (cls) => classes.has(cls),
        }},
        setAttribute: (k, v) => {{ attrs[k] = String(v); }},
        getAttribute: (k) => attrs[k] ?? null,
        closest: (sel) => (sel === '.nx-theme-btn' ? null : null),
      }};
    }}

    const btnLight = makeButton('light');
    const btnDark = makeButton('dark');
    const btnSystem = makeButton('system');
    const buttons = [btnLight, btnDark, btnSystem];
    for (const b of buttons) {{
      b.closest = (sel) => (sel === '.nx-theme-btn' ? b : null);
    }}

    const clickHandlers = [];
    const switchEl = {{
      addEventListener: (evt, fn) => {{
        if (evt === 'click') clickHandlers.push(fn);
      }},
    }};

    const docAttrs = {{}};
    const docStyle = {{}};
    globalThis.document = {{
      documentElement: {{
        setAttribute: (k, v) => {{ docAttrs[k] = String(v); }},
        getAttribute: (k) => docAttrs[k] ?? null,
        style: docStyle,
      }},
      getElementById: (id) => (id === 'nx-theme-switch' ? switchEl : null),
      querySelectorAll: (sel) => (sel === '#nx-theme-switch .nx-theme-btn' ? buttons : []),
      createElement: (tag) => ({{ tagName: tag, className: '', style: {{}}, setAttribute() {{}}, appendChild() {{}} }}),
      createTextNode: (t) => ({{ textContent: String(t) }}),
    }};

    const newPlotCalls = [];
    const reactCalls = [];
    const purgeCalls = [];
    globalThis.window = {{
      localStorage: {{
        getItem: (k) => (storageMap.has(k) ? storageMap.get(k) : null),
        setItem: (k, v) => {{ storageMap.set(k, String(v)); }},
      }},
      matchMedia: () => ({{
        get matches() {{ return prefersDark; }},
        addEventListener: (_evt, fn) => mediaListeners.push(fn),
      }}),
      getComputedStyle: () => ({{
        getPropertyValue: (name) => {{
          const dark = docAttrs['data-theme'] === 'dark';
          const map = {{
            '--nx-primary': dark ? '#7a73ff' : '#635bdb',
            '--nx-info': dark ? '#38bdf8' : '#0284c7',
            '--nx-success': dark ? '#2dd4bf' : '#16a085',
            '--nx-warning': dark ? '#f59e0b' : '#d97706',
            '--nx-muted': dark ? '#8b93a3' : '#6b7280',
            '--nx-chart-text': dark ? '#f3f4f6' : '#171a22',
            '--nx-chart-muted': dark ? '#8b93a3' : '#6b7280',
            '--nx-chart-grid': dark ? '#222634' : '#eeeeea',
            '--nx-chart-line': dark ? '#2a2f3d' : '#e5e5df',
            '--nx-chart-hover-bg': dark ? '#1e222d' : '#ffffff',
            '--nx-chart-hover-border': dark ? '#3b4254' : '#d0d0c8',
          }};
          return map[name] || '';
        }},
      }}),
      Plotly: {{
        newPlot: (c, t, l, cfg) => newPlotCalls.push({{ c, t, l, cfg }}),
        react: (c, t, l, cfg) => reactCalls.push({{ c, t, l, cfg }}),
        purge: (c) => purgeCalls.push(c),
      }},
    }};

    const themeMod = await import({theme_uri!r});
    const stateMod = await import({state_uri!r});
    const chartsMod = await import({charts_uri!r});

    // 1. Default initialization -> system (light when prefersDark=false)
    themeMod.initThemeEngine({{ onThemeChange: () => chartsMod.updateChartsTheme() }});
    if (docAttrs['data-theme'] !== 'light' || docStyle.colorScheme !== 'light') {{
      throw new Error('Default theme did not resolve to light');
    }}
    if (stateMod.appState.theme.preference !== 'system' || btnSystem.getAttribute('aria-pressed') !== 'true') {{
      throw new Error('Default system preference state mismatch');
    }}

    // 2. Render a theme-reactive Plotly chart
    const chartHost = {{ isConnected: true, replaceChildren() {{}} }};
    chartsMod.renderPlotlyChart(
      chartHost,
      (t) => [{{ x: [1], y: [2], type: 'bar', marker: {{ color: t.palette[0] }} }}],
      {{ title: 'Test' }}
    );
    if (newPlotCalls.length !== 1 || newPlotCalls[0].t[0].marker.color !== '#635bdb') {{
      throw new Error('Initial Plotly light theme failed');
    }}

    // 3. Click Dark switcher button -> persists + updates DOM + updates Plotly via react()
    clickHandlers[0]({{ target: btnDark }});
    if (docAttrs['data-theme'] !== 'dark' || docStyle.colorScheme !== 'dark') {{
      throw new Error('Dark click failed');
    }}
    if (storageMap.get('nexora_theme') !== 'dark') {{
      throw new Error('Dark preference was not persisted');
    }}
    if (btnDark.getAttribute('aria-pressed') !== 'true' || btnSystem.getAttribute('aria-pressed') !== 'false') {{
      throw new Error('aria-pressed not updated on Dark click');
    }}
    if (reactCalls.length !== 1 || reactCalls[0].t[0].marker.color !== '#7a73ff' || reactCalls[0].l.font.color !== '#f3f4f6') {{
      throw new Error('Plotly chart did not update to dark theme');
    }}

    // 4. System change ignored when explicit Light/Dark is active
    prefersDark = false;
    mediaListeners.forEach((fn) => fn());
    if (docAttrs['data-theme'] !== 'dark') {{
      throw new Error('Explicit dark mode should ignore system change');
    }}

    // 5. Switch to System -> follows system preference changes
    clickHandlers[0]({{ target: btnSystem }});
    if (docAttrs['data-theme'] !== 'light' || storageMap.get('nexora_theme') !== 'system') {{
      throw new Error('Switching back to system failed');
    }}
    prefersDark = true;
    mediaListeners.forEach((fn) => fn());
    if (docAttrs['data-theme'] !== 'dark') {{
      throw new Error('System preference change listener failed');
    }}

    // 6. Unavailable localStorage handled gracefully
    globalThis.window.localStorage = {{
      getItem: () => {{ throw new Error('blocked'); }},
      setItem: () => {{ throw new Error('blocked'); }},
    }};
    const resFallback = themeMod.applyTheme('light', {{ persist: true }});
    if (resFallback.resolved !== 'light' || docAttrs['data-theme'] !== 'light') {{
      throw new Error('Blocked localStorage fallback failed');
    }}

    chartsMod.cleanupCharts();
    if (purgeCalls.length < 1) {{
      throw new Error('cleanupCharts did not purge container');
    }}
    """

    proc = subprocess.run([node_exe, "--input-type=module", "-e", node_script], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, f"Node theme test failed:\\nSTDOUT: {proc.stdout}\\nSTDERR: {proc.stderr}"
