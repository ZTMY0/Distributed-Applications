"""Codec Protobuf-like (stdlib) — voir document.proto pour le schéma canonique."""

from __future__ import annotations

from typing import List


def _encode_varint(value: int) -> bytes:
    out = bytearray()
    while value > 0x7F:
        out.append((value & 0x7F) | 0x80)
        value >>= 7
    out.append(value & 0x7F)
    return bytes(out)


def _decode_varint(data: bytes, pos: int) -> tuple[int, int]:
    result = shift = 0
    while pos < len(data):
        b = data[pos]
        pos += 1
        result |= (b & 0x7F) << shift
        if not (b & 0x80):
            return result, pos
        shift += 7
    raise ValueError("Varint tronqué")


def _encode_string(field_num: int, value: str) -> bytes:
    tag = (field_num << 3) | 2
    payload = value.encode("utf-8")
    return _encode_varint(tag) + _encode_varint(len(payload)) + payload


def _encode_int32(field_num: int, value: int) -> bytes:
    tag = (field_num << 3) | 0
    return _encode_varint(tag) + _encode_varint(value)


class Document:
    def __init__(self) -> None:
        self.id: int = 0
        self.title: str = ""
        self.author: str = ""
        self.tags: List[str] = []
        self.classification: str = ""
        self.priority: str = ""

    def SerializeToString(self) -> bytes:
        parts = [
            _encode_int32(1, self.id),
            _encode_string(2, self.title),
            _encode_string(3, self.author),
        ]
        for tag in self.tags:
            parts.append(_encode_string(4, tag))
        if self.classification:
            parts.append(_encode_string(5, self.classification))
        if self.priority:
            parts.append(_encode_string(6, self.priority))
        return b"".join(parts)

    def ParseFromString(self, data: bytes) -> None:
        self.id = 0
        self.title = ""
        self.author = ""
        self.tags = []
        self.classification = ""
        self.priority = ""
        pos = 0
        while pos < len(data):
            tag, pos = _decode_varint(data, pos)
            field_num = tag >> 3
            wire_type = tag & 0x07
            if wire_type == 0:
                value, pos = _decode_varint(data, pos)
                if field_num == 1:
                    self.id = value
            elif wire_type == 2:
                length, pos = _decode_varint(data, pos)
                raw = data[pos : pos + length]
                pos += length
                text = raw.decode("utf-8")
                if field_num == 2:
                    self.title = text
                elif field_num == 3:
                    self.author = text
                elif field_num == 4:
                    self.tags.append(text)
                elif field_num == 5:
                    self.classification = text
                elif field_num == 6:
                    self.priority = text
            else:
                raise ValueError(f"Wire type non supporté : {wire_type}")


def document_to_proto(doc) -> Document:
    """Convertit un models.Document vers le message Protobuf."""
    pb = Document()
    pb.id = doc.id
    pb.title = doc.title
    pb.author = doc.author
    for t in doc.tags:
        pb.tags.append(t)
    pb.classification = doc.classification
    return pb


def proto_to_dict(pb: Document) -> dict:
    return {
        "id": pb.id,
        "title": pb.title,
        "author": pb.author,
        "tags": list(pb.tags),
        "classification": pb.classification or "internal",
        "priority": pb.priority or None,
    }
