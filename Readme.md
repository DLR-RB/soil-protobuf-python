# Protobuf encoding for SOIL (Python)

This repository provides a SOIL `MessageEncoding` based on [Google Protocol Buffers](https://protobuf.dev/).

## Usage

```python
from soil.encoding.protobuf import ProtobufEncoding

encoding = ProtobufEncoding()

# Use it with any FrameConnection
frames: FrameConnection = ...
connection = frames.apply(encoding)
```

## Protobuf definitions

The protobuf definitions are tracked in the [SOIL documentation](https://gitlab.gsoc.dlr.de/gitlab/rb/mit/mcs/luna/soil/soil-documentation), because they apply to implementations in other languages as well.

A general description of the encoding is also provided in the same repository.

### Regenerate python files

To regenerate the python code,  first set up the environment:

```bash
python -m venv venv
./venv/Scripts/Activate.ps1
source venv/bin/activate

pip install -e ".[dev]"
```

Now regenerate the files, using the `soil.proto` file:

```bash
python -m grpc_tools.protoc -I. --python_out=src/soil/encoding/protobuf --pyi_out=src/soil/encoding/protobuf soil.proto
```

## Tests

To run the tests, set up the environment (see [previous section](#regenerate-python-files)).

Then run:

```bash
python -m unittest src.tests.proto_tests
```
