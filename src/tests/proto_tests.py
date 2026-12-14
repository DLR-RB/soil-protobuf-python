"""
Tests of the protobuf encoding. The expected bytes are taken from the
specification (`Docs/Encodings/protobuf/Protobuf.md` in the SOIL documentation).
"""

from math import inf, isnan, nan
from struct import pack
from typing import ClassVar
from unittest import TestCase, main

from soil.data import Path, Sample, SampleTree, Timestamp, Value, ValueType
from soil.messaging import Message, MessageType

from soil.encoding.protobuf import ProtobufEncoding

encoding = ProtobufEncoding()


def _hex(text: str) -> bytes:
    return bytes.fromhex(text)


def _time(seconds: float) -> Timestamp:
    return Timestamp.fromTimeIntervalSince1970(seconds)


def _nested(levels: int) -> Value:
    value = Value(1)
    for _ in range(levels):
        value = Value([value])
    return value


ALL_VALUES = [
    Value(None),
    Value(0),
    Value(-(1 << 63)),
    Value((1 << 63) - 1),
    Value(0.0),
    Value(-inf),
    Value(""),
    Value("héllo ✓"),
    Value(b""),
    Value(b"\x00\xff"),
    Value(Path()),
    Value(Path.of("a", "")),
    Value([]),
    Value({}),
    Value([Value(None), Value([Value(1)]), Value({"k": Value(Path.of("p"))})]),
    Value({"b": Value(None), "a": Value([Value("x")]), "": Value({})}),
]


class MessageTests(TestCase):

    def _roundTrip(self, message: Message) -> Message:
        decoded = encoding.decode(encoding.encode(message))
        if decoded == message:
            return decoded
        self.fail(f"Decoded message doesn't match the original:\n{message}\n\nis not equal to:\n\n{decoded}")

    def _checkBytes(self, message: Message, data: str):
        self.assertEqual(encoding.encode(message), _hex(data))
        self.assertEqual(encoding.decode(_hex(data)), message)

    # MARK: Examples of the specification

    def testIntegerAtRoot(self):
        self._checkBytes(Message.value(Value(42), Path()), "42 04 42 02 10 54")

    def testTimestampedDouble(self):
        self._checkBytes(
            Message.value(Value(1.5), Path.of("a"), _time(1700000000.125)),
            "12 01 61 42 14 42 12 09 00 00 08 40 FC 54 D9 41 19 00 00 00 00 00 00 F8 3F")

    def testChildren(self):
        tree = SampleTree(children={
            "b": SampleTree.ofValue(Value(None)),
            "a": SampleTree.ofValue(Value(1)),
        })
        self._checkBytes(
            Message.tree(tree, Path()),
            "42 16 4A 09 0A 01 61 12 04 42 02 10 02 4A 09 0A 01 62 12 04 42 02 48 00")

    def testRequestExample(self):
        self._checkBytes(
            Message.request(Path.of("sensor"), depth=2, id=7),
            "08 01 12 06 73 65 6E 73 6F 72 30 02 38 07")

    def testSubscriptionToEverything(self):
        self._checkBytes(Message.include(Path()), "08 03")

    # MARK: Round trips

    def testAllValueTypes(self):
        for value in ALL_VALUES:
            with self.subTest(value=repr(value.value)):
                decoded = self._roundTrip(Message.value(value, Path.of("x"), _time(1.5)))
                self.assertEqual(decoded.data.samples[0].value, value)

    def testTree(self):
        tree = SampleTree(
            samples=[Sample(Value("val"), _time(10.0)), Sample(Value(2), None)],
            children={
                "child": SampleTree.ofValue(Value(234), _time(11.0), {
                    "nested": SampleTree.ofValue(Value(123), _time(12.0))
                }),
                "empty": SampleTree(),
            })
        decoded = self._roundTrip(Message.tree(tree, Path.of("some", "path"), request=-5, totalMessages=3))
        self.assertIn("empty", decoded.data.children)

    def testAllFieldsForAllTypes(self):
        for messageType in MessageType:
            with self.subTest(type=messageType):
                self._roundTrip(Message(
                    type=messageType, path=Path.of("a"), count=0, depth=0,
                    time=_time(-100.5), end=_time(200.0), id=0))

    def testDataIsOnlyUsedInDataMessages(self):
        tree = SampleTree.ofValue(Value(1))
        message = Message(type=MessageType.REQUEST, data=tree)
        self.assertEqual(encoding.encode(message), _hex("08 01"))
        self.assertTrue(encoding.decode(_hex("08 01 42 04 42 02 10 54")).data.isEmpty)
        # Invalid data is ignored too
        encoding.decode(_hex("08 01 42 02 42 00"))

    def testEmptyMessage(self):
        self.assertEqual(encoding.encode(Message()), b"")
        self.assertEqual(encoding.decode(b""), Message())

    def testSamplesAreSorted(self):
        tree = SampleTree([Sample(Value(3), None), Sample(Value(2), _time(2.0)), Sample(Value(1), _time(1.0))])
        decoded = encoding.decode(encoding.encode(Message.tree(tree, Path())))
        self.assertEqual([s.value.value for s in decoded.data.samples], [1, 2, 3])

    def testMissingTimestampStaysUnset(self):
        decoded = encoding.decode(_hex("42 04 42 02 10 54"))
        self.assertIsNone(decoded.data.samples[0].timestamp)
        self.assertIsNone(decoded.time)

    def testTimestampsSurviveRoundTrip(self):
        for seconds in (-1e9 - 0.000001, 0.000001, 1700000000.123456, 4e9 + 0.999999):
            time = _time(seconds)
            decoded = encoding.decode(encoding.encode(Message(time=time)))
            self.assertEqual(decoded.time, time)

    # MARK: Ranges

    def testOutOfRangeFieldsAreClamped(self):
        decoded = encoding.decode(encoding.encode(Message(
            type=MessageType.REQUEST, count=-4, depth=1 << 70, id=-(1 << 70))))
        self.assertEqual(decoded.count, 0)
        self.assertEqual(decoded.depth, (1 << 64) - 1)
        self.assertEqual(decoded.id, -(1 << 63))

    def testNegativeId(self):
        self._checkBytes(
            Message(type=MessageType.REQUEST, id=-1),
            "08 01 38 FF FF FF FF FF FF FF FF FF 01")

    def testLargeIntegersAreClamped(self):
        self.assertEqual(encoding.decodeValue(encoding.encodeValue(Value(1 << 70))), Value((1 << 63) - 1))

    # MARK: Decoding rules

    def _reject(self, *data: str):
        for item in data:
            with self.subTest(data=item), self.assertRaises(ValueError):
                encoding.decode(_hex(item))

    def testUnknownMessageType(self):
        self._reject("08 06")

    def testSamplesWithoutKnownValue(self):
        self._reject(
            "42 02 42 00",                                  # Empty sample
            "42 0B 42 09 09 00 00 00 00 00 00 00 00",       # Only a timestamp
            "42 04 42 02 50 01",                            # Only an unknown field
            "42 04 42 02 48 01",                            # Invalid null value
            "42 09 42 07 42 05 0A 03 0A 01 61",             # Map entry without value
        )

    def testNonFiniteTimestamps(self):
        self._reject(
            "19 00 00 00 00 00 00 F8 7F",                   # NaN
            "21 00 00 00 00 00 00 F0 7F",                   # Infinity
            "42 0D 42 0B 09 00 00 00 00 00 00 F0 FF 48 00", # -Infinity in a sample
        )

    def testTimestampsOutOfRangeAreClamped(self):
        earliest = Timestamp(1, 1, 1)
        latest = Timestamp(9999, 12, 31, 23, 59, 59, 999999)
        # The largest doubles
        message = encoding.decode(_hex("19 FF FF FF FF FF FF EF FF 21 FF FF FF FF FF FF EF 7F"))
        self.assertEqual((message.time, message.end), (earliest, latest))
        # Just outside of the range
        for seconds, expected in ((-62135596801.0, earliest), (253402300800.0, latest)):
            data = encoding.encode(Message(time=_time(0))).replace(pack("<d", 0), pack("<d", seconds))
            self.assertEqual(encoding.decode(data).time, expected)
        # The latest timestamp survives a round trip
        self.assertEqual(encoding.decode(encoding.encode(Message(time=latest))).time, latest)
        samples = encoding.decode(_hex(
            "42 1A 42 0B 09 FF FF FF FF FF FF EF 7F 10 02 42 0B 09 00 00 00 00 00 00 F0 7E 10 04")).data.samples
        self.assertEqual([(s.value, s.timestamp) for s in samples], [(Value(2), latest)])

    def testMalformedData(self):
        self._reject("12", "12 05 61", "08", "19 00 00", "00 01", "12 01 FF")

    def testUnknownFieldsAreIgnored(self):
        decoded = encoding.decode(_hex("08 01 50 05 62 02 AA BB 6D 00 00 00 00 12 01 61"))
        self.assertEqual(decoded, Message.request(Path.of("a")))

    def testLastScalarIsUsed(self):
        self.assertEqual(encoding.decode(_hex("08 01 38 07 38 09")).id, 9)
        self.assertEqual(encoding.decodeValue(encoding.encodeValue(Value(1))), Value(1))
        self.assertEqual(encoding.decode(_hex("42 06 42 04 10 02 10 04")).data.samples[0].value, Value(2))
        self.assertEqual(encoding.decode(_hex("42 07 42 05 10 02 22 01 78")).data.samples[0].value, Value("x"))

    def testRepeatedDataIsMerged(self):
        # Children "a" = 1 and "b" = 1, then data with the child "a" = 2
        children = encoding.decode(_hex(
            "42 16 4A 09 0A 01 61 12 04 42 02 10 02 4A 09 0A 01 62 12 04 42 02 10 02 "
            "42 0B 4A 09 0A 01 61 12 04 42 02 10 04")).data.children
        self.assertEqual({name: child.samples[0].value for name, child in children.items()},
                         {"a": Value(2), "b": Value(1)})

    def testDuplicateNamesUseTheLastEntry(self):
        # Child "a" = 1, then child "a" = 2
        tree = encoding.decode(_hex(
            "42 16 4A 09 0A 01 61 12 04 42 02 10 02 4A 09 0A 01 61 12 04 42 02 10 04")).data
        self.assertEqual(tree.children["a"].samples[0].value, Value(2))

    def testEquivalentNamesUseTheLastEntry(self):
        precomposed, decomposed = "0A 02 C3 A9", "0A 03 65 CC 81"
        first = f"4A 0A {precomposed} 12 04 42 02 10 02"    # é = 1
        second = f"4A 0B {decomposed} 12 04 42 02 10 04"    # é = 2
        third = f"4A 0A {precomposed} 12 04 42 02 10 06"    # é = 3
        for data, expected in (
            (f"42 19 {first} {second}", 2),
            (f"42 19 {second} {first}", 1),
            (f"42 25 {first} {second} {third}", 3),
        ):
            with self.subTest(expected=expected):
                children = encoding.decode(_hex(data)).data.children
                self.assertEqual(list(children), ["é"])
                self.assertEqual(children["é"].samples[0].value, Value(expected))

    def testEquivalentMapKeysUseTheLastEntry(self):
        first = "0A 08 0A 02 C3 A9 12 02 10 02"             # é = 1
        second = "0A 09 0A 03 65 CC 81 12 02 10 04"         # é = 2
        self.assertEqual(encoding.decodeValue(_hex(f"42 15 {first} {second}")), Value({"é": Value(2)}))
        self.assertEqual(encoding.decodeValue(_hex(f"42 15 {second} {first}")), Value({"é": Value(1)}))

    def testDuplicateTimestampsUseTheLastSample(self):
        message = encoding.decode(_hex("42 08 42 02 10 02 42 02 10 04"))
        self.assertEqual([s.value for s in message.data.samples], [Value(2)])

    def testNestingLimit(self):
        # The protobuf library limits the nesting of messages
        value = _nested(49)
        self.assertEqual(encoding.decode(encoding.encode(Message.value(value, Path()))).data.samples[0].value, value)
        with self.assertRaises(ValueError):
            encoding.decodeValue(encoding.encodeValue(_nested(60)))


class ValueTests(TestCase):

    EXAMPLES: ClassVar = [
        (Value(None), "48 00", ""),
        (Value(5), "10 0A", "0A"),
        (Value(1.5), "19 00 00 00 00 00 00 F8 3F", "00 00 00 00 00 00 F8 3F"),
        (Value("x"), "22 01 78", "78"),
        (Value(b"\x01\x02\x03"), "2A 03 01 02 03", "01 02 03"),
        (Value(Path.of("a", "b")), "32 06 0A 01 61 0A 01 62", "0A 01 61 0A 01 62"),
        (Value([Value(1), Value("x")]), "3A 09 0A 02 10 02 0A 03 22 01 78", "0A 02 10 02 0A 03 22 01 78"),
        (Value({"a": Value(1)}), "42 09 0A 07 0A 01 61 12 02 10 02", "0A 07 0A 01 61 12 02 10 02"),
    ]

    def testExamples(self):
        for value, tagged, content in self.EXAMPLES:
            with self.subTest(value=repr(value.value)):
                self.assertEqual(encoding.encodeValue(value), _hex(tagged))
                self.assertEqual(encoding.decodeValue(_hex(tagged)), value)
                self.assertEqual(encoding.encodeValueContent(value), _hex(content))
                self.assertEqual(encoding.decodeValueContent(_hex(content), value.type), value)

    def testRoundTrips(self):
        for value in ALL_VALUES:
            with self.subTest(value=repr(value.value)):
                self.assertEqual(encoding.decodeValue(encoding.encodeValue(value)), value)
                content = encoding.encodeValueContent(value)
                self.assertEqual(encoding.decodeValueContent(content, value.type), value)

    def testNaN(self):
        self.assertTrue(isnan(encoding.decodeValue(encoding.encodeValue(Value(nan))).value))  # pyright: ignore

    def testEncodingIsDeterministic(self):
        keys = ["", "ab", "a", "é", "z"]
        first = Value({key: Value(None) for key in keys})
        second = Value({key: Value(None) for key in reversed(keys)})
        self.assertEqual(encoding.encodeValue(first), encoding.encodeValue(second))
        self.assertEqual(encoding.encodeValueContent(first), encoding.encodeValueContent(second))

    def testUnknownFieldsAreIgnored(self):
        self.assertEqual(encoding.decodeValue(_hex("10 02 50 01")), Value(1))
        self.assertEqual(encoding.decodeValueContent(_hex("0A 01 61 10 00"), ValueType.PATH), Value(Path.of("a")))
        self.assertEqual(encoding.decodeValueContent(_hex("10 00"), ValueType.LIST), Value([]))

    def testRepeatedFields(self):
        for data, expected in (
            ("10 02 10 04", Value(2)),
            ("10 02 22 01 78", Value("x")),
            # Messages are merged
            ("3A 04 0A 02 10 02 3A 04 0A 02 10 04", Value([Value(1), Value(2)])),
            ("32 03 0A 01 61 32 03 0A 01 62", Value(Path.of("a", "b"))),
            ("42 09 0A 07 0A 01 61 12 02 10 02 42 09 0A 07 0A 01 62 12 02 10 04",
             Value({"a": Value(1), "b": Value(2)})),
            # Entries with the same key are replaced
            ("42 09 0A 07 0A 01 61 12 02 10 02 42 09 0A 07 0A 01 61 12 02 10 04", Value({"a": Value(2)})),
            # Unless the two values belong to the same entry
            ("42 15 0A 13 0A 01 61 12 06 3A 04 0A 02 10 02 12 06 3A 04 0A 02 10 04",
             Value({"a": Value([Value(1), Value(2)])})),
            # Another field of the oneof discards the earlier list
            ("3A 04 0A 02 10 02 10 0A 3A 04 0A 02 10 04", Value([Value(2)])),
        ):
            with self.subTest(data=data):
                self.assertEqual(encoding.decodeValue(_hex(data)), expected)

    def testInvalidTaggedValues(self):
        for data in (
            "",                     # No field
            "50 01",                # Only an unknown field
            "08 01",                # Field outside the oneof
            "12 01 00",             # Wrong wire type
            "10 0A 00",             # Trailing data
            "22 02 78",             # Truncated
            "22 01 FF",             # Invalid UTF-8
            "3A 01 0A 3A 03 02 10 02",  # Only the merged list would be valid
            "3A 01 0A 10 00",       # Truncated list, replaced by an integer
        ):
            with self.subTest(data=data), self.assertRaises(ValueError):
                encoding.decodeValue(_hex(data))

    def testInvalidValueContent(self):
        for valueType, data in (
            (ValueType.NONE, "00"),
            (ValueType.INTEGER, ""),
            (ValueType.INTEGER, "0A 0A"),
            (ValueType.INTEGER, "0A 10 02"),
            (ValueType.INTEGER, "80"),
            (ValueType.INTEGER, "FF FF FF FF FF FF FF FF FF 02"),
            (ValueType.DOUBLE, "00 00"),
            (ValueType.DOUBLE, "00 00 00 00 00 00 F8 3F 00"),
            (ValueType.STRING, "FF"),
            (ValueType.LIST, "0A 00"),
            (ValueType.LIST, "0A 05"),
            (ValueType.MAP, "0A 03 0A 01 61"),
        ):
            with self.subTest(type=valueType, data=data), self.assertRaises(ValueError):
                encoding.decodeValueContent(_hex(data), valueType)


if __name__ == "__main__":
    main()
