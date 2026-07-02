"""弹幕 protobuf 解析（手写 wire format）。

B 站弹幕 DmSegMobileReply 结构（稳定多年）：
  message DmSegMobileReply {
    repeated DanmakuElem elems = 1;
  }
  message DanmakuElem {
    int64 id = 1;
    int32 progress = 2;
    int32 mode = 3;
    int32 fontsize = 4;
    uint32 color = 5;
    string mid_hash = 6;
    string content = 7;
    int64 ctime = 8;
    int32 weight = 9;
    ...
  }

我们直接读 wire format（varint / length-delimited），不依赖任何 descriptor。
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Tuple


log = logging.getLogger(__name__)


def _read_varint(buf: bytes, pos: int) -> Tuple[int, int]:
    """读取 varint，返回 (value, new_pos)。"""
    result = 0
    shift = 0
    while True:
        b = buf[pos]
        pos += 1
        result |= (b & 0x7F) << shift
        if not (b & 0x80):
            return result, pos
        shift += 7
        if shift > 63:
            raise ValueError("varint too long")


def _skip_field(buf: bytes, pos: int, wire_type: int) -> int:
    """跳过当前字段。"""
    if wire_type == 0:  # varint
        _, pos = _read_varint(buf, pos)
        return pos
    if wire_type == 1:  # 64-bit
        return pos + 8
    if wire_type == 2:  # length-delimited
        length, pos = _read_varint(buf, pos)
        return pos + length
    if wire_type == 5:  # 32-bit
        return pos + 4
    raise ValueError(f"unsupported wire type {wire_type}")


def _parse_elem(buf: bytes) -> Dict[str, Any]:
    """解析单条 DanmakuElem。"""
    elem: Dict[str, Any] = {
        "id": 0, "progress": 0, "mode": 0, "fontsize": 0, "color": 0,
        "user_hash": "", "content": "", "ctime": 0, "weight": 0,
    }
    pos = 0
    n = len(buf)
    while pos < n:
        try:
            tag, pos = _read_varint(buf, pos)
        except Exception:  # noqa: BLE001
            break
        field_no = tag >> 3
        wire_type = tag & 0x07
        if field_no == 1 and wire_type == 0:
            elem["id"], pos = _read_varint(buf, pos)
        elif field_no == 2 and wire_type == 0:
            elem["progress"], pos = _read_varint(buf, pos)
        elif field_no == 3 and wire_type == 0:
            elem["mode"], pos = _read_varint(buf, pos)
        elif field_no == 4 and wire_type == 0:
            elem["fontsize"], pos = _read_varint(buf, pos)
        elif field_no == 5 and wire_type == 0:
            elem["color"], pos = _read_varint(buf, pos)
        elif field_no == 6 and wire_type == 2:
            length, pos = _read_varint(buf, pos)
            elem["user_hash"] = buf[pos:pos + length].decode("utf-8", errors="replace")
            pos += length
        elif field_no == 7 and wire_type == 2:
            length, pos = _read_varint(buf, pos)
            elem["content"] = buf[pos:pos + length].decode("utf-8", errors="replace")
            pos += length
        elif field_no == 8 and wire_type == 0:
            elem["ctime"], pos = _read_varint(buf, pos)
        elif field_no == 9 and wire_type == 0:
            elem["weight"], pos = _read_varint(buf, pos)
        else:
            pos = _skip_field(buf, pos, wire_type)
    return elem


def parse_dm_seg(raw: bytes) -> List[Dict[str, Any]]:
    """解析 /x/v2/dm/web/seg.so 返回的二进制。"""
    if not raw or len(raw) < 2:
        return []
    items: List[Dict[str, Any]] = []
    pos = 0
    n = len(raw)
    try:
        while pos < n:
            tag, pos = _read_varint(raw, pos)
            field_no = tag >> 3
            wire_type = tag & 0x07
            if field_no == 1 and wire_type == 2:
                length, pos = _read_varint(raw, pos)
                elem_buf = raw[pos:pos + length]
                pos += length
                items.append(_parse_elem(elem_buf))
            else:
                pos = _skip_field(raw, pos, wire_type)
    except Exception as e:  # noqa: BLE001
        log.warning("danmaku parse failed (%d bytes, %d items so far): %s", n, len(items), e)
    return items