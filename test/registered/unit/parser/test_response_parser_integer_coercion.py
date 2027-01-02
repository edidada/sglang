"""Regression tests for exact integer coercion in response_parser._coerce."""

import unittest

from sglang.srt.parser.beam import BEAM_RESPONSE_TEMPLATE
from sglang.srt.parser.chat_parsing import parse_response
from sglang.srt.parser.chat_parsing.response_parser import _coerce
from sglang.test.ci.ci_register import register_cpu_ci
from sglang.test.test_utils import CustomTestCase

register_cpu_ci(est_time=3, suite="base-a-test-cpu")


class ResponseParserIntegerCoercionTest(CustomTestCase):
    def test_whole_number_decimals_are_coerced_exactly(self):
        cases = (
            ("9007199254740993", 9007199254740993),
            ("9007199254740993.0", 9007199254740993),
            ("-9007199254740993.000", -9007199254740993),
            (" 9223372036854775807.0 ", 9223372036854775807),
            ("3.0", 3),
            ("-0.00", 0),
            ("1e3", 1000),
        )
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(_coerce(raw, ("integer",)), expected)

    def test_non_integral_and_unbounded_literals_stay_strings(self):
        for raw in (
            "3.5",
            "9007199254740993.5",
            "nan",
            "inf",
            "-inf",
            "1e100000000",
            "abc",
        ):
            with self.subTest(raw=raw):
                self.assertEqual(_coerce(raw, ("integer",)), raw)

    def test_parse_response_preserves_large_integer_tool_argument(self):
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "lookup",
                    "parameters": {
                        "type": "object",
                        "properties": {"record_id": {"type": "integer"}},
                        "required": ["record_id"],
                    },
                },
            }
        ]

        def parse_id(value: str) -> int:
            text = (
                " to=lookup<|channel|>analysis <|constrain|>xml<|message|>"
                '<rfl:parameter name="record_id">\n'
                f"{value}\n"
                "</rfl:parameter><|call|>"
            )
            message = parse_response(
                text,
                BEAM_RESPONSE_TEMPLATE,
                prefix="<|start|>assistant",
                tools=tools,
            )
            return message["tool_calls"][0]["function"]["arguments"]["record_id"]

        self.assertEqual(parse_id("9007199254740993"), 9007199254740993)
        self.assertEqual(parse_id("9007199254740993.0"), 9007199254740993)
        self.assertEqual(parse_id("42"), 42)
        self.assertEqual(parse_id("3.0"), 3)


if __name__ == "__main__":
    unittest.main()
