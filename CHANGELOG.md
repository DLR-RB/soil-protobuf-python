# CHANGELOG

## 1.0.0

First stable release of the protobuf encoding for SOIL in Python.

It implements the protobuf encoding of the SOIL documentation and requires soil-core 1.0.0 or newer.
The package is imported as `soil.encoding.protobuf`, as part of the `soil.encoding` namespace package of soil-core.

- **Messages**: `ProtobufEncoding`, a SOIL `MessageEncoding` for all message types.
- **Values**: encoding of single values, either tagged with their type or as only their content.
- **Decoding rules**: follows the specification for invalid data, unknown and repeated fields, and equivalent names.
- **Clamping**: integers, ids, counts, depths and timestamps outside of the supported range are limited to it.
- **Typing**: ships a `py.typed` marker and type stubs for the generated code.
