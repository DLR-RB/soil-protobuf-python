from typing import override

from soil.data.sampletree import SampleTree

from soil.data import ImmutableSampleTree, Path, Sample, Timestamp, Value
from soil.messaging import MessageEncoding, Message, MessageType

from .soil_pb2 import PbMessage, PbMessageType, PbTree, PbSample, PbPath


class ProtobufEncoding(MessageEncoding):
    """
    A message encoding using Google Protocol Buffers
    """

    @override
    def encode(self, message: Message) -> bytes:
        """
        Convert a message to binary data for transmission.

        Parameters:
            message (Message):
                The message to encode

        Returns:
            (bytes)
                The binary data of the encoded message
        """
        out = PbMessage(
            type = encodeType(message.type),
            path = message.path,
            start_time = timestamp(message.time),
            end_time = timestamp(message.end),
            count = message.count,
            depth = message.depth,
            id = message.id,
            data = encodeTree(message.data)
        )
        return out.SerializeToString()


    @override
    def decode(self, data: bytes) -> Message:
        """
        Extract a message from binary data.

        Parameters:
            data(bytes)
                The encoded message

        Returns:
            Message
                The decoded message
        """
        decoded = PbMessage()
        decoded.ParseFromString(data)

        def getOptionalInt(value: int, field: str) -> int | None:
            if not decoded.HasField(field):
                return None
            return value

        def getTime(value: float, field: str) -> Timestamp | None:
            if not decoded.HasField(field):
                return None
            return Timestamp.fromTimeIntervalSince1970(value)

        return Message(
            type = decodeType(decoded.type),
            path = Path(decoded.path),
            data = decodeTree(decoded.data),
            count = getOptionalInt(decoded.count, "count"),
            depth = getOptionalInt(decoded.depth, "depth"),
            time = getTime(decoded.start_time, "start_time"),
            end = getTime(decoded.end_time, "end_time"),
            id = getOptionalInt(decoded.id, "id")
        )

# MARK: Decoding

def decodeType(type: PbMessageType) -> MessageType:
    match type:
        case PbMessageType.DATA: return MessageType.DATA
        case PbMessageType.REQUEST: return MessageType.REQUEST
        case PbMessageType.DELETE: return MessageType.DELETION
        case PbMessageType.SUBSCRIPTION_INCLUDE: return MessageType.SUBSCRIPTION_INCLUSION
        case PbMessageType.SUBSCRIPTION_EXCLUDE: return MessageType.SUBSCRIPTION_EXCLUSION
        case PbMessageType.SUBSCRIPTION_CLEAR: return MessageType.SUBSCRIPTION_DELETION
        case _: raise ValueError(f"Unknown message type: {type}")

def decodeValue(sample: PbSample) -> int | str | float | bytes | Path | None:
    match sample.WhichOneof("value"):
        case None: return None
        case "integer": return sample.integer
        case "double": return sample.double
        case "string": return sample.string
        case "data": return sample.data
        case "path": return Path(sample.path.components)
        case _: raise ValueError(f"Can't determine value of sample: field {sample.WhichOneof("value_type")}")

def decodeSample(sample: PbSample) -> Sample:
    time = Timestamp.fromTimeIntervalSince1970(sample.time) if sample.HasField("time") else None
    return Sample(
        value = Value(decodeValue(sample)),
        timestamp = time
    )

def decodeTree(tree: PbTree) -> ImmutableSampleTree:
    return ImmutableSampleTree(
        samples = [decodeSample(s) for s in tree.samples],
        children = {k: decodeTree(v) for k, v in tree.children.items()}
    )

# MARK: Encoding

def encodeType(type: MessageType) -> PbMessageType:
    match type:
        case MessageType.DATA: return PbMessageType.DATA
        case MessageType.REQUEST: return PbMessageType.REQUEST
        case MessageType.DELETION: return PbMessageType.DELETE
        case MessageType.SUBSCRIPTION_INCLUSION: return PbMessageType.SUBSCRIPTION_INCLUDE
        case MessageType.SUBSCRIPTION_EXCLUSION: return PbMessageType.SUBSCRIPTION_EXCLUDE
        case MessageType.SUBSCRIPTION_DELETION: return PbMessageType.SUBSCRIPTION_CLEAR

def timestamp(value: Timestamp | None) -> float | None:
    if value is None:
        return None
    return value.timeIntervalSince1970

def encodeSample(sample: Sample) -> PbSample:
    result = PbSample(
        time = timestamp(sample.timestamp)
    )
    match sample.value.value:
        case None: pass # No value set indicates null
        case int(x): result.integer = x
        case float(x): result.double = x
        case str(x): result.string = x
        case bytes(x): result.data = x
        case Path(x): result.path = PbPath(x)
    return result

def encodeTree(tree: SampleTree) -> PbTree:
    result = PbTree(samples=[encodeSample(s) for s in tree.samples])
    for key, value in tree.children.items():
        result.children[key].CopyFrom(encodeTree(value))
    return result