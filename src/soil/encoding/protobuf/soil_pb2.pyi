from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class PbMessageType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    DATA: _ClassVar[PbMessageType]
    REQUEST: _ClassVar[PbMessageType]
    DELETE: _ClassVar[PbMessageType]
    SUBSCRIPTION_INCLUDE: _ClassVar[PbMessageType]
    SUBSCRIPTION_EXCLUDE: _ClassVar[PbMessageType]
    SUBSCRIPTION_CLEAR: _ClassVar[PbMessageType]

class PbNull(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    NULL_VALUE: _ClassVar[PbNull]
DATA: PbMessageType
REQUEST: PbMessageType
DELETE: PbMessageType
SUBSCRIPTION_INCLUDE: PbMessageType
SUBSCRIPTION_EXCLUDE: PbMessageType
SUBSCRIPTION_CLEAR: PbMessageType
NULL_VALUE: PbNull

class PbPath(_message.Message):
    __slots__ = ("components",)
    COMPONENTS_FIELD_NUMBER: _ClassVar[int]
    components: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, components: _Optional[_Iterable[str]] = ...) -> None: ...

class PbValue(_message.Message):
    __slots__ = ("integer", "double", "string", "data", "path", "list", "map", "null")
    INTEGER_FIELD_NUMBER: _ClassVar[int]
    DOUBLE_FIELD_NUMBER: _ClassVar[int]
    STRING_FIELD_NUMBER: _ClassVar[int]
    DATA_FIELD_NUMBER: _ClassVar[int]
    PATH_FIELD_NUMBER: _ClassVar[int]
    LIST_FIELD_NUMBER: _ClassVar[int]
    MAP_FIELD_NUMBER: _ClassVar[int]
    NULL_FIELD_NUMBER: _ClassVar[int]
    integer: int
    double: float
    string: str
    data: bytes
    path: PbPath
    list: PbList
    map: PbMap
    null: PbNull
    def __init__(self, integer: _Optional[int] = ..., double: _Optional[float] = ..., string: _Optional[str] = ..., data: _Optional[bytes] = ..., path: _Optional[_Union[PbPath, _Mapping]] = ..., list: _Optional[_Union[PbList, _Mapping]] = ..., map: _Optional[_Union[PbMap, _Mapping]] = ..., null: _Optional[_Union[PbNull, str]] = ...) -> None: ...

class PbList(_message.Message):
    __slots__ = ("values",)
    VALUES_FIELD_NUMBER: _ClassVar[int]
    values: _containers.RepeatedCompositeFieldContainer[PbValue]
    def __init__(self, values: _Optional[_Iterable[_Union[PbValue, _Mapping]]] = ...) -> None: ...

class PbMap(_message.Message):
    __slots__ = ("values",)
    class ValuesEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: PbValue
        def __init__(self, key: _Optional[str] = ..., value: _Optional[_Union[PbValue, _Mapping]] = ...) -> None: ...
    VALUES_FIELD_NUMBER: _ClassVar[int]
    values: _containers.MessageMap[str, PbValue]
    def __init__(self, values: _Optional[_Mapping[str, PbValue]] = ...) -> None: ...

class PbSample(_message.Message):
    __slots__ = ("time", "integer", "double", "string", "data", "path", "list", "map", "null")
    TIME_FIELD_NUMBER: _ClassVar[int]
    INTEGER_FIELD_NUMBER: _ClassVar[int]
    DOUBLE_FIELD_NUMBER: _ClassVar[int]
    STRING_FIELD_NUMBER: _ClassVar[int]
    DATA_FIELD_NUMBER: _ClassVar[int]
    PATH_FIELD_NUMBER: _ClassVar[int]
    LIST_FIELD_NUMBER: _ClassVar[int]
    MAP_FIELD_NUMBER: _ClassVar[int]
    NULL_FIELD_NUMBER: _ClassVar[int]
    time: float
    integer: int
    double: float
    string: str
    data: bytes
    path: PbPath
    list: PbList
    map: PbMap
    null: PbNull
    def __init__(self, time: _Optional[float] = ..., integer: _Optional[int] = ..., double: _Optional[float] = ..., string: _Optional[str] = ..., data: _Optional[bytes] = ..., path: _Optional[_Union[PbPath, _Mapping]] = ..., list: _Optional[_Union[PbList, _Mapping]] = ..., map: _Optional[_Union[PbMap, _Mapping]] = ..., null: _Optional[_Union[PbNull, str]] = ...) -> None: ...

class PbTree(_message.Message):
    __slots__ = ("samples", "children")
    class ChildrenEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: PbTree
        def __init__(self, key: _Optional[str] = ..., value: _Optional[_Union[PbTree, _Mapping]] = ...) -> None: ...
    SAMPLES_FIELD_NUMBER: _ClassVar[int]
    CHILDREN_FIELD_NUMBER: _ClassVar[int]
    samples: _containers.RepeatedCompositeFieldContainer[PbSample]
    children: _containers.MessageMap[str, PbTree]
    def __init__(self, samples: _Optional[_Iterable[_Union[PbSample, _Mapping]]] = ..., children: _Optional[_Mapping[str, PbTree]] = ...) -> None: ...

class PbMessage(_message.Message):
    __slots__ = ("type", "path", "start_time", "end_time", "count", "depth", "id", "data")
    TYPE_FIELD_NUMBER: _ClassVar[int]
    PATH_FIELD_NUMBER: _ClassVar[int]
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    END_TIME_FIELD_NUMBER: _ClassVar[int]
    COUNT_FIELD_NUMBER: _ClassVar[int]
    DEPTH_FIELD_NUMBER: _ClassVar[int]
    ID_FIELD_NUMBER: _ClassVar[int]
    DATA_FIELD_NUMBER: _ClassVar[int]
    type: PbMessageType
    path: _containers.RepeatedScalarFieldContainer[str]
    start_time: float
    end_time: float
    count: int
    depth: int
    id: int
    data: PbTree
    def __init__(self, type: _Optional[_Union[PbMessageType, str]] = ..., path: _Optional[_Iterable[str]] = ..., start_time: _Optional[float] = ..., end_time: _Optional[float] = ..., count: _Optional[int] = ..., depth: _Optional[int] = ..., id: _Optional[int] = ..., data: _Optional[_Union[PbTree, _Mapping]] = ...) -> None: ...
