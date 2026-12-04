#!/usr/bin/env python3
"""Save, search, and tag bookmarks in a JSON file."""
import json
import os
from html.parser import HTMLParser

DEFAULT_PATH = os.path.expanduser("~/.bookmarks.json")


def load(path=DEFAULT_PATH):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def save(bookmarks, path=DEFAULT_PATH):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(bookmarks, handle, indent=2)


def add_bookmark(bookmarks, title, url, tags=None):
    if not title.strip():
        raise ValueError("title must not be empty")
    if not url.startswith(("http://", "https://")):
        raise ValueError("url must start with http:// or https://")
    clean_tags = []
    for tag in tags or []:
        tag = tag.strip().lower()
        if tag and tag not in clean_tags:
            clean_tags.append(tag)
    bookmarks.append({"title": title.strip(), "url": url, "tags": clean_tags})
    return bookmarks


def update_bookmark(bookmarks, index, title=None, url=None, tags=None):
    """Update a bookmark's provided fields, validating title, URL, and tags."""
    bookmark = bookmarks[index]
    clean_title = None
    if title is not None:
        if not title.strip():
            raise ValueError("title must not be empty")
        clean_title = title.strip()
    if url is not None and not url.startswith(("http://", "https://")):
        raise ValueError("url must start with http:// or https://")
    clean_tags = None
    if tags is not None:
        clean_tags = []
        for tag in tags:
            tag = tag.strip().lower()
            if tag and tag not in clean_tags:
                clean_tags.append(tag)
    if clean_title is not None:
        bookmark["title"] = clean_title
    if url is not None:
        bookmark["url"] = url
    if tags is not None:
        bookmark["tags"] = clean_tags
    return bookmarks


def dedupe(bookmarks):
    result = []
    positions = {}
    for bookmark in bookmarks:
        url = bookmark["url"]
        if url in positions:
            merged = result[positions[url]]
            for tag in bookmark.get("tags", []):
                if tag not in merged["tags"]:
                    merged["tags"].append(tag)
        else:
            positions[url] = len(result)
            merged = dict(bookmark)
            merged["tags"] = list(bookmark.get("tags", []))
            result.append(merged)
    return result


def search(bookmarks, query):
    needle = query.lower()
    return [
        bookmark
        for bookmark in bookmarks
        if needle in bookmark["title"].lower()
        or needle in bookmark["url"].lower()
        or any(needle in tag for tag in bookmark["tags"])
    ]


def by_tag(bookmarks, tag):
    tag = tag.lower()
    return [bookmark for bookmark in bookmarks if tag in bookmark["tags"]]


def remove_by_tag(bookmarks, tag):
    needle = tag.lower()
    return [
        bookmark
        for bookmark in bookmarks
        if needle not in [value.lower() for value in bookmark.get("tags", [])]
    ]


def all_tags(bookmarks):
    """Return a sorted list of unique tags across all bookmarks."""
    tags = set()
    for bookmark in bookmarks:
        tags.update(bookmark.get("tags", []))
    return sorted(tags)


def remove(bookmarks, index):
    return bookmarks[:index] + bookmarks[index + 1:]


def to_markdown(bookmarks):
    """Render bookmarks as a markdown list with tags."""
    lines = ["# Bookmarks", ""]
    for bookmark in bookmarks:
        tags = " ".join("#" + tag for tag in bookmark["tags"])
        suffix = " " + tags if tags else ""
        lines.append("- [%s](%s)%s" % (bookmark["title"], bookmark["url"], suffix))
    return "\n".join(lines) + "\n"


class _BookmarkHTMLParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.bookmarks = []
        self._href = None
        self._text = []
        self._tags = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "a":
            return
        attributes = dict(attrs)
        self._href = attributes.get("href")
        self._text = []
        self._tags = (attributes.get("tags") or "").split(",")

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag.lower() != "a" or self._href is None:
            return
        href = self._href
        self._href = None
        if not href or not href.startswith(("http://", "https://")):
            return
        title = "".join(self._text).strip() or href
        tags = []
        for value in self._tags:
            value = value.strip().lower()
            if value and value not in tags:
                tags.append(value)
        self.bookmarks.append({"title": title, "url": href, "tags": tags})


def from_html(html_text):
    """Extract bookmarks from anchor tags in an HTML document."""
    parser = _BookmarkHTMLParser()
    parser.feed(html_text)
    parser.close()
    return parser.bookmarks


def import_html(path):
    with open(path, encoding="utf-8") as handle:
        return from_html(handle.read())


def rename_tag(bookmarks, old, new):
    """Rename a tag everywhere, merging duplicates created by the rename."""
    old = old.strip().lower()
    new = new.strip().lower()
    if not new:
        raise ValueError("new tag must not be empty")
    for bookmark in bookmarks:
        tags = bookmark.get("tags", [])
        if old not in tags:
            continue
        renamed = []
        for tag in tags:
            candidate = new if tag == old else tag
            if candidate not in renamed:
                renamed.append(candidate)
        bookmark["tags"] = renamed
    return bookmarks
