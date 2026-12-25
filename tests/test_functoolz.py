import functools
import typing
from typing import assert_type

import tlz
import toolz


def test_basic_identity():
    """Type checker should correctly infer types for identity."""
    x = toolz.identity(5)
    _ = assert_type(x, int)

    y = tlz.identity("hello")
    _ = assert_type(y, str)


def test_compose_left():
    composed_func = toolz.compose_left(str.strip, str.upper)
    result = composed_func("  hello world  ")
    assert result == "HELLO WORLD"


def test_compose():
    """Test compose with type assertions."""
    composed = toolz.compose(str.upper, str.strip)
    _ = assert_type(composed("  hello  "), str)


class TestPipe:
    def test_pipe_two_functions_type_inference(self):
        """pipe(data, f0, f1) should infer T0->T1->T2 correctly."""

        def int_to_str(x: int) -> str:
            return str(x)

        def str_to_float(s: str) -> float:
            return float(s)

        result = toolz.pipe(42, int_to_str, str_to_float)
        _ = assert_type(result, float)
        assert result == 42.0

    def test_pipe_three_functions_type_inference(self):
        """pipe(data, f1, f2, f3) should infer T0 -> T1 -> T2 -> T3 correctly."""

        def int_to_str(x: int) -> str:
            return str(x)

        def str_to_float(s: str) -> float:
            return float(s)

        def float_to_bool(f: float) -> bool:
            return f > 0

        result = toolz.pipe(42, int_to_str, str_to_float, float_to_bool)
        _ = assert_type(result, bool)
        assert result

    def test_pipe_with_list_transformation(self):
        """pipe() should correctly infer types through list transformations."""

        def double_all(xs: list[int]) -> list[int]:
            return [x * 2 for x in xs]

        def sum_all(xs: list[int]) -> int:
            return sum(xs)

        def to_string(x: int) -> str:
            return str(x)

        result = toolz.pipe([1, 2, 3], double_all, sum_all, to_string)
        _ = assert_type(result, str)
        assert result == "12"


class TestJuxt:
    """Tests for juxt function."""

    def test_basic(self) -> None:
        """juxt should apply multiple functions and return a tuple."""

        def inc(x: int) -> int:
            return x + 1

        def double(x: int) -> int:
            return x * 2

        j = toolz.juxt(inc, double)
        result = j(10)

        _ = assert_type(result, tuple[int, int])
        assert result == (11, 20)

    def test_single_function(self) -> None:
        """juxt with single function should return single-element tuple."""

        def inc(x: int) -> int:
            return x + 1

        j = toolz.juxt(inc)
        result = j(10)

        _ = assert_type(result, tuple[int])
        assert result == (11,)

    def test_heterogeneous(self) -> None:
        """juxt should support functions with different return types."""

        def to_str(x: int) -> str:
            return str(x)

        def to_float(x: int) -> float:
            return float(x)

        def identity(x: int) -> int:
            return x

        j = toolz.juxt(to_str, to_float, identity)
        result = j(42)

        _ = assert_type(result, tuple[str, float, int])
        assert result == ("42", 42.0, 42)

    def test_list_input(self) -> None:
        """juxt should accept a list of functions (less precise typing)."""

        def inc(x: int) -> int:
            return x + 1

        def double(x: int) -> int:
            return x * 2

        funcs = [inc, double]
        j = toolz.juxt(funcs)
        result = j(10)

        # List input can't have precise tuple length at type-check time
        _ = assert_type(result, tuple[int, ...])
        assert result == (11, 20)

    def test_empty(self) -> None:
        """juxt with no functions should return empty tuple."""
        j = toolz.juxt()
        result = j(10)

        _ = assert_type(result, tuple[()])
        assert result == ()


class TestCurry:
    """Tests for curry with ParamSpec-aware typing."""

    def test_full_application_preserves_return_type(self) -> None:
        """curry(func)(all_args) should return T, not T | curry[T]."""

        def add(x: int, y: int) -> int:
            return x + y

        curried_add = toolz.curry(add)
        result = curried_add(2, 3)

        _ = assert_type(result, int)
        assert result == 5

    def test_partial_application_returns_partial(self) -> None:
        """curry(func)(some_args) should return functools.partial[T]."""

        def add(x: int, y: int) -> int:
            return x + y

        curried_add = toolz.curry(add)
        partial_result = curried_add(2)

        _ = assert_type(partial_result, functools.partial[int])
        # The partial can be called to get the final result
        assert partial_result(3) == 5

    def test_decorator_usage(self) -> None:
        """@curry should work as a decorator and preserve param types."""

        @toolz.curry
        def multiply(x: int, y: int) -> int:
            return x * y

        result = multiply(3, 4)
        _ = assert_type(result, int)
        assert result == 12

    def test_keyword_arguments(self) -> None:
        """Curried functions should support keyword arguments."""

        def greet(name: str, greeting: str = "Hello") -> str:
            return f"{greeting}, {name}!"

        curried_greet = toolz.curry(greet)
        result = curried_greet(name="World", greeting="Hi")

        _ = assert_type(result, str)
        assert result == "Hi, World!"

    def test_func_property_preserves_signature(self) -> None:
        """The .func property should have the original callable's type."""

        class _AddFunc(typing.Protocol):
            def __call__(self, x: int, y: int) -> int: ...

        def add(x: int, y: int) -> int:
            return x + y

        curried_add = toolz.curry(add)

        # This _assignment_ is still a valid check
        # basedpyright will validate that the assignment given is valid
        # Revealing the type of curried_add.func shows that it has named kwargs x & y of type int
        # Therefore, this assignment is a test if basedpyright is blocking in CI
        # ...which it is. This is a stub library.
        func: _AddFunc = curried_add.func
        assert func(1, 2) == 3

    def test_curry_via_tlz(self) -> None:
        """curry should also work through the tlz namespace."""

        def sub(a: int, b: int) -> int:
            return a - b

        curried_sub = tlz.curry(sub)
        result = curried_sub(10, 3)

        _ = assert_type(result, int)
        assert result == 7


def test_instance_property_reduce_type():
    """__reduce__ should keep the instance/value types in its state."""
    from collections.abc import Callable

    from toolz.functoolz import InstanceProperty

    class Widget:
        pass

    def get_value(_widget: Widget) -> int:
        return 42

    prop = InstanceProperty(get_value)
    if typing.TYPE_CHECKING:
        _ = assert_type(
            prop.__reduce__(),
            tuple[
                type[InstanceProperty[Widget, int]],
                tuple[
                    Callable[[Widget], int] | None,
                    Callable[[Widget, int], None] | None,
                    Callable[[Widget], None] | None,
                    str | None,
                    int | None,
                ],
            ],
        )
    callable_, state = prop.__reduce__()
    assert callable_ is InstanceProperty
    assert state[0] is get_value
