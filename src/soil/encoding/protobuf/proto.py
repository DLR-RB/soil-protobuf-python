"""
The SOIL message and value encoding based on Google Protocol Buffers.

The format is specified in the SOIL documentation, see
`Docs/Encodings/protobuf/Protobuf.md`.
"""

from typing import override

from soil.data import Value, ValueType
from soil.messaging import Message, MessageEncoding

from . import decode, encode


class ProtobufEncoding(MessageEncoding):
    """
    A message encoding using Google Protocol Buffers.

    Single values can also be encoded independently of messages, either tagged
    with their type (`encodeValue`), or as only their content (`encodeValueContent`).

    The output is deterministic: equal data is always encoded to the same bytes.
    The order of map entries and child names is chosen by the protobuf library,
    and may differ from other implementations.

    Instances have no state, so one instance can be used for any number of connections.
    """

    @override
    def encode(self, message: Message) -> bytes:
        """
        Convert a message to binary data for transmission.

        Counts, depths, ids and integers outside of the 64-bit range are clamped to it.

        Parameters:
            message (Message):
                The message to encode

        Returns:
            (bytes)
                A serialized `soil.PbMessage`. It is empty for a data message
                with an empty path, no data and no other fields.

        Raises:
            ValueError:
                If a string can't be encoded as UTF-8
        """
        return encode.encodeMessage(message).SerializeToString(deterministic=True)

    @override
    def decode(self, data: bytes) -> Message:
        """
        Extract a message from binary data.

        Timestamps outside of the years 1 to 9999 are clamped to this range.

        Parameters:
            data(bytes)
                A serialized `soil.PbMessage`

        Returns:
            Message
                The decoded message

        Raises:
            ValueError:
                If the data is not a valid message, e.g. it is malformed, has an
                unknown message type, contains a value without a known type or a
                non-finite timestamp, or is nested too deeply
        """
        return decode.decodeMessage(data)

    # MARK: Value encoding

    def encodeValue(self, value: Value) -> bytes:
        """
        Encode a value including its type, as a serialized `soil.PbValue`.

        Integers outside of the `int64` range are clamped to it.
        """
        return encode.encodeValue(value).SerializeToString(deterministic=True)

    def decodeValue(self, data: bytes) -> Value:
        """
        Decode a value encoded with `encodeValue()`.

        Unknown fields are ignored, and repeated fields are handled as in messages.

        Raises:
            ValueError: If the data is not a protobuf message with a value
        """
        return decode.decodeTaggedValue(data)

    def encodeValueContent(self, value: Value) -> bytes:
        """
        Encode only the content of a value, without its type.

        The content of a null value is empty.
        Integers outside of the `int64` range are clamped to it.
        """
        return encode.encodeValueContent(value)

    def decodeValueContent(self, data: bytes, valueType: ValueType) -> Value:
        """
        Decode the content of a value of the given type.

        Raises:
            ValueError: If the data is not the content of a value of this type
        """
        return decode.decodeValueContent(data, valueType)
