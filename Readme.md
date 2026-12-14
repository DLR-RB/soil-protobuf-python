# SOIL Protobuf in Python

[![CI](https://github.com/DLR-RB/soil-protobuf-python/actions/workflows/ci_linter_tests.yml/badge.svg)](https://github.com/DLR-RB/soil-protobuf-python/actions/workflows/ci_linter_tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE.txt)

This package provides a SOIL message and value encoding based on [Google Protocol Buffers](https://protobuf.dev/),
for use with the [SOIL core library for Python](https://github.com/DLR-RB/soil-core-python).

The format is defined by the [protobuf encoding specification](https://github.com/DLR-RB/soil-documentation/blob/main/Docs/Encodings/protobuf/Protobuf.md)
and its [`soil.proto`](https://github.com/DLR-RB/soil-documentation/blob/main/Docs/Encodings/protobuf/soil.proto),
so components in other languages can decode the messages, either with a SOIL library or with code generated from `soil.proto`.

## Installation

Python 3.12 or newer and [`soil-core`](https://github.com/DLR-RB/soil-core-python) 1.0.0 or newer are required.
Since `soil-core` is installed from GitHub, name it together with this package when using `pip` or `uv`:

```bash
pip install git+https://github.com/DLR-RB/soil-core-python.git@1.0.0 git+https://github.com/DLR-RB/soil-protobuf-python.git@1.0.0
```

Or add both as dependencies in a `pyproject.toml`

```toml
dependencies = [
  "soil-core @ git+https://github.com/DLR-RB/soil-core-python.git@1.0.0",
  "soil-protobuf @ git+https://github.com/DLR-RB/soil-protobuf-python.git@1.0.0",
]
```

This also installs `protobuf`.
Import the package as `soil.encoding.protobuf`.

## Usage

### Connections

`ProtobufEncoding` is a `MessageEncoding`, so it can be applied to any `FrameConnection`, e.g. a WebSocket:

```python
from soil.encoding.protobuf import ProtobufEncoding
from soil.interfaces.websocket import WebSocketClient

frames = await WebSocketClient(port=8000).connect()
connection = await frames.apply(ProtobufEncoding())
```

Both sides of a connection must use the same encoding.
Transports which only provide a stream of bytes (e.g. TCP) additionally need a [framing](https://github.com/DLR-RB/soil-documentation/blob/main/Docs/Framing.md).

### Messages

Messages can also be encoded and decoded directly:

```python
from soil.data import Path, Value
from soil.encoding.protobuf import ProtobufEncoding
from soil.messaging import Message

encoding = ProtobufEncoding()

data = encoding.encode(Message.value(Value(21.5), Path.of("sensor", "temperature")))
message = encoding.decode(data)
```

### Values

Single values can be encoded independently of messages, e.g. to store them in files or databases:

```python
from soil.data import Value, ValueType
from soil.encoding.protobuf import ProtobufEncoding

encoding = ProtobufEncoding()

# Tagged: includes the type of the value
data = encoding.encodeValue(Value(5))                    # 10 0A
value = encoding.decodeValue(data)

# Content only: the type must be known when decoding
content = encoding.encodeValueContent(Value(5))          # 0A
value = encoding.decodeValueContent(content, ValueType.INTEGER)
```

## Behaviour

All functions which decode data raise a `ValueError` if the data is invalid.
A connection logs such messages, if it has a logger, and drops them.

The specification leaves some choices to the implementation:

| Topic                      | Behaviour of this package                                                                   |
|:---------------------------|:--------------------------------------------------------------------------------------------|
| Nesting                    | Messages nested deeper than 100 protobuf messages are rejected when decoding, see below     |
| Integers and ids           | Values outside of the `int64` range are clamped when encoding, see below                    |
| Counts and depths          | Values outside of the `uint64` range are clamped when encoding, see below                   |
| Order of names             | Deterministic, but not necessarily the same as in other implementations                     |
| Timestamps                 | Limited range and precision, see below                                                      |

### Clamping

Python integers are unbounded, while the fields of the protobuf messages are not.
Instead of failing, the encoder replaces values outside of the range of a field with the closest limit:

| Value                                                    | Range              |
|:---------------------------------------------------------|:-------------------|
| Integer values (also within lists and maps) and ids      | -2^63 to 2^63 - 1  |
| Counts and depths                                        | 0 to 2^64 - 1      |

This also applies to value encodings. A clamped value is not restored when decoding, and no error or warning is reported.
Decoding doesn't clamp any values. Other implementations may clamp what they receive, e.g. the Java implementation
limits counts and depths to 2^63 - 1.

### Timestamp limitations

- **Range:** Timestamps are limited to the years 1 to 9999 by the `datetime` type of Python.
  Timestamps outside of this range are clamped to its earliest or latest timestamp when decoding, including timestamps of samples.
  Samples of a node which are clamped to the same timestamp are duplicates, so only the last one is kept.
  Other implementations may support a wider range.
- **Precision:** Timestamps are rounded to microseconds when decoding.
  They survive an encoding round trip exactly for dates before the year 2106, since they are transmitted as floating-point seconds.
  Far from 1970 the precision decreases.
- **Finite values:** NaN and infinity are rejected, as required by the specification.

### Nesting limit

The limit of 100 nested messages is the default of the protobuf library.
Each level of a tree or list uses two of them, and each level of a map three.
In a data message, up to **49 levels** of children, 49 nested lists or 32 nested maps can be decoded,
and fewer if these are combined.
The limit is not checked when encoding, so it's possible to encode data that can't be decoded.

### Unknown and repeated fields

As required by the specification, unknown fields are ignored, and fields which appear several times are handled as usual for protobuf,
e.g. the contents of repeated message fields like `data` or `list` are merged.
This also applies to the value encodings.

Parsing is done by the protobuf library, which has further consequences for data that SOIL implementations don't produce:

- A known field with an unexpected wire type is ignored like an unknown field.
- The `data` of a message which isn't a data message is ignored, but must still be valid protobuf.

## Development

Set up an environment in the repository folder using [uv](https://docs.astral.sh/uv/):

```bash
uv sync --extra dev
```

### Tests

```bash
uv run python -m unittest    # tests
uv run ruff check .          # lint
uv run pyright               # type check
```

### Source files

The files are located in `src/soil/encoding/protobuf`:

| File                           | Content                                                                      |
|:-------------------------------|:-----------------------------------------------------------------------------|
| `proto.py`                     | The `ProtobufEncoding` class                                                 |
| `encode.py`                    | Conversion of SOIL types to protobuf messages                                |
| `decode.py`                    | Conversion of protobuf data to SOIL types, including the decoding rules      |
| `wire.py`                      | Message classes used for decoding                                            |
| `soil_pb2.py`, `soil_pb2.pyi`  | Generated from `soil.proto`, don't edit                                      |

### Regenerate the protobuf files

The protobuf definitions are maintained in the [SOIL documentation](https://github.com/DLR-RB/soil-documentation),
because they also apply to implementations in other languages.
After they change, regenerate the files, using the path to a checkout of the documentation:

```bash
uv run python -m grpc_tools.protoc -I ../soil-documentation/Docs/Encodings/protobuf \
    --python_out=src/soil/encoding/protobuf --pyi_out=src/soil/encoding/protobuf soil.proto
```

The generated code requires at least the protobuf version of the compiler that created it.
If `grpcio-tools` was updated, then adjust the `protobuf` dependency in `pyproject.toml` accordingly.

## Copyright and license

### Copyright

SOIL Protobuf Encoding in Python (soil-protobuf-python)

Copyright 2026 DLR - Deutsches Zentrum für Luft- und Raumfahrt e.V.

This product was developed at DLR - GSOC (German Space Operations Center at the German Aerospace Center DLR, https://www.dlr.de/).

### License

This repository is provided under the [MIT license](LICENSE.txt).

## Contributing

Contributions to this project are welcome.
You may open issues, fix or expand documentation, provide new functionality or create more and better tests.
If you have a minor contribution you can open a pull request right away.
For any major contribution please open an issue first or discuss with the repository maintainer.
Please also note that you need to fill out and sign a [contributor license agreement](SOIL%20Individual%20Contributor%20Agreement.pdf).
Also see [CONTRIBUTING.md](CONTRIBUTING.md), the [Code of Conduct](CODE_OF_CONDUCT.md) and the [Security Policy](SECURITY.md).
