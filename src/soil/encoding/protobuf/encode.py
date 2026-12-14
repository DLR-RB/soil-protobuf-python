"""
Conversion of SOIL types to the protobuf messages defined in `soil.proto`.
"""

from math import inf

from soil.data import Path, Sample, SampleTree, Timestamp, Value
from soil.messaging import Message, MessageType

from .soil_pb2 import (
    NULL_VALUE,
    PbList,
    PbMap,
    PbMessage,
    PbMessageType,
    PbPath,
    PbSample,
    PbTree,
    PbValue,
)

_MESSAGE_TYPES: dict[MessageType, PbMessageType] = {
    MessageType.DATA: PbMessageType.DATA,
    MessageType.REQUEST: PbMessageType.REQUEST,
    MessageType.DELETION: PbMessageType.DELETE,
    MessageType.SUBSCRIPTION_INCLUSION: PbMessageType.SUBSCRIPTION_INCLUDE,
    MessageType.SUBSCRIPTION_EXCLUSION: PbMessageType.SUBSCRIPTION_EXCLUDE,
    MessageType.SUBSCRIPTION_DELETION: PbMessageType.SUBSCRIPTION_CLEAR,
}


def encodeMessage(message: Message) -> PbMessage:
    """
    Convert a message to its protobuf representation.

    All fields that are set are written, regardless of the message type,
    except for the data, which is only used in data messages.
    Values outside of the range of a field are clamped to it.
    """
    result = PbMessage(
        type=_MESSAGE_TYPES[message.type],
        path=message.path,
        start_time=_encodeTime(message.time),
        end_time=_encodeTime(message.end),
        count=_clampUnsigned(message.count),
        depth=_clampUnsigned(message.depth),
        id=None if message.id is None else _clampSigned(message.id),
    )
    tree = message.data
    # An absent tree is decoded as an empty one, so empty trees are omitted
    if message.type == MessageType.DATA and (tree.samples or tree.children):
        _fillTree(result.data, tree)
    return result


def encodeValue(value: Value) -> PbValue:
    """
    Convert a value to a `PbValue`.

    Raises a `ValueError` if the value (or a nested one) has an unsupported type.
    """
    result = PbValue()
    _fillValue(result, value)
    return result


def encodeValueContent(value: Value) -> bytes:
    """ Encode the payload of the value field, without its tag and length prefix """
    match value.value:
        case None:
            return b""
        case int() | float():
            # Strip the tag, which is a single byte for all value fields
            return encodeValue(value).SerializeToString()[1:]
        case str(x):
            return x.encode()
        case bytes(x):
            return x
        case Path() as x:
            return PbPath(components=x).SerializeToString()
        case list():
            return encodeValue(value).list.SerializeToString(deterministic=True)
        case dict():
            return encodeValue(value).map.SerializeToString(deterministic=True)


def _fillValue(target: PbSample | PbValue, value: Value) -> None:
    """
    Set the `value` oneof of a sample or value.

    The field is set even for default values like `0` or an empty list,
    since it determines the type of the value.
    """
    match value.value:
        case None:
            target.null = NULL_VALUE
        case int(x):
            target.integer = _clampSigned(x)
        case float(x):
            target.double = x
        case str(x):
            target.string = x
        case bytes(x):
            target.data = x
        # Note: Path must be checked before list, because it is also a list
        case Path() as x:
            target.path.CopyFrom(PbPath(components=x))
        case list() as items:
            result = PbList()
            for item in items:
                _fillValue(result.values.add(), item)
            target.list.CopyFrom(result)
        case dict() as entries:
            result = PbMap()
            for key, item in entries.items():
                _fillValue(result.values[key], item)
            target.map.CopyFrom(result)
        case other:
            raise ValueError(f"Cannot encode value of type {type(other).__name__}")


def _sampleOrder(sample: Sample) -> float:
    """ Sort samples by time, with samples without a timestamp last """
    return inf if sample.timestamp is None else sample.timestamp.timeIntervalSince1970


def _fillTree(target: PbTree, tree: SampleTree) -> None:
    """ Write the samples and children of a tree, with the samples sorted by time """
    # Mark the tree as present, even if it has no content
    target.SetInParent()
    for sample in sorted(tree.samples, key=_sampleOrder):
        result = target.samples.add(time=_encodeTime(sample.timestamp))
        _fillValue(result, sample.value)
    for name, child in tree.children.items():
        _fillTree(target.children[name], child)


def _encodeTime(value: Timestamp | None) -> float | None:
    """ Convert a timestamp to the seconds since 1970 """
    if value is None:
        return None
    return value.timeIntervalSince1970


def _clampUnsigned(value: int | None) -> int | None:
    """ Limit a count or depth to the `uint64` range, so negative values are `0` """
    if value is None:
        return None
    return max(0, min(value, (1 << 64) - 1))


def _clampSigned(value: int) -> int:
    """ Limit an integer or id to the `int64` range """
    return max(-(1 << 63), min(value, (1 << 63) - 1))
