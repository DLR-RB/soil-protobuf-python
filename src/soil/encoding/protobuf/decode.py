"""
Conversion of serialized protobuf messages to SOIL types,
following the decoding rules of the specification.

All functions raise a `ValueError` for data that must be rejected.
"""

from datetime import UTC
from math import isfinite
from typing import Any
from unicodedata import normalize

from google.protobuf.message import DecodeError
from soil.data import Path, Sample, SampleTree, Timestamp, Value, ValueType
from soil.messaging import Message, MessageType

from .soil_pb2 import NULL_VALUE, PbMessageType
from .wire import (
    DecodingList,
    DecodingMap,
    DecodingMessage,
    DecodingPath,
    DecodingValue,
)

_MESSAGE_TYPES: dict[int, MessageType] = {
    PbMessageType.DATA: MessageType.DATA,
    PbMessageType.REQUEST: MessageType.REQUEST,
    PbMessageType.DELETE: MessageType.DELETION,
    PbMessageType.SUBSCRIPTION_INCLUDE: MessageType.SUBSCRIPTION_INCLUSION,
    PbMessageType.SUBSCRIPTION_EXCLUDE: MessageType.SUBSCRIPTION_EXCLUSION,
    PbMessageType.SUBSCRIPTION_CLEAR: MessageType.SUBSCRIPTION_DELETION,
}

# The range of timestamps that can be represented
_EARLIEST_TIME = Timestamp(1, 1, 1, tzinfo=UTC)
_LATEST_TIME = Timestamp(9999, 12, 31, 23, 59, 59, 999999, tzinfo=UTC)

# Field numbers of the `value` oneof
_INTEGER, _DOUBLE = 2, 3

# Wire types
_VARINT, _FIXED64 = 0, 1


def decodeMessage(data: bytes) -> Message:
    """ Decode a serialized `PbMessage` """
    raw = _parse(DecodingMessage, data)
    # Unknown enum values are preserved by protobuf, and are rejected here
    messageType = _MESSAGE_TYPES.get(raw.type)
    if messageType is None:
        raise ValueError(f"Unknown message type ({raw.type})")

    def optional(field: str) -> Any:
        return getattr(raw, field) if raw.HasField(field) else None

    # The data is ignored in all other messages
    if messageType == MessageType.DATA:
        tree = _decodeTree(raw.data)
    else:
        tree = SampleTree.empty()

    return Message(
        type=messageType,
        path=Path(raw.path),
        data=tree,
        count=optional("count"),
        depth=optional("depth"),
        time=_decodeTime(optional("start_time")),
        end=_decodeTime(optional("end_time")),
        id=optional("id"),
    )


def decodeTaggedValue(data: bytes) -> Value:
    """ Decode a serialized `PbValue`, in the same way as a value within a message """
    return _decodeValue(_parse(DecodingValue, data))


def decodeValueContent(data: bytes, valueType: ValueType) -> Value:
    """ Decode the payload of a value field of the given type """
    match valueType:
        case ValueType.NONE:
            if data:
                raise ValueError("A null value has no content")
            return Value(None)
        case ValueType.INTEGER:
            # Protobuf would ignore data after the VarInt, if it forms other fields
            if not _isVarInt(data):
                raise ValueError("An integer must be a single VarInt")
            tagged = bytes([_INTEGER << 3 | _VARINT]) + data
            return _decodeValue(_parse(DecodingValue, tagged))
        case ValueType.DOUBLE:
            if len(data) != 8:
                raise ValueError(f"A double must have 8 bytes, not {len(data)}")
            tagged = bytes([_DOUBLE << 3 | _FIXED64]) + data
            return _decodeValue(_parse(DecodingValue, tagged))
        case ValueType.STRING:
            return Value(data.decode())
        case ValueType.DATA:
            return Value(bytes(data))
        case ValueType.PATH:
            return Value(Path(_parse(DecodingPath, data).components))
        case ValueType.LIST:
            return Value(_decodeList(_parse(DecodingList, data)))
        case ValueType.MAP:
            return Value(_decodeMap(_parse(DecodingMap, data)))


def _isVarInt(data: bytes) -> bool:
    """ Check that the data is exactly one VarInt of at most 64 bits """
    if not 0 < len(data) <= 10 or (len(data) == 10 and data[9] > 1):
        return False
    # All bytes but the last one have the continuation bit set
    return not data[-1] & 0x80 and all(byte & 0x80 for byte in data[:-1])


def _parse(messageClass: Any, data: bytes) -> Any:
    """ Parse a protobuf message, reporting invalid data as a `ValueError` """
    try:
        return messageClass.FromString(data)
    except DecodeError as error:
        raise ValueError(f"Invalid protobuf data: {error}") from error


def _decodeValue(raw: Any) -> Value:
    """ Decode the `value` oneof of a sample or value """
    field = raw.WhichOneof("value")
    match field:
        case "integer": return Value(raw.integer)
        case "double": return Value(raw.double)
        case "string": return Value(raw.string)
        case "data": return Value(raw.data)
        case "path": return Value(Path(raw.path.components))
        case "list": return Value(_decodeList(raw.list))
        case "map": return Value(_decodeMap(raw.map))
        case "null":
            if raw.null != NULL_VALUE:
                raise ValueError(f"Invalid null value ({raw.null})")
            return Value(None)
        # Also the case for values of types that are unknown to this version
        case _: raise ValueError("Value without a known type")


def _decodeList(raw: Any) -> list[Value]:
    """ Decode the elements of a `PbList` """
    return [_decodeValue(element) for element in raw.values]


def _lastEntries(entries: Any) -> dict[str, Any]:
    """
    Get the last entry for each name, where equivalent names (NFC) are the same name.
    """
    return {normalize("NFC", entry.key): entry.value for entry in entries}


def _decodeMap(raw: Any) -> dict[str, Value]:
    """ Decode the entries of a `PbMap` """
    return {key: _decodeValue(value) for key, value in _lastEntries(raw.values).items()}


def _decodeTree(raw: Any) -> SampleTree:
    """ Decode a `PbTree` and all of its children """
    samples = [
        Sample(
            value=_decodeValue(sample),
            timestamp=_decodeTime(sample.time if sample.HasField("time") else None),
        )
        for sample in raw.samples
    ]
    children = {name: _decodeTree(child) for name, child in _lastEntries(raw.children).items()}
    # The tree keeps the last of several samples with the same timestamp
    return SampleTree(samples, children)


def _decodeTime(seconds: float | None) -> Timestamp | None:
    """ Convert the seconds since 1970 to a timestamp, clamped to the supported range """
    if seconds is None:
        return None
    if not isfinite(seconds):
        raise ValueError(f"Timestamps must be finite, not {seconds}")
    try:
        return Timestamp.fromTimeIntervalSince1970(seconds)
    except OverflowError:
        # Clamp to the range of `datetime`
        return _LATEST_TIME if seconds > 0 else _EARLIEST_TIME
