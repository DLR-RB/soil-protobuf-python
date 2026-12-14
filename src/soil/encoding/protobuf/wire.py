"""
Message classes for decoding, for the rules that the generated classes can't cover.
"""

from typing import Any

from google.protobuf import descriptor_pb2, descriptor_pool, message_factory

from . import soil_pb2


def _createDecodingClasses() -> tuple[Any, ...]:
    """
    Create message classes which decode maps as lists of entries.

    Generated map fields don't preserve the order of the entries, but the order
    is needed to determine the last one of several equivalent names.
    A map has the same wire format as a repeated field of its entry messages,
    so the schema is identical apart from the map option of these messages.
    """
    schema = descriptor_pb2.FileDescriptorProto()
    soil_pb2.DESCRIPTOR.CopyToProto(schema)
    for message in schema.message_type:
        for nested in message.nested_type:
            nested.options.ClearField("map_entry")

    # A separate pool, since the names are already used by the generated classes
    pool = descriptor_pool.DescriptorPool()
    pool.Add(schema)
    return tuple(
        message_factory.GetMessageClass(pool.FindMessageTypeByName(f"soil.{name}"))
        for name in ("PbMessage", "PbValue", "PbPath", "PbList", "PbMap")
    )


DecodingMessage, DecodingValue, DecodingPath, DecodingList, DecodingMap = _createDecodingClasses()
"""
Variants of the generated classes used for decoding, where the map fields
(`PbTree.children` and `PbMap.values`) are lists of entries with a `key` and a `value`.
"""
