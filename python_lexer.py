"""Распознавание фрагментов Python и сопоставление скобок."""

import keyword
import re
from bisect import bisect_right


LABELS = {"keyword": "Ключевое слово", "name": "Идентификатор", "number": "Число",
          "string": "Строка", "comment": "Комментарий",
          "operator": "Оператор / знак", "bracket": "Скобка"}

DIGITS = r"[0-9](?:_?[0-9])*"
EXPONENT = rf"[eE][+-]?{DIGITS}"
NUMBER = re.compile(
    rf"0[xX](?:_?[0-9a-fA-F])+|0[bB](?:_?[01])+|0[oO](?:_?[0-7])+"
    rf"|(?:{DIGITS}\.(?:{DIGITS})?|\.{DIGITS})(?:{EXPONENT})?[jJ]?"
    rf"|{DIGITS}(?:{EXPONENT})?[jJ]?"
)
QUOTES = ('"""', "'''", '"', "'")
PREFIXES = {"r", "u", "b", "f", "t", "fr", "rf", "br", "rb", "tr", "rt"}
BRACKETS = {"(": ")", "[": "]", "{": "}"}
CLOSERS = set(BRACKETS.values())
OPERATORS = re.compile(r"\*\*=|//=|<<=|>>=|\.\.\.|==|!=|<=|>=|:=|->|\*\*|//|<<|>>"
                       r"|[+*/%@&|^\-]=|[+*/%@&|^~<>=:;,.\\-]")


def string_opening(source, start):
    for length in (0, 1, 2):
        prefix = source[start:start + length].lower()
        if length and (len(prefix) != length or prefix not in PREFIXES):
            continue
        for quote in QUOTES:
            if source.startswith(quote, start + length):
                return quote, start + length + len(quote)
    return None


def lex(source):
    index = 0
    while index < len(source):
        start = index
        char = source[index]
        if char == "#":
            end = source.find("\n", index)
            index = len(source) if end < 0 else end
            yield "comment", start, index
        elif opening := string_opening(source, index):
            quote, index = opening
            while index < len(source):
                if source.startswith(quote, index):
                    index += len(quote)
                    break
                if source[index] == "\n" and len(quote) == 1:
                    break
                index += 2 if source[index] == chr(92) and index + 1 < len(source) else 1
            yield "string", start, index
        elif char.isidentifier():
            index += 1
            while index < len(source) and ("a" + source[index]).isidentifier():
                index += 1
            kind = "keyword" if keyword.iskeyword(source[start:index]) else "name"
            yield kind, start, index
        elif number := NUMBER.match(source, index):
            index = number.end()
            yield "number", start, index
        elif char in BRACKETS or char in CLOSERS:
            index += 1
            yield "bracket", start, index
        elif operator := OPERATORS.match(source, index):
            index = operator.end()
            yield "operator", start, index
        else:
            index += 1


def line_fragments(source):
    lines = source.split("\n")
    offsets = [0]
    for line in lines[:-1]:
        offsets.append(offsets[-1] + len(line) + 1)
    result = [[] for line in lines]
    for kind, start, end in lex(source):
        first = bisect_right(offsets, start) - 1
        last = bisect_right(offsets, end - 1) - 1
        for row in range(first, last + 1):
            left = max(0, start - offsets[row])
            right = min(len(lines[row]), end - offsets[row])
            if left < right:
                result[row].append((kind, left, right, lines[row][left:right]))
    return result


def bracket_pairs(rows):
    pairs, stack = {}, []
    for line, fragments in enumerate(rows, 1):
        for kind, left, _, char in fragments:
            if kind != "bracket":
                continue
            position = line, left
            if char in BRACKETS:
                stack.append((BRACKETS[char], position))
            elif stack and stack[-1][0] == char:
                _, opening = stack.pop()
                pairs[position] = pairs[opening] = (opening, position)
            else:
                stack.clear()
    return pairs


def glowing_fragments(fragments, pairs, line, hit, first_visible, last_visible):
    kind, left, right, text = fragments[line - 1][hit]
    pair = pairs.get((line, left)) if kind == "bracket" else None
    if pair is None:
        yield line, kind, left, right, text
        return
    opening, closing = pair
    for row in range(max(opening[0], first_visible), min(closing[0], last_visible) + 1):
        for fragment in fragments[row - 1]:
            if opening <= (row, fragment[1]) <= closing:
                yield row, *fragment
