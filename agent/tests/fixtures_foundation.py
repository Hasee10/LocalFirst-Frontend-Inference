"""Claude-authored FOUNDATION TEST fixture (not a demo, not local-model output). Exercises every V4
section variant so renderers can be browser-verified independently of inference."""


def fixture_page(direction="swiss", scene="orbital"):
    pal = {"surface": "#F2F0E9", "ink": "#121210", "muted": "#55524C", "accent": "#8A4B16",
           "accentInk": "#FAF8F2", "panel": "#1A1916", "panelInk": "#ECE8DF"}
    sec = lambda i, t, c: {"id": i, "type": t, "config": c}  # noqa: E731
    return {
        "brand": "FOUNDATION TEST",
        "tokens": {"palette": pal, "display": "grotesk", "density": "comfortable", "direction": direction},
        "nav": {"links": [{"label": "Studio", "href": "#studio"}, {"label": "Work", "href": "#work"},
                          {"label": "Process", "href": "#process"}], "cta": {"label": "Contact", "href": "#cta"}},
        "sections": [
            sec("hero", "hero", {"eyebrow": "Foundation test", "title": "Structure you can read at a glance",
                                 "lede": "A fixture page that exercises every section variant of the V4 foundation.",
                                 "cta": {"label": "Primary action", "href": "#cta"}, "layout": "split-right",
                                 "meta": {"label": "Details", "items": [{"k": "Sections", "v": "8"}, {"k": "Scenes", "v": "1"}]},
                                 "scene": {"enabled": True, "kind": scene, "geometry": "icosahedron", "color": "#8A4B16",
                                           "motion": "calm"}}),
            sec("studio", "editorial", {"kicker": "Studio", "title": "Precise work for complex products.",
                                        "body": ["First paragraph of fixture copy describing the studio in plain terms.",
                                                 "Second paragraph with a little more detail."],
                                        "pullquote": "A fixture pull quote.", "align": "left"}),
            sec("capabilities", "feature-grid", {"eyebrow": "Capabilities", "title": "What the fixture covers",
                                                 "columns": 3, "align": "left",
                                                 "items": [{"title": f"Capability {i}", "body": "One concrete sentence."} for i in range(1, 5)]}),
            sec("work", "showcase", {"eyebrow": "Work", "title": "Selected examples", "alternate": True,
                                     "items": [{"tag": "UI", "title": "Interface preview", "body": "Example.", "visual": "interface"},
                                               {"tag": "System", "title": "Architecture", "body": "Example.", "visual": "architecture"},
                                               {"tag": "Product", "title": "Assembly", "body": "Example.", "visual": "assembly"}]}),
            sec("process", "process", {"eyebrow": "Process", "title": "Three stages", "orientation": "vertical",
                                       "steps": [{"title": "Discover", "body": "Step one."}, {"title": "Design", "body": "Step two."},
                                                 {"title": "Deliver", "body": "Step three."}]}),
            sec("ops", "data-table", {"title": "Example table", "columns": [{"key": "a", "label": "Item", "kind": "text"},
                                      {"key": "b", "label": "Count", "kind": "number"}, {"key": "c", "label": "Status", "kind": "status"}],
                                      "rows": [{"a": "Alpha", "b": "12", "c": "Active"}, {"a": "Beta", "b": "3", "c": "Late"},
                                               {"a": "Gamma", "b": "7", "c": "Queued"}], "searchable": True, "exampleData": True}),
            sec("intake", "form", {"title": "Example form", "submitLabel": "Submit",
                                   "fields": [{"name": "name", "label": "Name", "type": "text", "required": True},
                                              {"name": "email", "label": "Email", "type": "email", "required": True},
                                              {"name": "kind", "label": "Type", "type": "select", "options": ["One", "Two"]}]}),
            sec("cta", "cta", {"title": "Start the conversation", "body": "Fixture closing line.",
                               "cta": {"label": "Primary action", "href": "#top"}, "align": "left"}),
        ],
        "footer": {"blurb": "Foundation test fixture.", "groups": [], "copyright": "Foundation test"},
    }
