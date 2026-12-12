"""Explainable checks for frequent accessibility issues in HTML source."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from html.parser import HTMLParser
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Finding:
    rule: str
    severity: str
    message: str
    path: str
    line: int
    element: str


class _Scanner(HTMLParser):
    def __init__(self, path: str) -> None:
        super().__init__(convert_charrefs=True)
        self.path = path
        self.findings: list[Finding] = []
        self.ids: set[str] = set()
        self.label_targets: set[str] = set()
        self.label_depth = 0
        self.heading_level = 0
        self.html_seen = False
        self.controls: list[tuple[str, str | None, bool, bool, int]] = []
        self.link_stack: list[dict[str, object]] = []
        self.button_stack: list[dict[str, object]] = []

    def report(self, rule: str, severity: str, message: str, element: str) -> None:
        self.findings.append(Finding(rule, severity, message, self.path, self.getpos()[0], element))

    def handle_starttag(self, tag: str, attrs_list: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs_list)
        line = self.getpos()[0]
        element = f"<{tag}>"
        element_id = attrs.get("id")
        if element_id:
            if element_id in self.ids:
                self.report("A11Y006", "error", f"Duplicate id '{element_id}' may make labels and references ambiguous.", element)
            self.ids.add(element_id)
        if tag == "html":
            self.html_seen = True
            if not attrs.get("lang", "").strip():
                self.report("A11Y005", "warning", "The html element has no language attribute.", element)
        if tag == "label":
            self.label_depth += 1
            if attrs.get("for"):
                self.label_targets.add(attrs["for"])
        if tag in {"input", "select", "textarea"} and not (tag == "input" and attrs.get("type", "").casefold() == "hidden"):
            named = any(attrs.get(name, "").strip() for name in ("aria-label", "aria-labelledby", "title"))
            if tag == "input" and attrs.get("type", "").casefold() == "image" and attrs.get("alt", "").strip():
                named = True
            self.controls.append((element, attrs.get("id"), self.label_depth > 0, named, line))
        if tag == "img" and "alt" not in attrs:
            self.report("A11Y001", "error", "Image is missing an alt attribute; use descriptive text or alt=\"\" for decorative images.", element)
        if tag in {"a", "button"}:
            node: dict[str, object] = {"tag": tag, "attrs": attrs, "parts": [], "line": line}
            (self.link_stack if tag == "a" else self.button_stack).append(node)
        if tag == "img" and self.link_stack and attrs.get("alt"):
            self.link_stack[-1]["parts"].append(attrs["alt"])
        if len(tag) == 2 and tag[0] == "h" and tag[1].isdigit():
            level = int(tag[1])
            if self.heading_level and level > self.heading_level + 1:
                self.report("A11Y004", "warning", f"Heading level jumps from h{self.heading_level} to h{level}.", element)
            self.heading_level = level

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_data(self, data: str) -> None:
        for stack in (self.link_stack, self.button_stack):
            if stack:
                stack[-1]["parts"].append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "label" and self.label_depth:
            self.label_depth -= 1
        if tag in {"a", "button"}:
            stack = self.link_stack if tag == "a" else self.button_stack
            if stack:
                node = stack.pop()
                attrs = node["attrs"]
                text = " ".join(str(part).strip() for part in node["parts"] if str(part).strip()).strip()
                named = bool(text or attrs.get("aria-label") or attrs.get("aria-labelledby") or attrs.get("title"))
                if not named:
                    code = "A11Y003" if tag == "a" else "A11Y007"
                    label = "Link" if tag == "a" else "Button"
                    self.findings.append(Finding(code, "error", f"{label} has no accessible name.", self.path, int(node["line"]), f"<{tag}>"))


def scan_html(path: Path) -> list[Finding]:
    try:
        source = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError as exc:
        raise ValueError(f"Could not read {path}: {exc}") from exc
    parser = _Scanner(str(path))
    try:
        parser.feed(source)
        parser.close()
    except Exception as exc:
        raise ValueError(f"Could not parse {path}: {exc}") from exc
    if not parser.html_seen:
        parser.findings.append(Finding("A11Y008", "warning", "No html element was found; document language could not be checked.", str(path), 1, "document"))
    for element, control_id, wrapped, named, line in parser.controls:
        if not named and not wrapped and not (control_id and control_id in parser.label_targets):
            parser.findings.append(Finding("A11Y002", "error", "Form control has no explicit label, wrapping label, or accessible name.", str(path), line, element))
    return parser.findings


def scan_path(path: Path) -> list[Finding]:
    if path.is_file():
        if path.suffix.casefold() not in {".html", ".htm"}:
            raise ValueError(f"Expected an .html or .htm file: {path}")
        files = [path]
    elif path.is_dir():
        files = sorted(file for file in path.rglob("*") if file.is_file() and file.suffix.casefold() in {".html", ".htm"})
    else:
        raise ValueError(f"Path does not exist: {path}")
    findings: list[Finding] = []
    for file in files:
        findings.extend(scan_html(file))
    return findings

