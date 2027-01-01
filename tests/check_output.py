#!/usr/bin/env python3
"""
Checks gallerypack's output against the EventsGallery files it was made from.

Usage: check_output.py <EventsGallery directory> <output directory>...

Cards are parsed here from scratch instead of reusing PKSM-Core, so that mistakes in the packer
can't hide in the test. The order of the cards depends on how the OS lists directories, so it isn't
checked.
"""

import bz2
import hashlib
import itertools
import json
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

GENERATIONS = (4, 5, 6, 7)
EXTENSIONS = {"wc7", "wc6", "wc7full", "wc6full", "pgf", "wc4", "pgt", "pcd"}
LANGUAGES = {1: "JPN", 2: "ENG", 3: "FRE", 4: "ITA", 5: "GER", 7: "SPA", 8: "KOR", 9: "CHS", 10: "CHT"}
MATCH_FIELDS = ("species", "form", "gender", "item", "id", "TID", "SID", "shiny", "moves")

MANAPHY = 490
MANAPHY_EGG_MOVES = [294, 145, 346, 0]  # Tail Glow, Bubble, Water Sport
GEN4_ITEMS = {8: 454, 9: 452, 10: 455, 12: 467}  # Key items that are implied by the card type


def u16(data, offset):
    return struct.unpack_from("<H", data, offset)[0]


def decrypt_pk4(data):
    """Decrypts and unshuffles the box data of a Gen 4 Pokemon"""
    if u16(data, 0x64) == 0 and u16(data, 0x66) == 0:
        return data  # Already decrypted
    pid, seed = struct.unpack_from("<IH", data)[0], u16(data, 6)
    words = []
    for word in struct.unpack_from("<64H", data, 8):
        seed = (seed * 0x41C64E6D + 0x6073) & 0xFFFFFFFF
        words.append(word ^ (seed >> 16))
    body = struct.pack("<64H", *words)
    order = list(itertools.permutations(range(4)))[((pid >> 13) & 31) % 24]
    blocks = [None] * 4
    for position, block in enumerate(order):
        blocks[block] = body[position * 32 : position * 32 + 32]
    return data[:8] + b"".join(blocks)


def parse_gen4(card, extension):
    kind = card[0]
    pokemon = kind in (1, 2, 7)
    pk4 = decrypt_pk4(card[8 : 8 + 136])
    pid, tid, sid = struct.unpack_from("<I", pk4)[0], u16(pk4, 0x0C), u16(pk4, 0x0E)
    info = {
        "pokemon": pokemon,
        "id": 0 if extension == "pgt" else u16(card, 0x150),
        "item": GEN4_ITEMS.get(kind, u16(card, 4)),
        "species": u16(pk4, 8),
        "form": pk4[0x40] >> 3,
        "gender": (pk4[0x40] >> 1) & 3,
        "moves": [u16(pk4, 0x28 + i * 2) for i in range(4)],
        "TID": tid,
        "SID": sid,
        "shiny": (pid >> 16) ^ (pid & 0xFFFF) ^ tid ^ sid < 8,
        "language": pk4[0x17],
    }
    if kind == 7:
        info.update(species=MANAPHY, gender=2, moves=MANAPHY_EGG_MOVES, shiny=False, language=2)
    if pokemon and info["species"] == MANAPHY and (kind == 7 or u16(pk4, 0x3A) & 0x4000):
        info["form"] = -1  # Manaphy's egg has its own sprite
    return info


def parse_gen5(card):
    return {
        "pokemon": card[0xB3] == 1,
        "id": u16(card, 0xB0),
        "item": u16(card, 0),
        "species": u16(card, 0x1A),
        "form": -1 if u16(card, 0x1A) == MANAPHY and card[0x5C] == 1 else card[0x1C],
        "gender": card[0x35],
        "moves": [u16(card, 0x12 + i * 2) for i in range(4)],
        "TID": u16(card, 0),
        "SID": u16(card, 2),
        "shiny": card[0x37] == 2,
        "language": card[0x1D],
    }


def parse_gen6_7(card, extension):
    if extension.endswith("full"):
        card = card[0x208:]
    title = card[2 : 2 + 72].decode("utf-16-le", "surrogatepass").split("\0")[0]
    return {
        "pokemon": card[0x51] == 0,
        "id": u16(card, 0),
        "item": u16(card, 0x68),
        "species": u16(card, 0x82),
        "form": -1 if u16(card, 0x82) == MANAPHY and card[0xD1] == 1 else card[0x84],
        "gender": card[0xA1],
        "moves": [u16(card, 0x7A + i * 2) for i in range(4)],
        "TID": u16(card, 0x68),
        "SID": u16(card, 0x6A),
        "shiny": card[0xA3] == 2,
        "language": card[0x85],
        "title": title,
    }


def parse(card, extension):
    if extension in ("pgt", "pcd", "wc4"):
        info = parse_gen4(card, extension)
    elif extension == "pgf":
        info = parse_gen5(card)
    else:
        info = parse_gen6_7(card, extension)
    if not info["pokemon"]:
        info.update(species=-1, form=-1, gender=-1, moves=[0] * 4, TID=0, SID=0, shiny=False)
    return info


def match_key(info):
    return tuple(tuple(info[f]) if f == "moves" else info[f] for f in MATCH_FIELDS)


def read_gallery(gallery, gen):
    """Lists the (extension, released, content, language) of every card that has to be packed"""
    released = gallery / "Released" / f"Gen {gen}"
    folders = [(released / "3DS" / "Wondercards" if gen == 7 else released / "Wondercards", True)]
    if gen == 4:
        folders.append((released / "Pokemon Ranger Manaphy Egg", True))
    folders.append((gallery / "Unreleased" / f"Gen {gen}", False))

    cards = []
    for folder, is_released in folders:
        for path in folder.rglob("*"):
            extension = path.suffix[1:]
            if extension not in EXTENSIONS or not path.is_file():
                continue
            content = path.read_bytes()
            info = parse(content, extension)
            if info["pokemon"] and info["species"] == 0:
                continue  # Broken card, skipped on purpose
            named = [lang for lang in LANGUAGES.values() if f"({lang})" in path.stem]
            language = named[0] if named else LANGUAGES.get(info["language"], "ENG")
            cards.append((extension, is_released, content, language))
    return cards


def read_packed(out, name):
    packed = (out / name).read_bytes()
    assert (out / f"{name}.sha").read_bytes() == hashlib.sha256(packed).digest(), f"{name}: wrong hash"
    return bz2.decompress(packed)


def check_generation(gallery, out, gen):
    source = read_gallery(gallery, gen)
    assert source, "no cards in the gallery"
    data = read_packed(out, f"data{gen}.bin.bz2")
    sheet = json.loads(read_packed(out, f"sheet{gen}.json.bz2"))
    cards, matches = sheet["wondercards"], sheet["matches"]
    assert sheet["gen"] == str(gen), "wrong generation"

    # The data holds every card of the gallery, once per file, without gaps
    offset = 0
    contents = []
    for index, card in enumerate(cards):
        assert card["offset"] == offset, f"card {index}: wrong offset"
        contents.append(data[offset : offset + card["size"]])
        offset += card["size"]
    assert offset == len(data), "the cards don't cover the whole data"
    packed = Counter((c["type"], c["released"], content) for c, content in zip(cards, contents))
    expected = Counter(card[:3] for card in source)
    missing, extra = (expected - packed).total(), (packed - expected).total()
    assert packed == expected, f"{missing} cards missing, {extra} cards not in the gallery"

    # The sheet describes each card correctly
    infos = []
    for index, (card, content) in enumerate(zip(cards, contents)):
        info = parse(content, card["type"])
        infos.append(info)
        for field in ("species", "form", "gender", "moves", "TID", "SID", "item", "id"):
            assert card[field] == info[field], (
                f"card {index} ({card['name']}): {field} is {card[field]}, expected {info[field]}"
            )
        if card["type"] != "pgt":
            prefix = f"{info['id']:04} - "
            assert card["name"].startswith(prefix), f"card {index}: wrong name {card['name']}"
            if "title" in info:
                assert card["name"] == prefix + info["title"], f"card {index}: wrong name {card['name']}"

    # There's one match per distinct event, with all of the languages it was released in
    languages = defaultdict(set)
    released = set()
    content_languages = defaultdict(set)
    for extension, is_released, content, language in source:
        key = match_key(parse(content, extension))
        languages[key].add(language)
        content_languages[content].add(language)
        if is_released:
            released.add((key, language))
    seen = set()
    for match in matches:
        keys = {match_key(infos[index]) for index in match.values()}
        assert len(keys) == 1, f"match {match} mixes different events"
        key = keys.pop()
        assert key not in seen, f"match {match} is a duplicate"
        seen.add(key)
        assert set(match) == languages[key], f"match {match}: expected languages {languages[key]}"
        for language, index in match.items():
            assert language in content_languages[contents[index]], f"match {match}: {language} is wrong"
            assert cards[index]["released"] or (key, language) not in released, (
                f"match {match}: {language} is unreleased, but there's a released card"
            )
    assert seen == set(languages), f"{len(set(languages) - seen)} events have no match"
    ids = [infos[next(iter(match.values()))]["id"] for match in matches]
    assert ids == sorted(ids), "matches aren't sorted by id"
    return len(cards), len(matches)


def main():
    if len(sys.argv) < 3:
        print(__doc__.strip())
        return 2
    failed = False
    for out in map(Path, sys.argv[2:]):
        for gen in GENERATIONS:
            try:
                cards, matches = check_generation(Path(sys.argv[1]), out, gen)
                print(f"ok    {out} gen {gen}: {cards} cards, {matches} matches")
            except (AssertionError, OSError, ValueError, LookupError) as error:
                failed = True
                print(f"FAIL  {out} gen {gen}: {type(error).__name__}: {error}")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
