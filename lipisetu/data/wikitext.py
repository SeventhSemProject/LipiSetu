"""Turn the wikitext of one article into plain paragraphs."""

import html
import re

import mwparserfromhell
from mwparserfromhell.nodes import (
    Argument,
    Comment,
    ExternalLink,
    Heading,
    HTMLEntity,
    Tag,
    Template,
    Text,
    Wikilink,
)

# Namespaces and interwiki prefixes whose links carry no article text.
_DROP_LINK = re.compile(
    r"^\s*:?\s*(file|image|category|media|template|चित्र|फाइल|श्रेणी|मीडिया|ढाँचा|"
    r"[a-z]{2,3}(-[a-z]+)?|simple|commons|wikt|wikisource|s|d)\s*:",
    re.IGNORECASE,
)
_DROP_TAGS = {
    "ref", "references", "table", "gallery", "math", "chem", "timeline", "score", "syntaxhighlight",
    "source", "pre", "templatestyles", "imagemap", "mapframe", "maplink", "style", "noinclude",
    "graph", "hiero", "section", "indicator",
}  # fmt: skip
_BLOCK_TAGS = {"br", "p", "div", "li", "dd", "dt", "blockquote", "poem", "center", "hr"}

# Templates that show their text inline. Every other template is dropped.
_LAST_ARG = {"lang", "transl", "transliteration", "lang-ne", "flagg"}
_RANGE_WORDS = {"to", "-", "–", "and", "or", "by", "x", "×", "to(-)", "and(-)", "+/-", "±"}
_FIRST_ARG = {"nowrap", "small", "big", "nobold", "nobr", "sm", "flag", "झण्डा", "link", "ill"}
_NUMBER_ARG = {"formatnum", "num", "val"}

# Sections after the article body. Headings are compared without spaces and punctuation.
_END_SECTIONS = re.compile(
    r"^(सन्दर्भ|संदर्भ|सन्दर्व|स्रोत|श्रोत|बाह्य|बाहिरी|बाहिरि|यो पनि हेर|यी पनि हेर|यसलाई पनि हेर|"
    r"यो पनि हेर्नु|यी पनि हेर्नु|थप अध्ययन|थप हेर|थप पढ|टिप्पणी|तस्वि?र|तस्वीर|चित्र दीर्घा|चित्रदीर्घा|"
    r"फोटो|ग्यालरी|ग्यालेरी|पादटिप्पणी|ग्रन्थसूची|references|see also|external links|notes|gallery|"
    r"further reading|bibliography|sources|footnotes)",
    re.IGNORECASE,
)

_BEHAVIOUR_SWITCH = re.compile(r"__[A-Z_]+__")
_TABLE_MARK = re.compile(r"^\s*(\{\||\|\}|\|-|\||!)")
_LIST_MARK = re.compile(r"^[*#:;]+\s*")
_URL = re.compile(r"(https?://|www\.)\S+")
_EMPTY_BRACKETS = re.compile(r"[(\[]\s*[,;:।\s/–-]*\s*[)\]]")
# Markup left over from unbalanced tags, quotes and brackets in the source.
_LEFTOVER = re.compile(r"</?[a-zA-Z][^<>]*>?|''+|\[\[|\]\]|\{\{+|\}\}+|\|\s*[a-z_]+\s*=\s*")
_SPACES = re.compile(r"[ \t\u00a0\u2000-\u200a\u202f\u3000]+")


def _template_text(node: Template) -> str:
    name = str(node.name).strip().lower().replace("_", " ")
    if name.startswith("formatnum:"):
        return name.split(":", 1)[1]
    args = [p for p in node.params if not p.showkey]
    if not args:
        return ""
    if name in _LAST_ARG or name.startswith("lang-"):
        return _nodes_text(args[-1].value)
    if name in _FIRST_ARG or name in _NUMBER_ARG:
        return _nodes_text(args[0].value)
    if name in {"convert", "cvt"} and len(args) >= 2:
        return _measure([_nodes_text(arg.value).strip() for arg in args])
    return ""


def _measure(args: list[str]) -> str:
    """The first unit of {{convert}}: "300 m", or "226 to 360 cm" for a range."""
    end = 2
    if args[1].lower() in _RANGE_WORDS and len(args) >= 4:
        end = 4
    return " ".join(args[:end])


def _nodes_text(code) -> str:
    out: list[str] = []
    for node in code.nodes:
        if isinstance(node, Text):
            out.append(str(node))
        elif isinstance(node, HTMLEntity):
            out.append(html.unescape(str(node)))
        elif isinstance(node, Wikilink):
            if not _DROP_LINK.match(str(node.title)):
                out.append(_nodes_text(node.text if node.text is not None else node.title))
        elif isinstance(node, ExternalLink):
            if node.title is not None:
                out.append(_nodes_text(node.title))
        elif isinstance(node, Tag):
            name = str(node.tag).strip().lower()
            if name in _BLOCK_TAGS:
                out.append("\n")
            if name not in _DROP_TAGS and node.contents is not None:
                out.append(_nodes_text(node.contents))
            if name in _BLOCK_TAGS:
                out.append("\n")
        elif isinstance(node, Template):
            out.append(_template_text(node))
        elif isinstance(node, Heading):
            out.append("\n\n")
        elif not isinstance(node, Argument | Comment):
            raise TypeError(f"unexpected wikitext node {type(node).__name__}")
    return "".join(out)


def _body_nodes(code) -> list:
    """All nodes outside reference, link and gallery sections."""
    kept, skip_level = [], None
    for node in code.nodes:
        if isinstance(node, Heading):
            if skip_level is not None and node.level > skip_level:
                continue
            title = _SPACES.sub(" ", _nodes_text(node.title)).strip()
            skip_level = node.level if _END_SECTIONS.match(title) else None
        if skip_level is None:
            kept.append(node)
    return kept


def _is_prose(line: str) -> bool:
    """A list item or a caption without a sentence end is not prose."""
    return line.endswith(("।", "?", "!", "॥", ".", "|", ":", "”", '"', "'", "’", ")")) or (
        len(line.split()) >= 12
    )


def article_paragraphs(wikitext: str) -> list[str]:
    """Return the prose paragraphs of an article, without markup, tables or references."""
    code = mwparserfromhell.parse(wikitext)
    code.nodes = _body_nodes(code)
    text = _BEHAVIOUR_SWITCH.sub("", _nodes_text(code))
    paragraphs = []
    for line in text.split("\n"):
        if _TABLE_MARK.match(line):
            continue
        line = _LEFTOVER.sub("", _URL.sub("", _LIST_MARK.sub("", line)))
        line = _SPACES.sub(" ", _EMPTY_BRACKETS.sub("", line)).strip()
        line = re.sub(r" +([,;।?!)])", r"\1", line)
        if line and _is_prose(line):
            paragraphs.append(line)
    return paragraphs
